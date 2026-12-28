"""Who can testify for whom, found in the data and never in the names.

A FACT is anything that begins and ends in a home: a light that is on, a motor that runs, a washing programme, an open door.
A WITNESS is a different instrument that should notice it: the main meter feels all the loads, a light sensor sees the lamps of its room, a motion
sensor sees who is in its room. For each pair we compare what the witness noticed at the moments of the fact with what it notices by chance: at the
same hour of other days and, for the instruments, also a few minutes before and after. Out of hundreds of pairs only the ones that survive the
correction for having tried so many (Benjamini-Hochberg) become a LINK.

People have habits, and a habit passes every test of chance: who goes to bed crosses the hallway, who enters the study switches on the lamp and then the
computer. So numbers are not enough. A witness must also be where it could notice (possible), and say yes at least half of the times that chance leaves out (strong).

From a link comes the time to notice: how many days would pass before knowing that it broke. If it is already broken, the same formula
says since when.
"""
from math import ceil, erfc, log, sqrt
from zlib import crc32

import numpy as np

from .house import DAY, DEAD
from .kinds import DOORS, EYES, MACHINES, PEOPLE, kind_of, same_room
from .memory import Memory
from .stats import altogether, jump, median_range, more_often, survivors, versus, z_of

# made by Home Assistant out of other entities: they cannot testify, they would repeat what they were told
DERIVED = {"template", "powercalc", "integration", "statistics", "group", "min_max", "derivative", "filter", "sql", "command_line", "rest", "scrape", "file", "history_stats", "utility_meter",
           "threshold", "trend", "bayesian", "switch_as_x", "generic_thermostat", "generic_hygrostat", "mold_indicator", "proximity", "random", "tod"}
DOOR_WORDS = {"open", "closed", "ajar", "locked"}
RESTING = {"off", "idle", "standby", "docked", "closed", "locked"}
COMMANDED = {"light", "switch", "cover", "climate", "fan", "valve", "siren", "humidifier", "water_heater", "lock", "vacuum", "lawn_mower", "media_player"}
SUDDEN = {"light", "switch", "fan", "siren", "valve", "media_player", "humidifier", "lock"}  # their load comes all at once: what happens later is people using other things
HANDS = {"light", "switch", "fan", "media_player", "lock"}  # somebody does it, there and then. Blinds follow the sun, and boilers a timetable
SURE = log(1000)  # to call a link broken the data must make it 1000 times more likely than chance
HABITS = log(100000)  # and 100,000 times when the witness only watches the people, because habits change by themselves


# --- facts -------------------------------------------------------------------------------------------------------------------------
def facts(h):
    """Every active stretch of the home: entity, value, when it began and when it ended (nan if the device stopped answering, or if it still goes on). `until`: how long it surely lasted."""
    if h.facts is not None:
        return h.facts
    r = h.facts = []
    for e, d in h.entities.items():
        domain = e.split(".")[0]
        cls = None if domain in COMMANDED else d.get("class")
        if d.get("members") or d.get("service") or d["platform"] in DERIVED or (d.get("category") and domain != "binary_sensor"):
            continue
        text = domain == "sensor" and not d.get("unit") and not d.get("kind") and cls in (None, "enum")
        says = text or domain == "binary_sensor" and cls in {"running", "power", "heat", "cold", None}
        if not (domain in COMMANDED or domain == "binary_sensor" and cls in EYES | DOORS or says and kind_of(h, e) in MACHINES):
            continue  # what a washing machine says can be checked by who feels its current, what a weather station says cannot
        a, b, s = h.periods(e, 1 if domain == "climate" else 0)
        few = e in h.known  # it is remembered from the days before this history: also the little that it does now counts
        if len(s) < (2 if few else 6):
            continue
        if domain == "media_player":
            s = np.where(np.isin(s, ("off", "standby") + DEAD), s, "on")
        elif domain == "cover":
            s = np.where(np.isin(s, ("opening", "closing")), "moving", s)
        elif text and set(s) - set(DEAD) <= DOOR_WORDS:
            cls, s = "door", np.where(np.isin(s, ("open", "ajar")), "on", np.where(np.isin(s, DEAD), s, "off"))
        new = np.r_[True, s[1:] != s[:-1]]  # "playing" and then "paused" is one evening with the television on
        a, s = a[new], s[new]
        b, valid = np.r_[a[1:], h.end], ~np.isin(s, DEAD + ("",))
        if domain == "cover" and "moving" in s:
            values = ["moving"]
        else:
            values = ["on"] if cls == "door" else sorted(set(s[valid]) - (set() if text else RESTING))
        for v in values:
            i = np.where(s == v)[0]
            i = i[(i > 0) & valid[np.maximum(i - 1, 0)]]
            if len(i) >= (1 if few else 5):
                end = np.array([b[k] if k + 1 < len(s) and valid[k + 1] else np.nan for k in i])
                until = np.where(np.isfinite(end), end, np.where(i == len(s) - 1, h.end, a[i] + 60))
                r.append(dict(entity=e, value=str(v), start=a[i], end=end, until=until, members=[e], commanded=domain in COMMANDED, domain=domain, cls=cls))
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

    def level(self, a, b, rest=(np.inf, np.inf)):
        """Mean while it lasted minus mean just outside, where it was off: `rest` says for how long, before and after. An iron that goes on every two minutes, compared with a moment earlier, would be compared with itself."""
        p = 10.0 * self.hop
        w = np.clip(b - a, 3 * p, 900)
        v, z = np.minimum(w, rest[0] - 2 * p - 5), np.minimum(w, rest[1] - 2 * p - 5)
        fair = np.minimum(v, z) >= 2 * p  # and it is not, when it is not known how long it was off: it had stopped answering
        v, z = np.where(fair, v, w), np.where(fair, z, w)
        r = self.mean(a + p, b + p / 2) - (self.mean(a - v - 5, a - 5) + self.mean(b + 2 * p, b + 2 * p + z)) / 2
        return np.where(fair, r, np.nan)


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


