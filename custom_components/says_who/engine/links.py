"""Who can testify for whom, found in the data and never in the names.

A FACT is anything that begins and ends in a home: a light that is on, a motor that runs, a washing programme, an open door.
A WITNESS is a different instrument that should notice it: the power meter feels the loads, a light sensor sees the lamps, a motion sensor
sees the people. For each pair we compare what the witness noticed at the moments of the fact with what it notices by chance: at the same
hour of other days and, for the instruments, also a few minutes before and after. Out of hundreds of pairs only the ones that survive the
correction for having tried so many (Benjamini-Hochberg) become a LINK.

From a link comes the time to notice: how many days would pass before knowing that it broke. If it is already broken, the same formula
says since when.
"""
from math import ceil, erfc, log, sqrt
from zlib import crc32

import numpy as np

from .house import DAY, DEAD
from .stats import jump, median_range, more_often, survivors, versus, z_of

# made by Home Assistant out of other entities: they cannot testify, they would repeat what they were told
DERIVED = {"template", "powercalc", "integration", "statistics", "group", "min_max", "derivative", "filter", "sql", "command_line", "rest", "scrape", "file", "history_stats", "utility_meter",
           "threshold", "trend", "bayesian", "switch_as_x", "generic_thermostat", "generic_hygrostat", "mold_indicator", "proximity", "random", "tod"}
EYES = {"motion", "occupancy", "presence", "moving", "sound", "vibration"}
DOORS = {"door", "window", "opening", "garage_door"}
DOOR_WORDS = {"open", "closed", "ajar", "locked"}
RESTING = {"off", "idle", "standby", "docked", "closed", "locked"}
COMMANDED = {"light", "switch", "cover", "climate", "fan", "valve", "siren", "humidifier", "water_heater", "lock", "vacuum", "lawn_mower", "media_player"}
SUDDEN = {"light", "switch", "fan", "siren", "valve", "media_player", "humidifier", "lock"}  # their load comes all at once: what happens later is people using other things
SURE = log(1000)  # to call a link broken the data must make it 1000 times more likely than chance
HABITS = log(100000)  # and 100,000 times when the witness only watches the people, because habits change by themselves


# --- facts -------------------------------------------------------------------------------------------------------------------------
def facts(h):
    """Every active stretch of the home: entity, value, when it began and when it ended (nan if the device stopped answering)."""
    r = []
    for e, d in h.entities.items():
        domain, cls = e.split(".")[0], d.get("class")
        if d.get("members") or d.get("service") or d["platform"] in DERIVED or (d.get("category") and domain != "binary_sensor"):
            continue
        text = domain == "sensor" and not d.get("unit") and not d.get("kind") and cls in (None, "enum")
        if not (domain in COMMANDED or text or domain == "binary_sensor" and cls in EYES | DOORS | {"running", "power", "heat", "cold", None}):
            continue
        a, b, s = h.periods(e, 1 if domain == "climate" else 0)
        if len(s) < 6:
            continue
        if domain == "media_player":
            s = np.where(np.isin(s, ("off", "standby") + DEAD), s, "on")
        elif domain == "cover":
            s = np.where(np.isin(s, ("opening", "closing")), "moving", s)
        elif text and set(s) - set(DEAD) <= DOOR_WORDS:
            cls, s = "door", np.where(np.isin(s, ("open", "ajar")), "on", np.where(np.isin(s, DEAD), s, "off"))
        valid = ~np.isin(s, DEAD + ("",))
        if domain == "cover" and "moving" in s:
            values = ["moving"]
        else:
            values = ["on"] if cls == "door" else sorted(set(s[valid]) - (set() if text else RESTING))
        for v in values:
            i = np.where(s == v)[0]
            i = i[np.r_[True, a[i][1:] - b[i][:-1] > 1]] if len(i) else i  # equal neighbours are one stretch
            i = i[(i > 0) & valid[np.maximum(i - 1, 0)]]
            if len(i) >= 5:
                end = np.array([b[k] if k + 1 < len(s) and valid[k + 1] else np.nan for k in i])
                r.append(dict(entity=e, value=str(v), start=a[i], end=end, members=[e], commanded=domain in COMMANDED, domain=domain, cls=cls))
    return r