def compare(r, controls, t, past):
    """The answers of a witness, at the times t, against what it says by chance. `controls`: for each way of choosing moments at random, the answers and the moments.

    Who broke long ago was felt only at the beginning, and the middle value of the whole history would be that of a dead device. So the first half and the first
    third are asked too, and the clearest of the three speaks. If it was already known until when it worked (`past`), only that part does."""
    ok = np.isfinite(r)
    controls = [(x[np.isfinite(x)], g[np.isfinite(x)]) for x, g in controls]
    if ok.sum() < 5 or min(len(x) for x, _ in controls) < 10:
        return None
    order, best = np.flatnonzero(ok)[np.argsort(t[ok], kind="stable")], None
    sound = order[t[order] <= past["until"]]
    for part in (1,) if len(sound) >= 5 else (1, 2, 3):
        first = sound if len(sound) >= 5 else order[: len(order) // part]
        if part > 1 and len(first) < 8:
            break
        middle, low, high = median_range(r[first], 2.6)
        m = dict(value=middle, low=low, high=high, n=len(order), first=len(first), ok=ok, p=1.0, hits=None, hit=0.0, chance=0.0, answers=r, luck=controls)
        if middle > 0:
            found = [versus(r[first], x) for x, _ in controls]
            m["hits"] = r > middle / 2
            m["p"] = min(past["p"], (1 if part == 1 else 3) * max(p if auc > 0.5 else 1.0 for auc, p in found))
            m["hit"] = float(np.mean(m["hits"][first]))
            m["chance"] = max(share(x > middle / 2) for x, _ in controls)
        if best is None or m["value"] > best["value"] and m["p"] < best["p"]:
            best = m
    return best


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


def weights(t):
    """How much each try counts. What happens many times in the same hour is one story, like the mixer that took the socket of the toaster for a morning: of each hour, three tries at most."""
    _, i, n = np.unique(np.asarray(t) // 3600, return_inverse=True, return_counts=True)
    return np.minimum(1, 3 / n[i])


def tally(q, k=0, until=None):
    """Hits and tries from k on, weighed."""
    w = weights(q["times"])[k:until]
    return float(np.sum(q["hits"][k:until] * w)), float(np.sum(w))


def why(q, k):
    """The hits fell from the event k on. "dead": the device leaves no trace. "sometimes": it leaves one only now and then. "weaker": always, but smaller.
    "noisy": it may well work as before, but new noise often covers it. "deaf": so much noise that nobody could say.
    Judged on the random moments that came after, because before there was no noise. And who does nothing leaves next to nothing: misses of a good part of its size, larger than in those moments,
    are the sun on the panels while the washing machine runs, or a kettle that makes the meter go down because it cannot tell what comes in from what goes out."""
    r, luck = q["answers"], [x[g > q["times"][k]] for x, g in q["luck"]]
    before, after, (hits, n) = float(np.median(r[:k])), r[k:], tally(q, k)
    now, luck = float(np.median(after)), [x for x in luck if len(x) >= 10]
    if not luck:
        return "dead", before, now
    auc, p = versus(after, np.concatenate(luck))
    seen, working = auc > 0.5 and p < 0.01, min(share(noticed(q, x + before)) for x in luck)
    if _likely(hits, n) - _likely_at(working, hits, n) < SURE:
        return "noisy" if seen else "deaf", before, now
    if seen and 0.15 * before < now < 0.75 * before and np.mean(after > 0.75 * before) < 0.2:
        return "weaker", before, now
    missed, random = after[~q["hits"][k:]], np.concatenate(luck)
    odds = (1 + np.sum(np.abs(random) >= np.abs(missed)[:, None], 1)) / (1 + len(random))
    if versus(np.abs(missed), np.abs(random))[0] > 0.7 and altogether(odds) < 0.03 and np.percentile(np.abs(missed), 60) > 0.15 * before:
        return "noisy" if seen else "deaf", before, now
    if min(more_often(hits, n, noticed(q, x).sum(), len(x)) < 0.001 for x in luck):
        less, p = versus(missed, random[~noticed(q, random)])  # a loose contact leaves nothing, a microwave that defrosts something: it only draws less
        works = less > 0.5 and p < 0.05 and np.median(missed) > 0.15 * before
        return "noisy" if works or q["how"] == "mirror" else "sometimes", before, now  # a plug that measures cannot work now and then: it is the meter that hears it less
    return "noisy" if seen and now > 0.15 * before else "dead", before, now  # "no more than by chance" is said only when it is true: a microwave that only defrosts still leaves a good part of its trace


def dimmed(h, q, when, to):
    """Was this lamp used, from then on, at a lower brightness than before? It leaves a smaller trace, or none, and nothing is broken."""
    if q["glow"] is None:
        return False
    b, late = q["glow"], q["times"] >= when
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
    """After n tries seen with this hit rate, how many more it takes to be sure that the hits fell to the level of chance."""
    if hit - chance < 0.15 or n < 6:
        return None
    m = np.arange(3, 3000)
    gain = _likely(hit * n, n) + _likely(chance * m, m) - _likely(hit * n + chance * m, n + m)
    enough = gain > threshold(n + m, sure)
    return int(m[np.argmax(enough)]) if enough.any() else None


def days_to_notice(hit, chance, times, start, end, sure=SURE):
    """Days before knowing that a link broke, from a moment taken at random: the tries it takes, at the rhythm of this home. And never less than break_point asks for."""
    n = float(weights(times).sum()) if len(times) else 0.0
    m = uses_to_notice(hit, chance, n, sure)
    if m is None:
        return np.inf
    span = max(end - start, DAY)
    t = np.concatenate([np.sort(times) + k * span for k in range(ceil(m / n) + 4)])  # the same life, again and again
    tries, hours, begin = np.cumsum(weights(t)), distinct(t), np.linspace(start, end, 400, endpoint=False)
    i = np.searchsorted(t, begin)
    last = np.maximum(np.searchsorted(tries, np.r_[0, tries][i] + m - 1e-6), np.searchsorted(hours, hours[i] + 2))
    return float(np.median(np.maximum(t[last] - begin, DAY))) / DAY


def distinct(t):
    """Counts the different hours in which something was tried."""
    return np.cumsum(np.diff(np.asarray(t) // 3600, prepend=-1) > 0)


def break_point(hits, chance, times, now, least=0.0, sure=SURE, fall=0.5, at=None):
    """When the hits fall towards the level of chance and stay there: the index of the first event missed, or None. `least`: how reliable it must have been;
    `fall`: how much of the way down they must go; `at`: the only one that it may be. One bad evening is not enough: it must last for a day, and in three different hours."""
    if len(hits) < 9:
        return None
    w, hours = weights(times), distinct(times)
    h, n = np.cumsum(hits * w), np.cumsum(w)
    k = np.arange(6, len(hits) - 2)
    before, after, tries, more = h[k - 1], h[-1] - h[k - 1], n[k - 1], n[-1] - n[k - 1]
    gain = _likely(before, tries) + _likely(after, more) - _likely(h[-1], n[-1])
    falls = (after / more < before / tries - fall * (before / tries - chance)) & (before / tries > max(chance + 0.15, least))
    gain = np.where(falls & (hours[-1] - hours[k] >= 2) & (now - times[k] > DAY) & (at is None or k == at), gain, 0)
    i = int(np.argmax(gain))
    return int(k[i]) if gain[i] > threshold(n[-1], sure) else None


def healed(hits, times, before, chance):
    """The tries of a device since it broke: from which one on is it noticed as it was `before`? None if it is still broken. Whoever changes a bulb and tries it wants to read here that it works. With a good
    witness two hits are enough. With a poor one they may be luck, and it takes more: the last tries must be 300 times more likely if it works than if it goes on as since it broke."""
    if len(hits) < 2:
        return None
    w = weights(times)
    h, n = np.r_[0, np.cumsum(hits * w)], np.r_[0, np.cumsum(w)]
    again, tries, works = h[-1] - h[:-1], n[-1] - n[:-1], min(before, 0.98)
    still = np.clip(np.maximum(chance, h[:-1] / np.maximum(n[:-1], 1)), 0.02, 0.97)
    gain = np.where(tries >= 2, again * np.log(works / still) + (tries - again) * np.log((1 - works) / (1 - still)), 0)
    return int(np.argmax(gain)) if gain.max() > log(300) else None


def blinded(h, q, seen):
    """A watcher that notices nobody any more. `seen`: when it noticed anybody. Guests leave, rooms change their use, and a sensor that sees half of what it saw may be right. So either it has
    noticed nothing at all since a certain moment, however often its room was used, or almost nothing: a tenth of what it did."""
    last, hits, t, home = seen[-1], q["hits"], q["times"], q["home"]
    k = int(np.searchsorted(t, last + 60))
    if break_point(hits, q["chance"], t, h.end, 0.5, HABITS, at=k) is not None:
        ok = np.arange(len(t)) < k
        ok |= home  # is it proved also by the times when others saw somebody at home?
        return k, dict(when=float(last), silent=True, sure=break_point(hits[ok], q["chance"], t[ok], h.end, 0.5, HABITS, at=k) is not None)
    k = break_point(hits, q["chance"], t, h.end, 0.5, HABITS)
    begin = min(seen[0], max(h.start, seen[0] - DAY))
    if k is None or np.sum(seen >= t[k]) / (h.end - t[k]) > 0.1 * np.sum(seen < t[k]) / max(t[k] - begin, DAY):
        return None, None
    return k, dict(when=float(t[k]), silent=False, sure=False)


# --- is anybody at home? -----------------------------------------------------------------------------------------------------------
def clockwork(t, days):
    """Which moments come back at the same minute of the day before or after, or to the second some days later: a timer, the sunset, an integration that plays the past again to keep thieves
    away. They do not prove that somebody was there."""
    r = np.zeros(len(t), bool)
    for d in (*range(-14, 0), *range(1, 15)):
        r |= ~_far(t + d * DAY, t, 150 if abs(d) == 1 and len(t) < 10 * days else 5)
    return r


class Company:
    """Who else gave a sign of life: what was touched, and what saw somebody. When everybody is on holiday a motion sensor is right to see nobody, and what still happens in its room is a timer, a
    draught, the cat, or lamps that go on by themselves to keep thieves away. The cat touches nothing, and nobody sees the lamps: so both signs are needed, where the home gives both."""

    def __init__(self, h, found):
        self.start, self.rows = h.start, {"touched": {}, "seen": {}}
        for f in found:
            sees = f["cls"] in PEOPLE | DOORS
            t = f["start"] if sees else f["start"][~clockwork(f["start"], h.days)] if f["domain"] in HANDS else np.zeros(0)
            for sign, ok in (("touched", f["domain"] in HANDS or f["cls"] in DOORS), ("seen", sees)):
                if ok:
                    self.rows[sign].setdefault(h.who(f["entity"]), np.zeros(int((h.end - h.start) // 3600) + 2))[((t - h.start) // 3600).astype(int)] = 1
        self.total = {sign: sum(rows.values()) for sign, rows in self.rows.items()}

    def around(self, t, skip):
        """How many others gave each of the two signs from 12 hours before to 12 hours after, each of them counted once an hour."""
        out, i = [], ((t - self.start) // 3600).astype(int)
        for sign, rows in self.rows.items():
            c = self.total[sign] - sum(row for who, row in rows.items() if who in skip) + np.zeros(1)
            c = np.r_[0, np.cumsum(c)]
            out.append(c[np.clip(i + 13, 0, len(c) - 1)] - c[np.clip(i - 12, 0, len(c) - 1)])
        return out

    def usual(self, t, skip, eye):
        """Tells the moments when the home was lived in as usual: at least a quarter of each sign that it often gives. `eye`: if what happened is that another sensor saw somebody, a sign of others is
        needed anyway."""
        least = [max(1.0, 0.25 * q) if q >= 1 else 0.0 for q in (np.percentile(c, 75) if len(t) else 0.0 for c in self.around(t, skip))]

        def alive(t):
            touched, seen = self.around(t, skip)
            return (touched >= least[0]) & (seen >= least[1]) & (touched + seen >= eye)
        return alive


# --- could it notice? --------------------------------------------------------------------------------------------------------------
def strong(hit, chance):
    """At least half of the times that chance leaves out. Less than that may be real, but it convinces nobody."""
    return hit >= (1 + chance) / 2


def early(q):
    """On which events a witness is judged: the first part of the history, when it surely worked. What is remembered from the days before was judged then, and its answers are not here to be read
    again. None: there is too little that is new, and what was decided still holds."""
    now = q["now"][: q["first"]]
    return None if not now.all() and now.sum() < 8 else np.flatnonzero(now)


def leads(h, q):
    """Had the witness already changed in the three seconds before the command? Then it gave the command itself, through an automation, like the plug of a television with a lamp that follows it."""
    i = early(q)
    if i is None:
        return False
    d = q["sign"][i] * (h.at(q["witness"], q["times"][i]) - h.at(q["witness"], q["times"][i] - 3))
    return abs(np.mean(d > q["value"] / 2) - np.mean(d < -q["value"] / 2)) > 0.5


def plugged(h, q):
    """A plug feels at once what is plugged into it, every time that it goes on and every time that it goes off. The computer that somebody starts after the
    lamp comes some seconds later, and rarely goes off with it."""
    i = early(q)
    if i is None:
        return True
    t, sign = q["times"][i], np.ones(len(i)) if q["sign"] is None else q["sign"][i]  # of what lasts a moment only the starts are here
    d = sign * (h.at(q["witness"], t + 13) - h.at(q["witness"], t - 3)) > q["value"] / 2
    return all(np.mean(d[sign == way]) > 0.8 if np.any(sign == way) else False for way in ((1,) if q["sign"] is None else (1, -1)))


def mixed(h, t, loads):
    """Which events came together with a change of a load that nobody can tell apart from them, like the computer that goes on with the lamp of the study. Only of the loads that do it often."""
    r = np.zeros(len(t), bool)
    for y in loads if len(t) else ():
        near = np.abs(h.at(y, t + 45) - h.at(y, t - 45)) > 10
        r |= near & (near.mean() > 0.3)
    return r


def explained(h, q, k):
    """A lamp draws the same watts every time, so what the meter misses must be the fault of the noise. If it misses more than that, what it feels is something else that often comes along: the hood
    over the hob. The noise is the one of the moments taken at random."""
    b = np.zeros(0) if q["glow"] is None else q["glow"][np.isfinite(q["glow"])]
    if len(b) and np.percentile(b, 90) > 1.5 * np.percentile(b, 10):
        return True  # they dim it now and then
    hits, n = tally(q, 0, k)
    least = min(share(x + q["value"] > q["value"] / 2) for x, _ in q["luck"])
    return hits / n > least or _likely(hits, n) - _likely_at(least, hits, n) < SURE


def late(h, q, every, way):
    """The hood that somebody starts after the lamp comes some seconds later. If the first reading after the command surely shows less than half of what came in the end, it is not the lamp.
    Some devices tell what they did only after a while, so what was already there half a minute before is all that is taken away."""
    i = early(q)
    if i is None:
        return False
    t, sign = q["times"][i], q["sign"][i]
    d = way * sign * (h.at(q["witness"], t + every + 3) - h.at(q["witness"], t - 30))
    edges = [d[(sign == e) & np.isfinite(d)] for e in (1, -1)]
    return any(len(v) >= 5 and median_range(v)[2] < q["value"] / 2 for v in edges)


def away(h, e):
    """It has said nothing for two days."""
    return h.end - h.history(e)[0][-1] > 2 * DAY


def possible(h, q, main, power, paces, way):
    """Could the witness notice it from where it is? The main meter feels everything. A light sensor sees its own room. Any other power sensor feels only what
    hangs from it: the numbers must say so without a doubt and, if it is a plug, the device must be in the same room."""
    f, w = q["fact"], q["witness"]
    if q["how"] == "people":
        return True  # find_links has asked only who is in the same room
    if q["how"] == "step" and leads(h, q):
        return False
    if w in main:
        return q["how"] != "step" or not late(h, q, paces[w], way.get(w, 1))
    if w not in power:
        return same_room(h, w, *f["members"])
    if q["n"] < 10 or q["hit"] < 0.8 or q["hit"] - q["chance"] < 0.5 or (q["how"] == "step" or f["domain"] in SUDDEN) and not plugged(h, q):
        return False
    own = [e for e in h.siblings(w) if e.split(".")[0] in ("switch", "light", "fan")]
    if not own:
        return True  # it measures a line, not a socket
    alone = _far(q["times"][q["now"]], np.sort(np.concatenate([h.periods(e)[0][1:] for e in own])), 60)
    return same_room(h, w, *f["members"]) and (not len(alone) or np.mean(alone) > 0.8)  # or somebody, or an automation, switched the plug on with it


# --- the search --------------------------------------------------------------------------------------------------------------------
def find_links(h, instruments, loads, upstream=(), main=None, way={}, doubts={}, taken={}, known=None):
    """`instruments`: (entity, series on the grid, seconds between readings, "power" or "light"); `loads`: entity → its steps (positions, watts, seconds between
    readings), for the plugs that measure; `upstream`: the meters (entity, whole series, seconds) where those steps must show up again; `main`: who may feel the
    whole home, if it is not `upstream`; `way`: -1 for those that count backwards; `doubts`: for each
    meter, the loads that have a meter of their own and could not be taken away from it, and in `taken` those that were, with their watts; `known`: what is remembered of the days before this history.

    Returns the links, the pairs that need more events, and everything that was tried.
    """
    single, known = facts(h), known or Memory()
    joint = together(single)
    found = single + [f for f in joint if len(f["members"]) > 1]  # alone when it can be, and also with its companions
    # every movement in the home, and who made it
    moves = [(np.r_[f["start"], f["end"][np.isfinite(f["end"])]], h.who(f["entity"])) for f in single if f["commanded"]]
    code = {w: i for i, w in enumerate(dict.fromkeys(w for _, w in moves))}
    moved = np.concatenate([t for t, _ in moves] or [np.zeros(0)])
    mover, o = np.concatenate([np.full(len(t), code[w]) for t, w in moves] or [np.zeros(0, int)]), np.argsort(moved)
    moved, mover = moved[o], mover[o]
    instruments = [(Instrument(h, e, x, every), what) for e, x, every, what in instruments]
    paces = {s.eid: s.every for s, _ in instruments}
    tried = []

    def add(f, witness, how, t, m, past, sign=None):
        """`t`: all the events, first those that are only remembered (`past`)."""
        o = np.flatnonzero(m["ok"])[np.argsort(t[m["ok"]])]
        glow = np.r_[past["b"], h.at(f["entity"], t[len(past["t"]):] + 5, 1)][o] if f["domain"] == "light" else None
        tried.append(dict({k: m[k] for k in ("value", "low", "high", "n", "first", "p", "hit", "chance", "luck")}, fact=f, witness=witness, how=how, times=t[o], hits=None if m["hits"] is None else m["hits"][o],
                          answers=m["answers"][o], sign=None if sign is None else sign[o], glow=glow, now=o >= len(past["t"]), home=None))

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
            own = [y for y in taken.get(s.eid, ()) if h.who(y) in mine]
            if own:  # the plug that measures itself was taken away from the meter to hear the others better: to be judged, it must be there
                s = Instrument(h, s.eid, s.x + sum(taken[s.eid][y] for y in own), s.every)
            unsure = [y for y in doubts.get(s.eid, ()) if h.who(y) not in mine]
            rng, past = dice(f["entity"], f["value"], s.eid), known.of(f, s.eid, "step", t)
            if len(t) and len(t) + len(past["t"]) >= 6 and not short and s.every <= 120:
                g, i = _other_days(h, rng, t)
                near, j = _around(rng, t)
                r = np.where(void | (still < 20 * (s.hop + 1)) | mixed(h, t, unsure), np.nan, sign * s.step(t))  # switched off again before the witness could look: it says nothing
                a, b = _far(g, moved, 60), _far(near, moved, 60)
                every_t, r, signs = np.r_[past["t"], t], np.r_[past["r"], r], np.r_[past["s"], sign]
                m = compare(r, [((sign[i] * s.step(g))[a], g[a]), ((sign[j] * s.step(near))[b], near[b])], every_t, past)
                if m:
                    first = m["ok"] & (every_t <= np.sort(every_t[m["ok"]])[m["first"] - 1])
                    ways = [np.median(r[first & (signs == q)]) for q in (1, -1) if (first & (signs == q)).sum() >= 4]
                    if len(ways) == 2 and min(ways) <= 0:  # it rises when it begins but does not fall when it ends: something else
                        m["p"] = 1.0
                    add(f, s.eid, "step", every_t, m, past, signs)
            if what == "power" and (short or f["domain"] not in SUDDEN):
                long = ends & ~began & (lasted > max(14, 15 * s.hop)) & (lasted < 43200)
                a, b, rest = f["start"][long], f["end"][long], np.stack([before, after])[:, long]
                if short:
                    a, b, rest = a[_far(a, others, 45)], b[_far(a, others, 45)], rest[:, _far(a, others, 45)]
                past = known.of(f, s.eid, "level", a)
                if len(a) and len(a) + len(past["t"]) >= 5:
                    g, i = _other_days(h, rng, a)
                    controls = [(s.level(g, g + (b - a)[i], rest[:, i]), g)]
                    if short:
                        near, j = _around(rng, a)
                        controls.append((s.level(near, near + (b - a)[j], rest[:, j]), near))
                    every_t = np.r_[past["t"], a]
                    m = compare(np.r_[past["r"], s.level(a, b, rest)], controls, every_t, past)
                    if m:
                        add(f, s.eid, "level", every_t, m, past)

    # plugs that measure: every step of theirs must show up, equal, on the meter upstream
    for e, (k, d, pace) in loads.items():
        t = h.grid[k]
        for m, x, every in upstream:
            past = known.of(dict(members=[e], value="load"), m, "mirror", t)
            if h.who(m) == h.who(e) or not len(t) or len(t) + len(past["t"]) < 8:
                continue
            g, i = _other_days(h, dice(e, m), t)
            r, z = jump(x, k, slower(every, pace)), jump(x, ((g - h.grid[0]) // 10).astype(int), slower(every, pace))
            ok, v = np.isfinite(r), np.isfinite(z)
            q = dict(fact=dict(entity=e, value="load", members=[e], commanded=False, domain="sensor", cls="power", start=t, end=t), witness=m, how="mirror", n=int(ok.sum()) + len(past["t"]), value=float(np.median(np.abs(d))), low=0.0, high=0.0)
            r, z = np.r_[past["r"], r[ok] / d[ok]] * q["value"], z[v] / d[i][v] * q["value"]  # as if all its steps were of the same size
            hits, luck = noticed(q, r), noticed(q, z)
            if hits.sum() >= 6 and len(luck) >= 20:
                tried.append(dict(q, p=min(past["p"], more_often(hits.sum(), len(hits), luck.sum(), len(luck))), hit=float(np.mean(hits)), chance=share(luck), times=np.r_[past["t"], t[ok]], hits=hits, answers=r, luck=[(z, g[v])],
                                  sign=None, glow=None, now=np.arange(q["n"]) >= len(past["t"]), home=None))

    # the people: who gives a command, starts a machine, opens a door or is seen by somebody else is there, and what watches the same room must notice. It proves
    # that the watcher is awake. About the lamp it proves nothing: somebody is in front of the switch also when the lamp stays dark
    people = [f for f in joint if f["domain"] in HANDS or f["cls"] in PEOPLE | DOORS]
    company, rooms = Company(h, single), {}
    for e, (k, d, _) in loads.items():
        up = h.grid[k[d > 0]]
        if len(up) >= 8:
            people.append(dict(entity=e, value="load", members=[e], commanded=False, domain="sensor", cls="power", start=up, end=up))
    for o in found:
        if o["cls"] not in PEOPLE | DOORS:
            continue
        a, b, wide = o["start"], o["until"], 60.0 if o["cls"] in PEOPLE else 45.0

        def seen(t):
            i = np.searchsorted(a, t + wide) - 1
            return (i >= 0) & (b[np.maximum(i, 0)] >= t - wide)

        def mute(t):
            """It did not answer, or it had been on for hours: a sensor stuck on "somebody is here" agrees with everybody."""
            i = np.maximum(np.searchsorted(a, t + wide) - 1, 0)
            return h.gone(o["entity"], t) | (b[i] - a[i] > 6 * 3600) & (b[i] >= t - wide)

        for f in people:
            if {h.who(e) for e in f["members"]} & {h.who(o["entity"])} or f["cls"] in PEOPLE | DOORS and o["cls"] in DOORS or not same_room(h, o["entity"], *f["members"]):
                continue
            t, room, both = np.sort(f["start"]), h.entities[f["entity"]]["area"], {h.who(e) for e in (o["entity"], *f["members"])}
            if f["cls"] not in PEOPLE | DOORS:  # a timer proves nothing, and neither does a scene that reaches other rooms too
                if room not in rooms:
                    rooms[room] = np.sort(np.concatenate([np.zeros(0)] + [q["start"] for q in single if q["commanded"] and h.entities[q["entity"]].get("area") != room]))
                alone = _far(t, rooms[room], 3)
                if (~alone).sum() >= 3 and np.mean(alone) < 0.75:
                    continue  # it is often switched from afar, with other rooms: also when it goes on by itself, nobody may be there
                t = t[~clockwork(t, h.days) & alone]
            t = t[(np.diff(t, prepend=-1e9) > 600) & (t > a[0] - DAY) & ~mute(t)]  # who uses it twice in ten minutes has not come twice
            alive = company.usual(t, both, f["cls"] in PEOPLE)
            t = t[alive(t)][-1200:]
            g, whose = _other_days(h, dice(f["entity"], f["value"], o["entity"]), t)
            ok = _far(g, np.sort(f["start"]), 180) & ~mute(g) & alive(g)
            g, whose, past = g[ok], whose[ok], known.of(f, o["entity"], "people", t)
            if len(t) + len(past["t"]) < 6 or len(g) < 20:
                continue
            i = np.searchsorted(a, t, side="right") - 1
            late = np.where(i >= 0, t - a[np.maximum(i, 0)], np.inf)
            if f["commanded"] and np.mean(late < 3) > 0.5:
                continue  # the sensor itself switches it on, through an automation: it cannot be its own witness
            hits, luck = np.r_[past["r"] > 0.5, seen(t)], seen(g)
            p = min(past["p"], more_often(hits.sum(), len(hits), luck.sum(), len(g))) if len(past["t"]) or steady(t, hits, luck, whose) < 0.01 else 1.0
            tried.append(dict(fact=f, witness=o["entity"], how="people", n=len(hits), value=float(np.mean(hits)), low=0.0, high=0.0, p=p, seen=known.seen(o["entity"], a), home=np.r_[past["home"] > 0.5, np.minimum(*company.around(t, both)) > 0],
                              hit=float(np.mean(hits)), chance=float((luck.sum() + 1) / (len(luck) + 2)), times=np.r_[past["t"], t], hits=hits, sign=None, glow=None, now=np.arange(len(hits)) >= len(past["t"])))

    main, power = {m for m, *_ in upstream} if main is None else main, {s.eid for s, what in instruments if what == "power"}
    links, pending = [], []
    for q, ok in zip(tried, survivors([q["p"] for q in tried], 0.001)):
        q["per_day"] = q["n"] / max(1.0, (h.end - q["times"][0]) / DAY)
        q["days"], q["broken"], q["valid"], q["once"], q["weak"], q["sure"] = np.inf, None, False, False, False, HABITS if q["how"] == "people" else SURE
        q["keep"], q["until"] = not q["now"].all(), None  # what is remembered stays, until it is found out. `until`: when it broke, if it did
        least = 5.0 if q["witness"] in power else 2.0 if q["how"] == "step" else 0.0
        if q["hits"] is None or q["value"] < least or q["hit"] - q["chance"] < 0.15:
            continue
        q["elsewhere"] = ok and q["witness"] not in power and q["how"] == "step" and not same_room(h, q["witness"], *q["fact"]["members"])  # a light sensor that sees the lamp of another room (see wrong_room)
        if not possible(h, q, main, power, paces, way):
            q["keep"] &= away(h, q["witness"])  # who does not answer tonight will be asked again when it is back
            continue
        q["keep"] |= ok or q["p"] < 0.05 and len(q["fact"]["members"]) == 1
        if ok:
            if q["how"] == "people":
                k, broken = blinded(h, q, q["seen"])
            else:
                k, broken = break_point(q["hits"], q["chance"], q["times"], h.end, 0.7 if q["how"] == "mirror" else 0.0, q["sure"], 0.5 if q["how"] == "mirror" else 0.25), {}
            what, q["hit"], sound = None, float(np.mean(q["hits"])), q
            j = None if k is None else healed(q["hits"][k:], q["times"][k:], np.divide(*tally(q, 0, k)), q["chance"])
            if j is not None:  # somebody repaired it: what it did in between counts no more
                ok = (np.arange(q["n"]) < k) | (np.arange(q["n"]) >= k + j)
                sound, k = dict(q, hits=q["hits"][ok], times=q["times"][ok]), None
                q["hit"] = float(np.mean(sound["hits"]))
            q["until"] = None if k is None else float(q["times"][k]) - 1
            if k is not None and "answers" in q:
                what, before, after = why(q, k)
                if what == "deaf" or what in ("dead", "sometimes") and dimmed(h, q, q["times"][k], 0.5):
                    q["once"] = True  # it was seen, now nobody can say
                    continue
                if what in ("weaker", "noisy"):
                    q["until"] = None
                if what == "weaker":
                    q["weaker"] = dict(when=float(q["times"][k]), before=before, after=after)
                    q["hits"] = q["answers"] > np.where(np.arange(q["n"]) < k, before, after) / 2
                    q["hit"], q["chance"], q["value"], k = float(np.mean(q["hits"])), max(share(x > after / 2) for x, _ in q["luck"]), after, None
                if what == "noisy":  # it works: from now on it counts how well it is seen in the noise
                    q["hit"], q["chance"], k = float(np.mean(q["hits"][k:])), max(share(noticed(q, x[g > q["times"][k]])) for x, g in q["luck"]), None
            if not strong(q["hit"] if k is None else np.mean(q["hits"][:k]), q["chance"]) or q["how"] == "step" and q["witness"] in main and not explained(h, sound, k):
                q["weak"] = True
                continue
            q["valid"], q["days"] = True, days_to_notice(q["hit"], q["chance"], q["times"], min(q["times"][0], max(h.start, q["times"][0] - DAY / 2)), h.end, q["sure"])
            if k is not None:
                q["broken"] = dict(dict(when=float(q["times"][k]), before=float(np.mean(q["hits"][:k])), n_before=int(k), after=float(np.mean(q["hits"][k:])), n_after=int(q["n"] - k), sometimes=what == "sometimes",
                                        silent=False, sure=False, most=median_range(q["answers"][k:])[2] if q["how"] in ("step", "level") else np.inf), **broken)  # what it may still leave, at most
            links.append(q)
        elif q["p"] < 0.05 and len(q["fact"]["members"]) == 1:
            q["wait"] = max(q["n"] * 0.1, q["n"] * ((3.7 / z_of(q["p"])) ** 2 - 1)) / q["per_day"]  # days still needed, if the link is real
            pending.append(q)
    blind = {q["witness"]: q["broken"] for q in links if q["how"] == "people" and q["broken"] and q["broken"]["silent"]}
    for q in links:  # who sees nothing at all any more does not see who is used too seldom to tell, either
        if q["how"] == "people" and q["witness"] in blind and not q["broken"]:
            k = int(np.searchsorted(q["times"], blind[q["witness"]]["when"] + 60))
            q["broken"] = dict(blind[q["witness"]], before=float(np.mean(q["hits"][:k])) if k else q["hit"], n_before=k, after=0.0, n_after=int(q["n"] - k), sure=False)
    return links, pending, tried


def copies(a, b):
    """Two entities that always say the same number are the same sensor, or one repeats what it heard from the other: a copy is not a witness."""
    ok = np.isfinite(a) & np.isfinite(b)
    return ok.any() and np.mean(np.abs(a - b)[ok] < 0.01) > 0.9


def companions(h, classes=("temperature", "humidity", "carbon_dioxide", "atmospheric_pressure", "pressure", "absolute_humidity")):
    """Slow links: two sensors that measure the same thing in the same room, and move together beyond the rhythm of the day, which they all share. What they agree
    by chance comes from the same two sensors, with one of them moved by a day or more. A stuck sensor follows nobody, and a thermostat feels the same air as the
    thermometer of its room. The one of another room follows too, because the weather is the same, but it cannot know how warm it is here."""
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
            what = {"temperature" if e.startswith("climate.") else h.entities[e].get("class") for e in (a, b)}
            if h.who(a) != h.who(b) and len(what) == 1 and same_room(h, a, b) and not (h.entities[a].get("service") and h.entities[b].get("service")) and not copies(value[a], value[b]):
                r = np.fft.irfft(series[a] * np.conj(series[b]), n)  # the correlation as they are, and for every shift of one of the two
                luck = r[24: n - 24]
                pairs.append(dict(a=a, b=b, r=float(r[0]), n=n, p=erfc(abs(r[0] - luck.mean()) / luck.std() / sqrt(2))))
    return [q for q, ok in zip(pairs, survivors([q["p"] for q in pairs], 0.001)) if ok and q["r"] > 0.4]