def busy(h, f, others, t):
    """True when a thermostat calls while another one is calling: the boiler may be the same, and already on. What it does then proves nothing."""
    r = np.zeros(len(t), bool)
    for g in others if f["domain"] == "climate" else ():
        if g["domain"] == "climate" and h.who(g["entity"]) != h.who(f["entity"]):
            i = np.searchsorted(g["start"], t - 45) - 1
            r |= (i >= 0) & (np.where(np.isfinite(g["end"]), g["end"], g["start"])[np.maximum(i, 0)] > t + 45)
    return r


def _near(a, b, within=5.0):
    """Share of the times a that have one of b nearby."""
    return float(np.mean(~_far(a, np.sort(b), within)))


def _far(t, events, how):
    """True where t is more than `how` seconds away from every event (sorted)."""
    if not len(events):
        return np.ones(len(t), bool)
    i = np.searchsorted(events, t)
    return np.minimum(np.abs(t - events[np.minimum(i, len(events) - 1)]), np.abs(t - events[np.maximum(i - 1, 0)])) > how


def together(found):
    """Devices always moved together (scenes, groups) are judged as one, because no witness can tell them apart."""
    out = []
    for f in found:
        for g in out if f["commanded"] else ():
            if g["commanded"] and (g["domain"], g["value"]) == (f["domain"], f["value"]) and _near(f["start"], g["start"]) > 0.6 and _near(g["start"], f["start"]) > 0.6:
                g["members"].append(f["entity"])
                break
        else:
            out.append(dict(f, members=list(f["members"])))
    return out


# --- instruments -------------------------------------------------------------------------------------------------------------------
class Instrument:
    """Something that measures all the time (power, light), read on the grid of 10 seconds."""

    def __init__(self, h, eid, x, every):
        self.eid, self.x, self.t0, self.every, self.hop = eid, x, h.grid[0], every, places(every)
        ok = np.isfinite(x)
        self.total, self.count = np.r_[0, np.cumsum(np.where(ok, x, 0))], np.r_[0, np.cumsum(ok)]

    def _k(self, t):
        return ((t - self.t0) // 10).astype(int)

    def step(self, t):
        """Median after minus median before."""
        p, k = self.hop, self._k(t)
        ok = (k > 3 * p + 1) & (k < len(self.x) - 5 * p - 2)
        k = np.where(ok, k, min(3 * p + 2, len(self.x) - 1))
        r = np.median(np.stack([self.x[np.minimum(k + 1 + j * p, len(self.x) - 1)] for j in (1, 2, 3)]), 0) - np.median(np.stack([self.x[np.maximum(k - j * p, 0)] for j in (0, 1, 2)]), 0)
        return np.where(ok, r, np.nan)

    def mean(self, a, b):
        i, j = np.clip(self._k(a) + 1, 0, len(self.x)), np.clip(self._k(b) + 1, 0, len(self.x))
        n = self.count[j] - self.count[i]
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where((j > i) & (n > 0), (self.total[j] - self.total[i]) / n, np.nan)

    def level(self, a, b):
        """Mean while it lasted minus mean just outside."""
        p = 10.0 * self.hop
        w = np.clip(b - a, 3 * p, 900)
        return self.mean(a + p, b + p / 2) - (self.mean(a - w - 5, a - 5) + self.mean(b + 2 * p, b + 2 * p + w)) / 2


def places(every):
    """Places of the grid between two readings: one that comes every 10.1 seconds is still one for each place."""
    return max(1, int(np.ceil(every / 10 - 0.25)))


def slower(*every):
    """Steps of the grid between two readings of the slower instrument. More than a minute means that it writes only when something changes, so it is not late."""
    return places(min(max(every), 60))


# --- by chance ---------------------------------------------------------------------------------------------------------------------
def dice(*names):
    """Moments taken at random, but always the same ones for the same pair: the answer does not depend on what else is in the home."""
    return np.random.default_rng([crc32(n.encode()) for n in names])


def _other_days(h, rng, t):
    """The same hour of other days, give or take 10 minutes. Returns the times and which event each one comes from."""
    i = np.repeat(np.arange(len(t)), int(np.clip(600 / max(len(t), 1), 4, 25)))
    g = t[i] + DAY * rng.choice(np.r_[-10:0, 1:11], len(i)) + rng.uniform(-600, 600, len(i))
    ok = (g > h.start + 900) & (g < h.end - 900)
    return g[ok], i[ok]


def _around(rng, t):
    """From 4 to 15 minutes before or after, when the same people are at home."""
    i = np.repeat(np.arange(len(t)), int(np.clip(400 / max(len(t), 1), 2, 16)))
    return t[i] + rng.uniform(240, 900, len(i)) * rng.choice([-1, 1], len(i)), i


def compare(r, controls):
    """The answers of a witness against what it says by chance. `controls`: for each way of choosing moments at random, the answers and the moments."""
    ok = np.isfinite(r)
    controls = [(x[np.isfinite(x)], g[np.isfinite(x)]) for x, g in controls]
    if ok.sum() < 5 or min(len(x) for x, _ in controls) < 10:
        return None
    middle, low, high = median_range(r[ok], 2.6)
    m = dict(value=middle, low=low, high=high, n=int(ok.sum()), ok=ok, p=1.0, hits=None, hit=0.0, chance=0.0, answers=r, luck=controls)
    if middle > 0:
        found = [versus(r[ok], x) for x, _ in controls]
        m["hits"] = r > middle / 2
        m["p"] = max(p if auc > 0.5 else 1.0 for auc, p in found)
        m["hit"] = float(np.mean(m["hits"][ok]))
        m["chance"] = max(share(x > middle / 2) for x, _ in controls)
    return m


def share(x):
    """How often, never quite zero."""
    return float((np.sum(x) + 1) / (len(x) + 2))


def steady(t, hits, luck, whose):
    """People do many things in a row, so what happens within two hours of something else counts as one thing with it: does the witness still say yes more often
    than it would by chance? Each event is compared with its own moments at random. One-sided p."""
    n = np.bincount(whose, minlength=len(t))
    ok = n > 0
    more = (hits - np.bincount(whose, luck, len(t)) / np.maximum(n, 1))[ok]
    parts = np.bincount(np.cumsum(np.diff(t[ok], prepend=t[ok][0]) > 7200), more)
    return 0.5 * erfc(parts.sum() / sqrt(2 * np.sum(parts**2) + 1e-12))


def noticed(q, r):
    """A plug and the main meter must tell the same step; all the others have to feel at least half of what they usually feel."""
    return np.abs(r / q["value"] - 1) < 0.35 if q["how"] == "mirror" else r > q["value"] / 2


def why(q, k):
    """The hits fell from the event k on. "dead": the device leaves no trace. "sometimes": it leaves one only now and then. "weaker": always, but smaller.
    "noisy": it may well work as before, but new noise often covers it. "deaf": so much noise that nobody could say.
    Judged on the random moments that came after, because before there was no noise."""
    r, luck = q["answers"], [x[g > q["times"][k]] for x, g in q["luck"]]
    before, after, hits, n = float(np.median(r[:k])), r[k:], q["hits"][k:].sum(), len(r) - k
    now, luck = float(np.median(after)), [x for x in luck if len(x) >= 10]
    if not luck:
        return "dead", before, now
    auc, p = versus(after, np.concatenate(luck))
    seen, working = auc > 0.5 and p < 0.01, min(share(noticed(q, x + before)) for x in luck)
    if _likely(hits, n) - _likely_at(working, hits, n) < SURE:
        return "noisy" if seen else "deaf", before, now
    if seen and 0.15 * before < now < 0.75 * before and np.mean(after > 0.75 * before) < 0.2:
        return "weaker", before, now
    if min(more_often(hits, n, noticed(q, x).sum(), len(x)) < 0.001 for x in luck):  # a plug that measures cannot work now and then: it is the meter that hears it less
        return "noisy" if q["how"] == "mirror" else "sometimes", before, now
    return "dead", before, now


def dimmed(h, q, when, to):
    """Was this lamp used, from then on, at a lower brightness than before? It leaves a smaller trace, or none, and nothing is broken."""
    if q["fact"]["domain"] != "light":
        return False
    b, late = h.at(q["fact"]["entity"], q["times"] + 5, 1), q["times"] >= when
    return bool(np.isfinite(b[late]).any() and np.isfinite(b[~late]).any() and np.nanmedian(b[late]) < to * np.nanmedian(b[~late]))


def _likely_at(p, hits, n):
    p = min(max(p, 0.02), 0.98)
    return hits * log(p) + (n - hits) * log(1 - p)


# --- how long until you know -------------------------------------------------------------------------------------------------------
def threshold(n, sure=SURE):
    """How much the evidence of a break must weigh: 1000 to 1, plus the price of having looked at n possible moments."""
    return sure + np.log(np.maximum(n, 2))


def _likely(hits, n):
    q = np.clip(hits / n, 1e-9, 1 - 1e-9)
    return hits * np.log(q) + (n - hits) * np.log(1 - q)


def uses_to_notice(hit, chance, n, sure=SURE):
    """After n uses seen with this hit rate, how many more it takes to be sure that the hits fell to the level of chance."""
    if hit - chance < 0.15 or n < 6:
        return None
    m = np.arange(3, 3000)
    gain = _likely(hit * n, n) + _likely(chance * m, m) - _likely(hit * n + chance * m, n + m)
    enough = gain > threshold(n + m, sure)
    return int(m[np.argmax(enough)]) if enough.any() else None


def days_to_notice(hit, chance, times, start, end, sure=SURE):
    """Days before knowing that a link broke, from a moment taken at random: the uses it takes, at the rhythm of this home."""
    m = uses_to_notice(hit, chance, len(times), sure)
    if m is None:
        return np.inf
    span = max(end - start, DAY)
    t = np.concatenate([np.sort(times) + k * span for k in range(ceil(m / len(times)) + 2)])  # the same life, again and again
    begin = np.linspace(start, end, 400, endpoint=False)
    return float(np.median(t[np.searchsorted(t, begin) + m - 1] - begin)) / DAY


def break_point(hits, chance, least=0.0, sure=SURE, fall=0.5):
    """When the hits fall towards the level of chance and stay there: the index of the first event missed, or None. `least`: how reliable it must have been;
    `fall`: how much of the way down they must go."""
    n = len(hits)
    if n < 9:
        return None
    h = np.cumsum(hits)
    k = np.arange(6, n - 2)
    before, after = h[k - 1], h[-1] - h[k - 1]
    gain = _likely(before, k) + _likely(after, n - k) - _likely(h[-1], n)
    falls = (after / (n - k) < before / k - fall * (before / k - chance)) & (before / k > max(chance + 0.15, least))
    gain = np.where(falls, gain, 0)
    i = int(np.argmax(gain))
    return int(k[i]) if gain[i] > threshold(n, sure) else None


# --- the search --------------------------------------------------------------------------------------------------------------------
def find_links(h, instruments, loads, upstream=()):
    """`instruments`: (entity, series on the grid, seconds between readings, "power" or "light"); `loads`: entity → its steps (positions, watts, seconds between
    readings), for the plugs that measure; `upstream`: the meters (entity, whole series, seconds) where those steps must show up again.

    Returns the links, the pairs that need more events, and everything that was tried.
    """
    single = facts(h)
    joint = together(single)
    found = single + [f for f in joint if len(f["members"]) > 1]  # alone when it can be, and also with its companions
    # every movement in the home, and who made it
    moves = [(np.r_[f["start"], f["end"][np.isfinite(f["end"])]], h.who(f["entity"])) for f in single if f["commanded"]]
    code = {w: i for i, w in enumerate(dict.fromkeys(w for _, w in moves))}
    moved = np.concatenate([t for t, _ in moves] or [np.zeros(0)])
    mover, o = np.concatenate([np.full(len(t), code[w]) for t, w in moves] or [np.zeros(0, int)]), np.argsort(moved)
    moved, mover = moved[o], mover[o]
    instruments = [(Instrument(h, e, x, every), what) for e, x, every, what in instruments]
    tried = []

    def add(f, witness, how, t, m):
        o = np.flatnonzero(m["ok"])[np.argsort(t[m["ok"]])]
        hits = None if m["hits"] is None else m["hits"][o]
        tried.append(dict({k: m[k] for k in ("value", "low", "high", "n", "p", "hit", "chance", "luck")}, fact=f, witness=witness, how=how, times=t[o], hits=hits, answers=m["answers"][o]))

    # the instruments: a step when it begins, the same step upside down when it ends; or, for short runs and long programmes, a level that stays while it lasts
    for f in found:
        if f["cls"] in EYES | DOORS:
            continue
        mine = {h.who(e) for e in f["members"]}
        ends = np.isfinite(f["end"])
        t = np.r_[f["start"], f["end"][ends]]
        sign = np.r_[np.ones(len(f["start"])), -np.ones(ends.sum())]
        others = moved[~np.isin(mover, [code[w] for w in mine if w in code])]
        void = busy(h, f, single, t)
        alone = _far(t, others, 45)  # if something else moved in the same moment, the merit could be its own
        lasted, before, after = f["end"] - f["start"], np.r_[np.inf, f["start"][1:] - f["end"][:-1]], np.r_[f["start"][1:] - f["end"][:-1], np.inf]
        still = np.r_[np.fmin(lasted, before), np.fmin(lasted, after)[ends]]  # how long everything stayed as it was, on the shorter side of the event
        began = void[: len(f["start"])]
        t, sign, still, void = t[alone][-1200:], sign[alone][-1200:], still[alone][-1200:], void[alone][-1200:]
        short = ends.any() and np.median(lasted[ends]) < 180
        for s, what in instruments:
            if h.who(s.eid) in mine or what == "light" and f["domain"] not in ("light", "switch", "cover"):
                continue
            rng = dice(f["entity"], f["value"], s.eid)
            if len(t) >= 6 and not short and s.every <= 120:
                g, i = _other_days(h, rng, t)
                near, j = _around(rng, t)
                r = np.where(void | (still < 20 * (s.hop + 1)), np.nan, sign * s.step(t))  # switched off again before the witness could look: it says nothing
                a, b = _far(g, moved, 60), _far(near, moved, 60)
                m = compare(r, [((sign[i] * s.step(g))[a], g[a]), ((sign[j] * s.step(near))[b], near[b])])
                ways = [np.nanmedian(r[sign == q]) for q in (1, -1) if np.isfinite(r[sign == q]).sum() >= 4]
                if m:
                    if len(ways) == 2 and min(ways) <= 0:  # it rises when it begins but does not fall when it ends: something else
                        m["p"] = 1.0
                    add(f, s.eid, "step", t, m)
            if what == "power" and (short or f["domain"] not in SUDDEN):
                long = ends & ~began & (lasted > max(14, 15 * s.hop)) & (lasted < 43200)
                a, b = f["start"][long], f["end"][long]
                if short:
                    a, b = a[_far(a, others, 45)], b[_far(a, others, 45)]
                if len(a) >= 5:
                    g, i = _other_days(h, rng, a)
                    controls = [(s.level(g, g + (b - a)[i]), g)]
                    if short:
                        near, j = _around(rng, a)
                        controls.append((s.level(near, near + (b - a)[j]), near))
                    m = compare(s.level(a, b), controls)
                    if m:
                        add(f, s.eid, "level", a, m)

    # plugs that measure: every step of theirs must show up, equal, on the meter upstream
    for e, (k, d, pace) in loads.items():
        t = h.grid[k]
        for m, x, every in upstream:
            if h.who(m) == h.who(e) or len(t) < 8:
                continue
            g, i = _other_days(h, dice(e, m), t)
            r, z = jump(x, k, slower(every, pace)), jump(x, ((g - h.grid[0]) // 10).astype(int), slower(every, pace))
            ok, v = np.isfinite(r), np.isfinite(z)
            q = dict(fact=dict(entity=e, value="load", members=[e], commanded=False, domain="sensor", cls="power", start=t, end=t), witness=m, how="mirror", n=int(ok.sum()), value=float(np.median(np.abs(d))), low=0.0, high=0.0)
            r, z = r[ok] / d[ok] * q["value"], z[v] / d[i][v] * q["value"]  # as if all its steps were of the same size
            hits, luck = noticed(q, r), noticed(q, z)
            if hits.sum() >= 6 and len(luck) >= 20:
                tried.append(dict(q, p=more_often(hits.sum(), len(hits), luck.sum(), len(luck)), hit=float(np.mean(hits)), chance=share(luck), times=t[ok], hits=hits, answers=r, luck=[(z, g[v])]))

    # the people: commands, plugs that start to work and doors that open, seen by the motion sensors
    people = [f for f in joint if f["commanded"] and f["domain"] not in ("climate", "vacuum", "lawn_mower") or f["cls"] in DOORS]
    for e, (k, d, _) in loads.items():
        up = h.grid[k[d > 0]]
        if len(up) >= 8:
            people.append(dict(entity=e, value="load", members=[e], commanded=False, domain="sensor", cls="power", start=up, end=up))
    for o in found:
        if o["cls"] not in EYES | DOORS:
            continue
        a, b = o["start"], np.where(np.isfinite(o["end"]), o["end"], o["start"] + 60)
        wide = 60.0 if o["cls"] in EYES else 45.0

        def seen(t):
            i = np.searchsorted(a, t + wide) - 1
            return (i >= 0) & (b[np.maximum(i, 0)] >= t - wide)

        def mute(t):
            """It did not answer, or it had been on for hours: a sensor stuck on "somebody is here" agrees with everybody."""
            i = np.maximum(np.searchsorted(a, t + wide) - 1, 0)
            return h.gone(o["entity"], t) | (b[i] - a[i] > 6 * 3600) & (b[i] >= t - wide)

        for f in people:
            if {h.who(e) for e in f["members"]} & {h.who(o["entity"])} or f["cls"] in DOORS and o["cls"] in DOORS:
                continue
            t = np.sort(f["start"])
            t = t[(np.diff(t, prepend=-1e9) > 600) & (t > a[0] - DAY) & ~mute(t)][-1200:]  # who uses it twice in ten minutes has not come twice
            g, whose = _other_days(h, dice(f["entity"], f["value"], o["entity"]), t)
            ok = _far(g, np.sort(f["start"]), 180) & ~mute(g)
            g, whose = g[ok], whose[ok]
            if len(t) < 6 or len(g) < 20:
                continue
            i = np.searchsorted(a, t, side="right") - 1
            late = np.where(i >= 0, t - a[np.maximum(i, 0)], np.inf)
            if f["commanded"] and np.mean(late < 3) > 0.5:
                continue  # the sensor itself switches it on, through an automation: it cannot be its own witness
            hits, luck = seen(t), seen(g)
            p = more_often(hits.sum(), len(t), luck.sum(), len(g)) if steady(t, hits, luck, whose) < 0.01 else 1.0
            tried.append(dict(fact=f, witness=o["entity"], how="people", n=len(t), value=float(np.mean(hits)), low=0.0, high=0.0, p=p,
                              hit=float(np.mean(hits)), chance=float((luck.sum() + 1) / (len(luck) + 2)), times=t, hits=hits))

    main, power = {m for m, *_ in upstream}, {s.eid for s, what in instruments if what == "power"}
    links, pending = [], []
    for q, ok in zip(tried, survivors([q["p"] for q in tried], 0.001)):
        q["per_day"] = q["n"] / max(1.0, (h.end - max(h.start, q["times"][0])) / DAY)
        q["days"], q["broken"], q["valid"], q["once"], q["sure"] = np.inf, None, False, False, HABITS if q["how"] == "people" else SURE
        least = 5.0 if q["witness"] in power else 2.0 if q["how"] == "step" else 0.0
        if q["hits"] is None or q["value"] < least or q["hit"] - q["chance"] < 0.15:
            continue
        # a plug feels only what is plugged into it: before believing that it feels something else, ten uses at least
        if ok and (q["witness"] not in power or q["witness"] in main or q["n"] >= 10 and (not main or q["hit"] - q["chance"] > 0.5)):
            k, what = break_point(q["hits"], q["chance"], {"people": 0.5, "mirror": 0.7}.get(q["how"], 0.0), q["sure"], 0.25 if q["how"] in ("step", "level") else 0.5), None
            if k is not None and "answers" in q:
                what, before, after = why(q, k)
                if what == "deaf" or what in ("dead", "sometimes") and dimmed(h, q, q["times"][k], 0.5):
                    q["once"] = True  # it was seen, now nobody can say
                    continue
                if what == "weaker":
                    q["weaker"] = dict(when=float(q["times"][k]), before=before, after=after)
                    q["hits"] = q["answers"] > np.where(np.arange(q["n"]) < k, before, after) / 2
                    q["hit"], q["chance"], q["value"], k = float(np.mean(q["hits"])), max(share(x > after / 2) for x, _ in q["luck"]), after, None
                if what == "noisy":  # it works: from now on it counts how well it is seen in the noise
                    q["hit"], q["chance"], k = float(np.mean(q["hits"][k:])), max(share(noticed(q, x[g > q["times"][k]])) for x, g in q["luck"]), None
            q["valid"], q["days"] = True, days_to_notice(q["hit"], q["chance"], q["times"], max(h.start, q["times"][0] - DAY / 2), h.end, q["sure"])
            if k is not None:
                q["broken"] = dict(when=float(q["times"][k]), before=float(np.mean(q["hits"][:k])), n_before=int(k), after=float(np.mean(q["hits"][k:])), n_after=int(q["n"] - k), sometimes=what == "sometimes")
            links.append(q)
        elif q["p"] < 0.05 and len(q["fact"]["members"]) == 1:
            q["wait"] = max(q["n"] * 0.1, q["n"] * ((3.7 / z_of(q["p"])) ** 2 - 1)) / q["per_day"]  # days still needed, if the link is real
            pending.append(q)
    return links, pending, tried


def copies(a, b):
    """Two entities that always say the same number are the same sensor, or one repeats what it heard from the other: a copy is not a witness."""
    ok = np.isfinite(a) & np.isfinite(b)
    return ok.any() and np.mean(np.abs(a - b)[ok] < 0.01) > 0.9


def companions(h, classes=("temperature", "humidity", "carbon_dioxide", "atmospheric_pressure", "pressure", "absolute_humidity")):
    """Slow links: sensors of the air that move together beyond the rhythm of the day, which they all share. What they agree by chance comes from the same
    two sensors, with one of them moved by a day or more. A stuck sensor follows nobody, and a thermostat feels the same air as the thermometer of its room."""
    g = np.arange(h.start + 3600, h.end, 3600.0)
    if len(g) < 24 * 6:
        return []
    series, value = {}, {}
    for e in h.find("sensor", classes, test=lambda e: e.get("category") is None and e["platform"] not in DERIVED) + h.find("climate", test=lambda e: e["platform"] not in DERIVED):
        k = 2 if e.startswith("climate.") else 0
        if len(h.numbers(e, k)[0]) < 5 * h.days:
            continue
        value[e] = np.where(g > h.history(e)[0][-1] + 3600, np.nan, h.at(e, g, k))  # who is silent agrees with nobody
        x = np.diff(value[e])
        by_hour = np.arange(len(x)) % 24
        if np.isfinite(x).sum() < 24 * 5:
            continue
        mean = np.array([x[(by_hour == k) & np.isfinite(x)].mean() if np.isfinite(x[by_hour == k]).any() else 0.0 for k in range(24)])
        x = np.clip(x - mean[by_hour], *np.nanpercentile(x - mean[by_hour], [1, 99]))
        ok = np.isfinite(x[1:]) & np.isfinite(x[:-1])
        if np.nanstd(x) > 1e-6:
            x = x[1:] - np.corrcoef(x[1:][ok], x[:-1][ok])[0, 1] * x[:-1]
            x = np.nan_to_num(x - np.nanmean(x))
            series[e] = np.fft.rfft(x / np.sqrt(np.sum(x * x)))
    names, pairs, n = list(series), [], len(g) - 2
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if h.who(a) != h.who(b) and not (h.entities[a].get("service") and h.entities[b].get("service")) and not copies(value[a], value[b]):
                r = np.fft.irfft(series[a] * np.conj(series[b]), n)  # the correlation as they are, and for every shift of one of the two
                luck = r[24: n - 24]
                pairs.append(dict(a=a, b=b, r=float(r[0]), n=n, p=erfc(abs(r[0] - luck.mean()) / luck.std() / sqrt(2))))
    return [q for q, ok in zip(pairs, survivors([q["p"] for q in pairs], 0.001)) if ok and abs(q["r"]) > 0.2]
