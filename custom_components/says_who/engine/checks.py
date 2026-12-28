"""The checks. Each one looks by itself for the sensors it needs: if they are not there it says nothing, and that part of the home stays without a witness.

A check is a function that receives the case (home, main meter, links) and yields findings: how it went, the entities it judges, the ones
that prove it, the numbers for the sentences and, if useful, a chart. To add one, write a function with @check and its sentences in words.json
under the same name.

How it went, and what each word promises to who reads it:

    fault    it does not work. The data prove it, and nobody can have wanted it.
    warning  worth a look: the data prove that something changed, or is odd, but there may be a good reason that they cannot see.
    note     good to know, and it can wait.
    ok       checked, and fine.

When in doubt, the lower one. An alarm that turns out to be nothing costs the trust in all the others.
"""
import re

import numpy as np

from .house import DAY, DEAD, hour, words
from .links import DERIVED, DOORS, EYES, _far, companions, copies, dimmed, find_links, slower
from .stats import jump, least_squares, median_range, slope, slope_range, steps, survivors

CHECKS = []
HOUR = 3600.0
TROUBLE = re.compile(r"fault|fail|error|alarm|off-?grid|jam|stuck|blocked|overload|leak|störung|fehler|panne|erreur|storing|fout|guasto|errore|allarme|bloccat|inceppat|avería|fallo", re.I)
NOTHING = re.compile(r"^(no|not|none|ok|kein\w*|aucun\w*|geen|nessun\w*|sin|ninguna?|0)\b|^no(?=error|fault|alarm)|\b(cleared|resolved|ok|none|off|false|inactive|disabled|disarmed|0)$", re.I)
GUARDS = {"camera", "alarm_control_panel", "siren", "media_player"}  # when these say "alarm", it is their job
MEASURES = {"temperature", "humidity", "illuminance", "power", "voltage", "current", "battery", "energy", "carbon_dioxide", "pm25", "pressure", "atmospheric_pressure", "moisture", "signal_strength"}
AIR = ("temperature", "humidity", "carbon_dioxide", "pressure", "atmospheric_pressure", "pm25")
ALARMS = ("problem", "tamper", "safety", "smoke", "gas", "moisture", "carbon_monoxide")  # not "heat" and "cold": a boiler uses them to say that it is on


def check(code):
    def add(f):
        CHECKS.append((code, f))
        return f
    return add


def finding(state, about, by=(), chart=None, kind=None, **values):
    return dict(state=state, about=list(about), by=[e for e in by if e], chart=chart, kind=kind, values=values)


class Case:
    """What several checks share: the main meter, the loads that already have a meter, and the links. All of it found in the data."""

    def __init__(self, home):
        self.home = h = home
        power = [p for p in h.find("sensor", "power") if len(h.numbers(p)[0]) > 20 * (1 if h.entities[p]["platform"] in DERIVED else h.days)]  # an estimate speaks only when the device does
        self.steps, self.pace = {p: steps(h.on_grid(p)) for p in power}, {p: self._every(p) for p in power}
        self.real = [p for p in power if h.entities[p]["platform"] not in DERIVED]
        self.agree = {}  # (upstream, load) → slope, spread, number of steps
        for x in power:
            for y in power:
                k, d = self.steps[y]
                if h.who(x) != h.who(y) and len(k) >= 8:
                    r = self.answer(x, y)
                    ok = np.isfinite(r)
                    if ok.sum() >= 8:
                        b = float(slope(d[ok], r[ok]))
                        self.agree[x, y] = b, float(np.median(np.abs(r[ok] - b * d[ok]) / np.abs(d[ok]))), int(ok.sum())
        self.light = [s for s in h.find("sensor", "illuminance") if len(h.numbers(s)[0]) > 20]
        self.meter = self._find_meter()
        self.meters = [self.meter] + [p for p in self.real if p != self.meter and self._same_box(p)] if self.meter else []
        self.every, self.way, self.quiet, upstream = self._every(self.meter) if self.meter else 0.0, {}, {}, []
        for m in self.meters:  # each meter without the loads that have their own: more silence, to hear the others
            loads = [y for y in self.real if y not in self.meters and self.feels(m, y)]
            self.way[m] = 1 if not loads or np.median([self.agree[m, y][0] for y in loads]) > 0 else -1
            whole = self.way[m] * h.on_grid(m)
            self.quiet[m] = whole - sum((np.nan_to_num(h.at(y, h.grid)) for y in loads), np.zeros(len(h.grid)))
            upstream.append((m, whole, self._every(m)))
        self.links, self.pending, self.tried = find_links(h, self._instruments(self.real), {y: (*self.steps[y], self.pace[y]) for y in self.real if y not in self.meters}, upstream)
        self.companions = companions(h)

    def answer(self, x, y):
        """How much x changes at every step of y."""
        return jump(self.home.on_grid(x), self.steps[y][0], slower(self.pace[x], self.pace[y]))

    def _every(self, e):
        d = np.diff(self.home.numbers(e)[0])
        d = d[d < 900]
        return float(np.clip(np.median(d), 10, 600)) if len(d) else 60.0

    def _instruments(self, power):
        h = self.home
        return ([(p, self.quiet.get(p, h.on_grid(p)), self._every(p), "power") for p in power]
                + [(s, h.on_grid(s), min(self._every(s), 30.0), "light") for s in self.light])

    def feels(self, x, y):
        b, spread, _ = self.agree.get((x, y), (0, 9, 0))
        return 0.7 < abs(b) < 1.3 and spread < 0.35

    def _same_box(self, p):
        """Three phases, or two, without a total: each one hears a part of the home. They are the same device, or parts of one that differ by a letter or a number."""
        a, b = self.home.entities[p], self.home.entities[self.meter]

        def bare(e):
            return re.sub(r"\b[^\W\d_]?\d*\b", "", (e.get("name") or "").lower()).split()
        return self.home.who(p) == self.home.who(self.meter) or bool(a.get("parent")) and a["parent"] == b.get("parent") or bool(a.get("via")) and a["via"] == b.get("via") and bare(a) == bare(b) != []

    def _find_meter(self):
        """The main meter: the one that repeats the steps of the plugs that measure or, without them, the one that hears more devices switch on."""
        h = self.home
        fresh = [x for x in self.real if h.end - h.history(x)[0][-1] < 2 * DAY]
        if not fresh:
            return None
        votes = {x: (sum(self.feels(x, y) for y in self.real), -np.mean([self.agree[x, y][1] for y in self.real if self.feels(x, y)] or [9])) for x in fresh}
        best = max(votes, key=votes.get)
        if votes[best][0]:
            return best
        links = find_links(h, [(p, h.on_grid(p), self._every(p), "power") for p in fresh], {})[0]
        heard = {x: len({h.who(q["fact"]["entity"]) for q in links if q["witness"] == x}) for x in fresh}
        best = max(heard, key=heard.get)
        if heard[best]:
            return best
        said = [s.get("stat_rate") for s in h.energy.get("energy_sources", []) if s.get("type") == "grid"]
        names = {"house", "home", "grid", "mains", "total", "consumption", "netz", "haus", "zähler", "compteur", "maison", "meter", "huis", "casa", "rete", "generale", "red"}
        alone = [x for x in fresh if not any(f.split(".")[0] in ("switch", "light") for f in h.siblings(x))]
        return next((x for x in alone if x in said), None) or next((x for x in alone if words(x) & names), None)


# --- links -------------------------------------------------------------------------------------------------------------------------
@check("broken_link")
def broken_link(x):
    """A witness that always saw a device, and from some moment on sees it no more. The suspect is who lost all its links."""
    h, alive, lost, done = x.home, {}, {}, set()
    own = {(q["fact"]["entity"], q["witness"]) for q in x.links if len(q["fact"]["members"]) == 1}
    links = [q for q in x.links if len(q["fact"]["members"]) == 1 or not any((e, q["witness"]) in own for e in q["fact"]["members"])]  # a group speaks only when none of its members can

    def goes_on(q, side):
        """Since that moment, does somebody else notice the device (side "fact"), or the witness something else (side "witness"), as often as always?"""
        who = set(q["fact"]["members"]) if side == "fact" else {h.who(q["witness"])}
        for v in links:
            mine = who & set(v["fact"]["members"]) if side == "fact" else h.who(v["witness"]) in who
            since = v["hits"][v["times"] > q["broken"]["when"]]
            if mine and not v["broken"] and v["how"] != "people" and np.sum(since) >= 3 and np.mean(since) > 0.8 * v["hit"]:  # a lamp that works every other time is still noticed, but less
                return True
        return False
    links = [q for q in links if not (q["broken"] and q["how"] != "people" and goes_on(q, "fact") and goes_on(q, "witness"))]  # both work: only this pair no longer matches
    for q in links:  # who watches the people says nothing about the lamp they switch on
        for s in {h.who(q["witness"])} | (set() if q["how"] == "people" and q["fact"]["cls"] not in DOORS else {h.who(q["fact"]["entity"])}):
            (lost if q["broken"] else alive).setdefault(s, []).append(q)
    for b, v in lost.items():  # many devices that lose the same witness on the same day: they did not all break, something changed at the witness
        v = [q for q in v if h.who(q["witness"]) == b and q["how"] != "people" and h.who(q["fact"]["entity"]) != b]
        when, theirs = [q["broken"]["when"] for q in v], {h.who(q["fact"]["entity"]): q for q in v}
        if len(theirs) >= 2 and max(when) - min(when) < 2 * DAY and len(lost[b]) >= len(alive.get(b, [])):
            q = max(v, key=lambda q: q["n"] * (q["hit"] - q["chance"]))
            done |= {b, *theirs}
            yield finding("warning", [q["witness"]], [q["fact"]["entity"] for q in theirs.values()], kind="common", when=min(when), n=len(theirs), before=100 * float(np.mean([q["broken"]["before"] for q in v])),
                          after=100 * float(np.mean([q["broken"]["after"] for q in v])), which=", ".join(h.name(q["fact"]["entity"]) for q in list(theirs.values())[:4]) + ("…" if len(theirs) > 4 else ""))
    for q in sorted((q for q in links if q["broken"]), key=lambda q: q["broken"]["when"]):
        a, b = h.who(q["fact"]["entity"]), h.who(q["witness"])
        blame = {s: len(lost[s]) / (len(lost[s]) + sum(v["times"][-1] > q["broken"]["when"] for v in alive.get(s, []))) for s in (a, b) if s in lost}
        if q["how"] != "people" and still_speaks(h, q["witness"], q["broken"]["when"]):
            blame[b] /= 2  # it still measures the rest of the home, so it works
        if q["how"] == "people" and q["fact"]["cls"] not in DOORS:
            blame[a] = 0  # seen only by who watches the people: this says nothing about the device, the suspect is the watcher
        sure = abs(blame[a] - blame[b]) > 0.25
        s = a if blame[a] >= blame[b] else b
        if s in done:
            continue
        done.add(s)
        worst = max((v for v in lost[s]), key=lambda v: v["n"] * (v["hit"] - v["chance"])) if sure else q
        w, its = worst["broken"], s == h.who(worst["fact"]["entity"])
        about = worst["fact"]["members"] if its else [worst["witness"]]
        wanted = its and worst["fact"]["domain"] == "switch" or not its and "camera" in (h.entities[about[0]].get("domains") or ())  # there may be nothing plugged in any more, and a camera may have been told to look away
        proven = sure and not w["sometimes"] and not wanted and (its if worst["how"] != "people" else not awake(h, about[0], w["when"]))  # habits change: who watches people is broken only if it sees nothing at all
        yield finding("fault" if proven else "warning", about, [worst["witness"] if its else worst["fact"]["entity"]],
                      kind="either" if not sure else "together" if its and len(worst["fact"]["members"]) > 1 else "sometimes" if w["sometimes"] else "eye" if worst["how"] == "people" else "deaf" if not its else None, how=worst["how"], lux=worst["witness"] in x.light, when=w["when"], before=100 * w["before"], after=100 * w["after"], n_before=w["n_before"], n_after=w["n_after"], chance=100 * worst["chance"], links=len(lost[s]),
                      chart=dict(type="hits", t=worst["times"], h=worst["hits"], when=w["when"], chance=worst["chance"]))


def awake(h, e, when):
    """Has a sensor noticed anything after that moment?"""
    return any(np.any((h.periods(f)[2] == "on") & (h.periods(f)[0] > when)) for f in [e, *h.siblings(e)] if h.entities[f].get("class") in EYES | DOORS)


def still_speaks(h, e, when):
    """Does an instrument change as often as it did before?"""
    t = h.numbers(e)[0]
    n, days = np.sum(t > when), (h.end - when) / DAY
    return n / max(days, 0.01) > 0.4 * (len(t) - n) / max((when - h.start) / DAY, 0.01)


@check("never_seen")
def never_seen(x):
    """The witness sees every other device of this kind, but never this one: it was already broken when the history began."""
    h, done = x.home, set()
    felt = {p["fact"]["entity"] for p in x.links if p["how"] != "people" and not p["broken"] and len(p["fact"]["members"]) == 1}  # somebody else feels them: they work
    for q in x.tried:
        f = q["fact"]
        if q["valid"] or q["once"] or q["n"] < 10 or len(f["members"]) > 1 or f["entity"] in felt | done or not (f["domain"] in ("cover", "climate") and q["witness"] in x.meters or f["domain"] == "light" and q["witness"] in x.light) or q["how"] == "mirror":
            continue
        room = h.entities[f["entity"]].get("area")
        if f["domain"] == "light" and (room is None or h.entities[q["witness"]].get("area") != room):
            continue  # a light sensor answers only for its own room
        peers = [p for p in x.links if p["witness"] == q["witness"] and p["how"] == q["how"] and p["fact"]["domain"] == f["domain"] and not p["broken"] and len(p["fact"]["members"]) == 1
                 and (f["domain"] != "light" or h.entities[p["fact"]["entity"]].get("area") == room)]
        # one shutter is like another; two thermostats may start very different machines, so one alone is not enough. And no other meter must have felt it: there may be two of them, or three phases
        if len(peers) >= (2 if f["domain"] == "climate" else 1) and max(p["high"] for p in x.tried if p["fact"] is f and p["how"] == q["how"] and (p is q or p["witness"] in x.real and q["witness"] in x.real)) < (0.15 if len(peers) == 1 else 0.35) * min(p["low"] for p in peers):
            done.add(f["entity"])
            yield finding("warning", f["members"], [q["witness"]], n=q["n"], value=q["value"], most=q["high"], least=min(p["value"] for p in peers), top=max(p["value"] for p in peers), peers=len(peers),
                          unit="W" if q["witness"] in x.real else "lx")


@check("weaker")
def weaker(x):
    """It still works, but it leaves a smaller trace than before, and nobody dimmed it."""
    h, done = x.home, set()
    for q in sorted((q for q in x.links if q.get("weaker") and len(q["fact"]["members"]) == 1), key=lambda q: q["witness"] not in x.meters):
        e, w = q["fact"]["entity"], q["weaker"]
        if e in done:
            continue
        done.add(e)
        if not dimmed(h, q, w["when"], 0.8):
            yield finding("note", [e], [q["witness"]], when=w["when"], before=w["before"], after=w["after"], unit="lx" if q["witness"] in x.light else "W")


@check("wrong_room")
def wrong_room(x):
    """A lamp that is seen mostly from another room: its name or its area is wrong."""
    h, lamps = x.home, {}
    for q in x.links:
        if q["witness"] in x.light and q["fact"]["domain"] in ("light", "switch") and len(q["fact"]["members"]) == 1:
            lamps.setdefault(q["fact"]["entity"], []).append(q)
    for e, v in lamps.items():
        best = max(v, key=lambda q: q["value"])
        here, there = h.entities[e].get("area"), h.entities[best["witness"]].get("area")
        if here and there and here != there and any(h.entities[s].get("area") == here for s in x.light) and not any(h.entities[q["witness"]].get("area") == here for q in v):
            yield finding("warning", best["fact"]["members"], [best["witness"]], value=best["value"], area=here, real=there, hit=100 * best["hit"])


# --- things that live by themselves, and things that went away ----------------------------------------------------------------------
@check("stopped")
def stopped(x):
    """A fridge or a pump starts by itself, day and night. When nothing happens there is no witness to ask, so its own rhythm testifies: it has not started, or
    not stopped, for much longer than ever."""
    h = x.home
    for y in x.real:
        k, d = x.steps[y]
        up, down, size = h.grid[k[d > 0]], h.grid[k[d < 0]], d[d > 0]
        if y in x.meters or len(up) < 40 or not len(down):
            continue
        if np.median(np.abs(size / np.median(size) - 1)) > 0.3:
            continue  # its steps are never the same: a battery, a panel, many things together
        i = np.searchsorted(down, up)
        until = np.where(i < len(down), down[np.minimum(i, len(down) - 1)], h.end)
        runs = (until - up)[i < len(down)]
        if not len(runs):
            continue
        away = [(a, b) for a, b, s in zip(*h.periods(y)) if s in DEAD] + [r for r in h.restarts if r[1] - r[0] > 600]
        rest = [b - a for a, b in zip(up[:-1], up[1:]) if b - a < HOUR or not any(p < b and q > a for p, q in away)]
        if max(rest) > 6 * HOUR or up[-1] - up[0] < 5 * DAY:
            continue  # it sleeps at night: people start it, or a timer
        watts = h.on_grid(y)
        working = np.median(watts[np.isfinite(watts)][-180:]) > np.nanmedian(watts[np.maximum(k[d > 0] - 2, 0)]) + 0.5 * np.median(size)
        hidden = 0.5 * np.median(up[1:] - until[:-1] if working else runs)  # while the plug does not answer nobody knows, but a whole pause, or a whole run, takes its time
        parts, last = [], up[-1]  # how long it was watched since its last start, hole by hole
        for p, q in sorted(r for r in away if r[1] - r[0] > hidden and r[1] > last):
            parts.append(max(0.0, p - last))
            last = max(last, q)
        parts.append(max(0.0, h.end - last))
        now, usual = max(parts), float(runs.max() if working else max(rest))
        off = [e for e in h.siblings(y) if e.split(".")[0] in ("switch", "light") and h.periods(e)[2][-1:].tolist() == ["off"]]
        bad = now > (max(DAY, 3 * usual) if working else max(6 * HOUR, 3 * usual))
        if last > h.end - 60 and not bad:
            continue  # it is the plug that does not answer
        steady = max(rest) < 6 * np.median(rest)  # a fridge keeps its rhythm. What follows the weather, like a dehumidifier, may simply have nothing to do
        yield finding("ok" if not bad else "fault" if steady and not working else "warning", [y], kind=None if not bad else "runs" if working else "off" if off else None, hours=sum(parts) / HOUR, usual=usual / HOUR,
                      per_day=len(up) / ((up[-1] - up[0]) / DAY), limit=max(6 * HOUR, 3 * max(rest)) / HOUR,
                      chart=week(h, up, until, red=up[-1] if working else None, silence=None if working else until[-1]) if bad else None)


def week(h, a, b, red=None, silence=None):
    """The last seven days, one row each: when it worked, from when on it is wrong, and since when it is silent."""
    ok = b > h.end - 7 * DAY
    return dict(type="days", runs=[[int(p), int(q)] for p, q in zip(a[ok], b[ok])], since=h.end - 7 * DAY, until=h.end, red=red, silence=silence)


@check("gone")
def gone(x):
    """Devices that used to answer, and now have been away for longer than ever. Those that left in the same moment have the same cause."""
    h, per, away = x.home, {}, []
    for e, d in h.entities.items():
        if h.watched(e) >= 3 and e.split(".")[0] != "automation" and not d.get("service"):
            per.setdefault(h.who(e), []).append(e)
    for v in per.values():
        told = [h.periods(e) for e in v]
        if any(s[-1] != "unavailable" for _, _, s in told) or max(h.alive(e) for e in v) < 0.02:
            continue  # it answers, or it never did
        since = max(a[-1] for a, _, _ in told)
        a, b, s = max(told, key=lambda q: len(q[0]))
        longest = max((b - a)[:-1][s[:-1] == "unavailable"], default=0.0)
        if h.end - since > max(DAY, 3 * longest):
            away.append((since, v))
    away.sort(key=lambda q: q[0])
    while away:
        same = [q for q in away if q[0] - away[0][0] < 600]
        away = away[len(same):]

        def matters(e):  # lamps, plugs and players may be off at the wall, and an air conditioner that was already off may be off at the breaker
            if e.startswith("climate."):
                return next((s for s in h.periods(e)[2][::-1] if s not in DEAD), "off") != "off"
            return e.split(".")[0] in ("cover", "lock", "valve") or h.entities[e].get("class") in EYES | DOORS | set(ALARMS) | set(AIR) and not h.entities[e].get("category")
        needed = any(matters(e) for _, v in same for e in v)
        yield finding("fault" if needed else "warning", [max(v, key=lambda e: (e.split(".")[0] in COMMANDS, not h.entities[e].get("category"))) for _, v in same], kind="together" if len(same) > 1 else None,
                      n=len(same), when=same[0][0], days=(h.end - same[0][0]) / DAY)


@check("water")
def water(x):
    """A cistern that leaks never sleeps. Where only people use water, every day has hours without any."""
    h = x.home
    for e in h.find("sensor", "water", test=lambda e: e.get("kind") in ("total", "total_increasing") and e["platform"] not in DERIVED):
        t, v = h.numbers(e)
        flows = t[1:][np.diff(v) > 0]
        if len(flows) < 50 or h.watched(e) < 5:
            continue
        pause = np.r_[flows[1:], h.end] - flows
        days = [pause[(flows > a) & (flows <= a + DAY)] for a in np.arange(h.end - DAY, max(t[0], h.start), -DAY)]  # from the last one back
        streak = next((i for i, p in enumerate(days) if not len(p) or p.max() > 2 * HOUR), len(days))
        g = np.arange(h.end - 2 * DAY, h.end - 2 * HOUR, 600.0)
        two_hours = h.at(e, g + 2 * HOUR) - h.at(e, g)
        least = 12 * float(np.percentile(two_hours[two_hours >= 0], 5)) if (two_hours >= 0).any() else 0.0  # what flows when nobody opens a tap; some meters start again from zero every day
        unit = h.entities[e].get("unit") or ""
        cut = np.flatnonzero(np.diff(flows) > 900)  # closer than a quarter of an hour is the same flow
        yield finding("warning" if streak >= 3 else "ok", [e], days=streak, loss=least * (1000 if unit == "m³" else 1), unit="L" if unit == "m³" else unit,
                      chart=week(h, flows[np.r_[0, cut + 1]] - 60, flows[np.r_[cut, len(flows) - 1]], red=h.end - streak * DAY) if streak >= 3 else None)


# --- electricity -------------------------------------------------------------------------------------------------------------------
@check("meters")
def meters(x):
    """Two instruments that measure the same load must tell the same step. An estimate must look like the truth."""
    h, out = x.home, []
    moves = {}
    for e in h.find(("light", "switch", "fan", "cover", "media_player")):
        a, _, v = h.periods(e)
        moves.setdefault(h.who(e), []).append(a[1:][~np.isin(v[1:], DEAD) & ~np.isin(v[:-1], DEAD)])
    moves = {w: np.sort(np.concatenate(t)) for w, t in moves.items()}
    for y in h.find("sensor", "power"):
        heard = {m: abs(x.agree[m, y][0]) for m in x.meters if (m, y) in x.agree and x.agree[m, y][2] >= 12}
        if y in x.meters or not heard:
            continue
        meter = x.meter if heard.get(x.meter, 0) > 0.3 else max(heard, key=heard.get)  # its own phase
        k, d = x.steps[y]
        t, r, estimate, mine = h.grid[k], x.way[meter] * x.answer(meter, y), y not in x.real, h.who(y)
        if estimate:  # whose estimate is it? If it follows no command it is of no device (the forecast of the panels, for example)
            follows = {w: 1 - np.mean(_far(t, m, 25)) for w, m in moves.items()}
            mine = max(follows, key=follows.get, default=None)
            if mine is None or follows[mine] < 0.7:
                continue
        others = np.sort(np.concatenate([np.zeros(0)] + [m for w, m in moves.items() if w != mine]))
        ok = np.isfinite(r) & _far(t, others, 45)  # who switches on the plug often switches on a lamp too
        if ok.sum() < 12:
            continue
        b, lo, hi, there, here = gathers(r[ok] / d[ok])
        if estimate and ok.sum() >= 30:  # an estimate is often wrong by a different amount each time, so it does not gather anywhere: here the mean says more
            q = slope_range(d[ok], r[ok])
            if 0.05 < q[1] and q[2] < 0.5:
                (b, lo, hi), there, here = q, ok.sum(), 0
        if there < max(6, 0.15 * ok.sum()):
            continue  # the main meter does not feel this load, or not clearly: another line, not a fault
        off = (hi < 0.8 or lo > 1.25) and there - here > 3 * np.sqrt(there + here)
        if not off and not 0.8 <= b <= 1.25:
            continue  # neither right nor surely wrong
        i = np.argsort(-np.abs(d[ok]))[:120]
        out.append(finding("warning" if off else "ok", [y], [meter], kind="estimate" if off and estimate else None, n=int(ok.sum()), ratio=b, off=100 * abs(b - 1), times=1 / max(b, 0.02), low=lo, high=hi,
                           chart=dict(type="points", x=d[ok][i], y=r[ok][i], line=b, ideal=1.0, xlabel="step_plug", ylabel="step_meter")))
    for meter in dict.fromkeys(r["by"][0] for r in out):  # plugs that are all wrong by the same amount agree with each other: the odd one is the meter
        mine = [r for r in out if r["by"][0] == meter]
        real = [r for r in mine if r["about"][0] in x.real]
        odd = [r for r in real if r["state"] != "ok"]
        ratio = np.array([r["values"]["ratio"] for r in odd])
        if len(odd) >= 2 and len(odd) > 0.7 * len(real) and ratio.max() < 1.25 * ratio.min():
            same = [r for r in mine if r["state"] != "ok" and 0.8 < r["values"]["ratio"] / np.median(ratio) < 1.25]  # with the estimates that say the same
            out = [r for r in out if all(r is not o for o in same)] + [finding("warning", [meter], [r["about"][0] for r in odd], kind="main", n=len(odd), ratio=float(np.median(ratio)), which=", ".join(h.name(r["about"][0]) for r in odd[:4]) + ("…" if len(odd) > 4 else ""))]
    yield from out


def gathers(q, wide=0.12):
    """Around which value most of the ratios gather, with its interval, how many are there and how many are around 1. The lamp that somebody switches on together
    with the plug adds its own watts now and then: the mean would believe it, the crowd does not."""
    q = np.sort(np.log(q[q > 0.05]))
    if len(q) < 6:
        return 1.0, 0.0, 9.0, 0, 0
    a, b = np.searchsorted(q, q - wide), np.searchsorted(q, q + wide, side="right")
    i = int(np.argmax(b - a))
    middle, lo, hi = median_range(q[a[i]:b[i]])
    return float(np.exp(middle)), float(np.exp(lo)), float(np.exp(hi)), int(b[i] - a[i]), int(np.sum(np.abs(q) < wide))


def voltmeters(h):
    """Who measures the mains, and the voltage that it should have. Solar panels rest at night, a battery has a voltage of its own, a charger measures only while it works."""
    r = {}
    for v in h.find("sensor", "voltage", "V"):
        u = h.at(v, h.grid[::60]) if len(h.numbers(v)[0]) > 100 else np.zeros(0)
        u = u[np.isfinite(u)]
        if len(u) > 100:
            low, middle, high = np.percentile(u, [5, 50, 95])
            nominal = 230 if (h.zone or "").startswith("Europe/") and middle > 160 else min((100, 110, 120, 127, 220, 230), key=lambda n: abs(middle - n))
            if abs(middle / nominal - 1) < 0.1 and low > 0.75 * middle and high < 1.25 * middle:
                r[v] = nominal
    return r


@check("line")
def line(x):
    """How much the voltage gives way when the home draws current: the resistance of the line before that point.

    The moments are those of the loads, never those of the voltmeter: many speak only when the voltage has changed enough, and to listen only then
    would make every line look bad. The loads it did not notice count as zero.
    """
    h = x.home
    whole = {o for o, y in x.agree if x.feels(o, y) and o in x.real} | set(x.meters)
    for v in voltmeters(h):
        u, tries = h.on_grid(v), []
        own = np.sort(np.concatenate([np.zeros(0)] + [h.grid[x.steps[y][0]] for y in x.real if y not in whole and h.who(y) == h.who(v)]))  # at the end of a long cable: what it draws itself says more of that cable than of the line of the home
        for o in whole:
            p, hop = h.on_grid(o), slower(x.pace[o], 20)
            k = steps(p, 1000)[0]
            di, du = jump(p / u, k, hop), jump(u, k, hop)
            ok = np.isfinite(di) & np.isfinite(du) & (np.abs(di) > 3) & _far(h.grid[k], own, 30)
            if ok.sum() >= 20 and du[ok].any():
                tries.append((float(np.corrcoef(di[ok], du[ok])[0, 1]), o, di[ok], du[ok]))
        if not tries:
            continue
        r, o, di, du = max(tries, key=lambda p: abs(p[0]))  # with a battery in the home, only the meter towards the grid knows the current of the line
        way = -1 if r > 0 else 1  # some meters count backwards
        b, lo, hi = slope_range(di * way, du, least_squares)
        z, lo, hi = -b, -hi, -lo
        if lo <= 0 or abs(r) < 0.3:
            continue
        volts = float(np.median(h.numbers(v)[1]))
        limit = 0.47 * (volts / 230) ** 2  # the reference impedance of IEC TR 60725, 0.4 + j0.25 ohm at 230 V
        i = np.argsort(-np.abs(di))[:200]
        yield finding("warning" if lo > limit else "ok", [v], [o], ohm=z, low=lo, high=hi, limit=limit, n=len(di), drop=z * 6000 / volts, watts=z * (6000 / volts) ** 2,
                      chart=dict(type="points", x=(di * way)[i], y=du[i], line=-z, ideal=-limit, xlabel="current", ylabel="volts"))


@check("voltage")
def voltage(x):
    """The voltage against EN 50160: 95% of the 10 minute means within 10%, and never under 85%."""
    h = x.home
    for v, nominal in voltmeters(h).items():
        t, u = h.numbers(v)
        tt = np.arange(t[0] + 60, t[-1], 30.0)
        n = len(tt) // 20
        if n < 100:
            continue
        with np.errstate(all="ignore"):
            m = h.at(v, tt, max_age=6 * HOUR)[: n * 20].reshape(n, 20).mean(1)
        m = m[np.isfinite(m)]
        out = 100 * float(np.mean(np.abs(m / nominal - 1) > 0.10))
        lowest, highest = float(np.percentile(u, 0.01)), float(np.percentile(u, 99.99))
        yield finding("warning" if out > 5 else "ok", [v], (), lowest=lowest, highest=highest, out=out, days=len({int(a // DAY) for a in t[u < 0.9 * nominal]}),
                      low=0.9 * nominal, high=1.1 * nominal, trip=0.85 * nominal, nominal=nominal, chart=dict(type="bars", v=m, limits=[0.9 * nominal, 1.1 * nominal], xlabel="volts10"))


# --- faults that a device admits, and what comes before them -------------------------------------------------------------------------
def episodes(h, entities):
    """The times when a device says that something is wrong, joined when less than 3 minutes apart: start, end, what it said."""
    parts = []
    for e in entities:
        a, b, s = h.periods(e)
        said = set(s)
        for v in said if len(said) < 60 else ():  # more than that is free text, like the title of a song
            t = re.sub(r"_|(?<=[a-z])(?=[A-Z])", " ", v).strip()  # "no_error", "NoError"
            if v not in DEAD and TROUBLE.search(t) and not NOTHING.search(t) and (b - a)[s == v].sum() < 0.2 * (h.end - h.start):
                parts += [(a[i], b[i], v) for i in np.where(s == v)[0]]
    r = []
    for a, b, v in sorted(parts):
        if r and a - r[-1][1] < 180:
            r[-1][1] = max(b, r[-1][1])
            r[-1][2].append(v)
        else:
            r.append([a, b, [v]])
    return r


@check("faults")
def faults(x):
    """The faults a device admits, and what changes in the home just before."""
    h, per = x.home, {}
    for e in h.find("sensor", test=lambda e: not e.get("unit") and not e.get("kind") and not e.get("service") and not GUARDS & set(e.get("domains") or ())):
        per.setdefault(h.who(e), []).append(e)
    for entities in per.values():
        ep = episodes(h, entities)
        if len(ep) < 3:
            continue

        def what(e):  # a message of error says more than the name of a mode
            parts = [p.strip() for v in e[2] for p in v.split(",")]
            return next((p for p in parts if re.search(r"fail|error|errore|fehler|erreur", p, re.I)), next((p for p in parts if TROUBLE.search(p)), parts[0]))
        kinds = [what(e) for e in ep]
        count = {k: kinds.count(k) for k in dict.fromkeys(kinds)}
        start, kinds = np.array([e[0] for e in ep]), np.array(kinds)
        before = [dict(r, fault=k) for k, n in count.items() if n >= 6 for r in precursors(x, start[kinds == k], start, entities)[:2]]
        hours = [dict(fault=k, n=n, since=w[0], until=w[1]) for k, n in count.items() if n >= 6 for w in [time_of_day(start[kinds == k])] if w]
        best = min(before, key=lambda r: r["p"]) if before else None
        e = max(entities, key=lambda e: len({v for v in h.periods(e)[2] if TROUBLE.search(v)}))
        extra = {} if not best else dict(cause=h.entities[best["sensor"]]["name"], fault=best["fault"], n_fault=count[best["fault"]], then=best["then"], usually=best["usually"], unit=h.entities[best["sensor"]].get("unit") or "", p=best["p"])
        old = h.end - ep[-1][1] > 10 * DAY  # it admits them by itself, and goes on: worth a look, unless it stopped long ago
        yield finding("note" if old else "warning", [e], [best["sensor"]] if best else [], kind="cause" if best else None, times=len(ep), days=h.days, last=ep[-1][0], per_day=len(ep) / h.days, minutes=sum(b - a for a, b, _ in ep) / 60,
                      kinds=", ".join("%s (%d)" % q for q in sorted(count.items(), key=lambda q: -q[1])[:3]), hours=hours, **extra,
                      chart=dict(type="before", then=best["events"], usually=best["controls"], label="%s (%s)" % (h.entities[best["sensor"]]["name"], h.entities[best["sensor"]].get("unit") or "")) if best else None)


def time_of_day(t):
    """If the faults gather in one part of the day (Rayleigh test), the hours that hold most of them."""
    hours = np.array([hour(q) for q in t])
    a = hours / 24 * 2 * np.pi
    r = np.hypot(np.cos(a).mean(), np.sin(a).mean())
    if np.exp(-len(a) * r * r) > 0.001:
        return None
    middle = np.arctan2(np.sin(a).mean(), np.cos(a).mean()) / 2 / np.pi * 24
    lo, hi = np.percentile((hours - middle + 12) % 24 - 12, [5, 95])
    return float((middle + lo) % 24), float((middle + hi) % 24)


def precursors(x, when, every, skip):
    """Which measures, 45 seconds before the faults, are not what they usually are at the same hour of the other days."""
    from math import erfc
    h, rng, rows = x.home, np.random.default_rng(3), []
    controls = [np.array([t for t in q + DAY * np.arange(-40, 41) + rng.uniform(-2700, 2700, 81) if h.start + 600 < t < h.end and np.min(np.abs(every - t)) > 1800]) for q in when]
    if min(map(len, controls)) < 5:
        return []
    tt, whose = np.concatenate(controls), np.repeat(np.arange(len(controls)), [len(k) for k in controls])
    for s in h.find("sensor", test=lambda e: e.get("kind") == "measurement"):
        if s in skip or len(h.numbers(s)[0]) < 200:
            continue
        a, b = h.at(s, when - 45, max_age=3 * HOUR), h.at(s, tt, max_age=3 * HOUR)
        ranks = {}
        for i, v in enumerate(a):
            c = b[(whose == i) & np.isfinite(b)]
            if np.isfinite(v) and len(c) >= 4:
                ranks.setdefault(int(when[i] // DAY), []).append(np.mean(c < v) + 0.5 * np.mean(c == v))
        if len(ranks) >= 5:  # ten faults in a damp afternoon are one afternoon: each day counts once. Without a link the ranks are spread evenly: mean 1/2, variance 1/12
            z = (np.mean([np.mean(v) for v in ranks.values()]) - 0.5) * np.sqrt(12 * len(ranks))
            rows.append(dict(sensor=s, p=erfc(abs(z) / 2**0.5), then=float(np.nanmedian(a)), usually=float(np.nanmedian(b)), events=a[np.isfinite(a)], controls=b[np.isfinite(b)][:400]))
    return sorted((r for r, ok in zip(rows, survivors([r["p"] for r in rows], 0.02)) if ok), key=lambda r: r["p"])


# --- sensors -----------------------------------------------------------------------------------------------------------------------
@check("blind")
def blind(x):
    """A motion sensor that never changes while its device keeps answering: it is on, but it does not see. Or one that sees somebody day and night."""
    h, per = x.home, {}
    for e in h.find("binary_sensor", tuple(EYES), test=lambda e: e["platform"] not in DERIVED):
        if h.watched(e) >= 7:
            per.setdefault(h.who(e), []).append((e, int(np.sum(h.periods(e)[2] == "on")), h.alive(e)))
    for v in per.values():
        events, days = sum(n for _, n, _ in v), max(h.watched(e) for e, *_ in v)
        stuck = {e: h.periods(e)[0][-1] for e, n, _ in v if n > 1 and h.entities[e]["class"] == "motion" and h.periods(e)[2][-1] == "on" and h.end - h.periods(e)[0][-1] > DAY}  # who measures presence may be right
        if stuck:
            yield finding("warning", list(stuck), kind="stuck", days=(h.end - max(stuck.values())) / DAY, when=max(stuck.values()))
        elif events:
            yield finding("ok", [e for e, *_ in v], n=events, per_day=events / days)
        elif max(a for *_, a in v) > 0.7:
            alarm = [f for f in h.siblings(v[0][0]) if h.entities[f].get("class") in ALARMS and list(h.periods(f)[2][-1:]) == ["on"]]
            yield finding("fault" if alarm else "warning", [e for e, *_ in v], alarm, kind="tamper" if alarm else None, days=days)


@check("alarm")
def alarm(x):
    """A warning that has been on for days: either it is true and nobody saw it, or the sensor is stuck. One that often lasts for days is its way of life: moist soil, for example."""
    h = x.home
    said = {e for r in blind(x) for e in r["by"]}
    for e in (e for e in h.find("binary_sensor", ALARMS) if e not in said):
        a, b, s = h.periods(e)
        i, danger = len(s), h.entities[e]["class"] in ("smoke", "gas", "carbon_monoxide")
        while i and s[i - 1] in ("on",) + DEAD:
            i -= 1
        before = max((b - a)[:i][s[:i] == "on"], default=0.0)
        if s[-1] != "on" or h.end - a[i] < max(48 * HOUR, 0 if danger else 3 * before) or h.entities[e]["class"] == "moisture" and not i:
            continue  # moist all the time is a plant, not a leak
        yield finding("fault" if danger else "warning", [e], days=(h.end - a[i]) / DAY, always=not i, which=h.entities[e]["name"])


@check("twins")
def twins(x):
    """Two entities of the same device that say opposite things about the same door."""
    h = x.home
    for e in h.find("sensor", test=lambda e: not e.get("unit")):
        s = h.periods(e)[2]
        said = set(s) - set(DEAD)
        doors = [f for f in h.siblings(e) if h.entities[f].get("class") in DOORS and len(h.periods(f)[0]) > 10]
        if not said or not said <= {"open", "closed", "ajar", "locked"} or not doors:
            continue
        g = h.grid[::6]

        def at(q):
            t, _, v = h.periods(q)
            return v[np.maximum(np.searchsorted(t, g, side="right") - 1, 0)]
        one, two = np.isin(at(e), ("open", "ajar", "on")), np.any([at(f) == "on" for f in doors], 0)
        off = 100 * float(np.mean(one != two))
        yield finding("warning" if off > 5 else "ok", [e], doors, off=off, one=h.entities[e]["name"], two=[h.entities[f]["name"] for f in doors], more=max(float(np.mean(one & ~two)), float(np.mean(two & ~one))) * 100, first=bool(np.mean(one & ~two) >= np.mean(two & ~one)))


@check("absent")
def absent(x):
    """Devices that were never available, and measures that never came from devices that otherwise work."""
    h, per, notes, never = x.home, {}, [], []
    for e, d in h.entities.items():
        if h.watched(e) >= 7 and e.split(".")[0] != "automation" and not d.get("service"):
            per.setdefault(h.who(e), []).append(e)
    for who, entities in per.items():
        alive = {e: h.alive(e) for e in entities}
        if max(alive.values()) < 0.02:
            if who in h.entities or {e.split(".")[0] for e in entities} <= {"media_player", "remote"}:
                notes.append(entities[0])
            else:
                never.append((max(entities, key=lambda e: e.split(".")[0] in COMMANDS), max(h.watched(e) for e in entities)))
        else:
            dead = [e for e in entities if alive[e] < 0.001 and h.entities[e].get("class") in MEASURES]
            if dead:  # who never had a value may not have a name either
                yield finding("note", dead, n=len(dead), days=h.days, which=", ".join(h.entities[e]["name"] if h.entities[e]["name"] != e else e.split(".")[1].replace("_", " ") for e in dead[:3]))
    if len(never) > 2:  # what was left behind over the years is one story
        yield finding("warning", [e for e, _ in never], kind="many", n=len(never), days=min(d for _, d in never))
    else:
        for e, days in never:
            yield finding("warning", [e], days=days, kind="device")
    if notes:
        yield finding("note", notes, kind="leftovers", n=len(notes), days=h.days)


COMMANDS = ("light", "switch", "cover", "climate", "fan", "lock", "valve")


@check("silent")
def silent(x):
    """Sensors of the air that keep quiet for much longer than they usually do, or that repeat the same value for days."""
    h, per = x.home, {}
    left = {h.who(e) for r in gone(x) for e in r["about"]}
    for e in h.find("sensor", AIR, test=lambda e: e["platform"] not in DERIVED and not e.get("service") and e.get("category") != "diagnostic"):
        if len(h.numbers(e)[0]) > 60 and h.watched(e) >= 5 and h.who(e) not in left:
            (quiet, since), t = h.silences(e), h.changes(e)
            if len(quiet) > 20 and len(t) > 20:
                per.setdefault(h.who(e), []).append(dict(e=e, longest=quiet.max(), when=since[int(np.argmax(quiet))], usual=np.percentile(quiet[:-1], 99), now=quiet[-1], limit=patience(quiet[:-1], 12 * HOUR, 3),
                                                         same=h.end - t[-1], bored=patience(np.diff(t), 48 * HOUR, 4)))
    for v in per.values():
        best, still, now = min(v, key=lambda q: q["longest"]), min(v, key=lambda q: q["same"]), min(q["now"] for q in v)  # one live measure is enough to call the sensor alive, and one that changes is enough to say that it is not stuck
        about, usual, limit = [q["e"] for q in v], best["usual"], best["limit"]
        if now > limit:
            yield finding("fault", about, kind="now", hours=now / HOUR, usual=usual / HOUR, limit=limit / HOUR)
        elif still["same"] > still["bored"]:
            yield finding("warning", about, kind="stuck", hours=still["same"] / HOUR, limit=limit / HOUR)
        else:
            yield finding("note" if best["longest"] > 2 * max(12 * HOUR, 3 * usual) else "ok", about, hours=best["longest"] / HOUR, usual=usual / HOUR, when=float(best["when"]), limit=limit / HOUR)


def patience(gaps, least, times):
    """How long a silence must last to be strange. Who was silent for as long at least twice before lives like that: an oven, a thermometer for the roast."""
    limit = max(least, times * float(np.percentile(gaps, 99)))
    return 3 * float(gaps.max()) if np.sum(gaps > limit) > 1 else limit


@check("neighbours")
def neighbours(x):
    """Two thermometers of the same air must agree. In the same room there may also be a fridge, a floor, an aquarium: those follow a way of their own, so only two
    that rise and fall together are compared. The one of a thermostat may sit on a radiator: it can only agree, it raises no alarm."""
    h, per, follow = x.home, {}, {frozenset((q["a"], q["b"])) for q in x.companions if q["r"] > 0}
    for e in h.find("sensor", "temperature", test=lambda e: e.get("area") and e.get("category") != "diagnostic" and e["platform"] not in DERIVED and not e.get("service")):
        if len(h.numbers(e)[0]) > 50 and sum(h.entities[f].get("class") == "temperature" and not h.entities[f].get("category") for f in h.siblings(e)) == 0:  # with two of them (water and air, or the dew point) nobody knows which is which
            per.setdefault((h.entities[e]["area"], h.entities[e]["unit"]), []).append(e)
    g = h.grid[::60]
    for (area, unit), v in per.items():
        stats = [e for e in h.find("climate", test=lambda e: e.get("area") == area and e["platform"] not in DERIVED) if len(h.numbers(e, 2)[0]) > 50]
        for i, a in enumerate(v):
            for b in v[i + 1:] + stats:
                k = 2 if b in stats else 0
                p, q = h.at(a, g), h.at(b, g, k)
                if h.who(a) != h.who(b) and np.isfinite(p - q).sum() > 500 and not copies(p, q):
                    gap, (zero, degree) = float(np.nanmedian(p - q)), (32, 1.8) if unit == "°F" else (0, 1)
                    far = abs(gap) > 3 * degree  # less than that is a window, or a wall in the sun
                    inside = all(10 < (np.nanmedian(w) - zero) / degree < 35 for w in (p, q))  # a fridge is not a room
                    if inside and not (far and (k or frozenset((a, b)) not in follow)):
                        yield finding("warning" if far else "ok", [a] if k else [a, b], [b] if k else [b, a], gap=abs(gap), unit=unit)


@check("battery")
def battery(x):
    h = x.home
    for e in h.find("sensor", "battery", "%", test=lambda e: e["platform"] not in DERIVED and e.get("device")):
        if e in str(h.energy) or any(h.entities[f].get("class") == "power" for f in h.siblings(e)):
            continue  # the battery of the solar system has its own check
        v = h.numbers(e)[1]
        if len(v) and not recharged(v):  # phones, robots and cars go up and down: somebody already looks after them
            yield finding("warning" if v[-1] <= 10 else "note" if v[-1] <= 20 else "ok", [e], level=float(v[-1]))


def recharged(v):
    """Did the level climb by 20 points at least twice, a new battery apart?"""
    low, times = v[0], 0
    for q in v:
        if q >= low + 20:
            low, times = q, times + 1
        low = min(low, q)
    return times >= 2


@check("drops")
def drops(x):
    """Connections that keep falling, and come back at once."""
    h = x.home
    for e in h.find("binary_sensor", "connectivity"):
        a, b, s = h.periods(e)
        down = s == "off"
        share = float((b - a)[down].sum() / (h.end - h.start))
        goes = any(f.startswith("device_tracker.") or h.entities[f]["platform"] == "mobile_app" for f in h.siblings(e))  # a phone sleeps, and leaves home
        if share < 0.3 and h.alive(e) > 0.5 and h.watched(e) > 3 and not goes:  # more than that is a device that people switch off
            often = down.sum() / h.watched(e) > 3 and share < 0.1 and np.median((b - a)[down]) < 900
            yield finding("warning" if often else "ok", [e], per_day=float(down.sum() / h.watched(e)), share=100 * share, n=int(down.sum()))


# --- things that move --------------------------------------------------------------------------------------------------------------
@check("cover_run")
def cover_run(x):
    """Does the full run always take the same time? A motor that gets tired, or a guide that scrapes, shows in the extra seconds."""
    h = x.home
    for e in h.find("cover", test=lambda e: not e.get("members") and e["platform"] not in DERIVED):
        a, b, s = h.periods(e)
        t, p = h.numbers(e, 1)
        if not len(t):
            continue

        def place(q):
            return p[max(0, np.searchsorted(t, q, side="right") - 1)]
        runs = {}
        for i in range(1, len(s) - 1):
            if s[i] in ("opening", "closing") and s[i + 1] in ("open", "closed") and abs(place(b[i] + 3) - place(a[i] - 0.5)) >= 98:
                runs.setdefault(s[i], []).append(b[i] - a[i])
        v = [q for q in runs.values() if len(q) >= 8]
        if v:
            drift = max(np.median(q[-4:]) / np.median(q[:-4]) - 1 for q in v)
            yield finding("warning" if drift > 0.2 else "ok", [e], n=sum(map(len, v)), seconds=float(np.median(np.concatenate(v))), drift=100 * float(drift))


@check("stuck_relay")
def stuck_relay(x):
    """A plug that used to cut the power, is off, and still gives it: its relay is welded. The switch of a machine (a boost, a mode) never cut anything, and is left alone."""
    h = x.home
    for e in h.find(("switch", "light"), test=lambda e: not e.get("category") and e["platform"] not in DERIVED):
        mine = [p for p in h.siblings(e) if p in x.real]
        if len(mine) != 1 or any(f.split(".")[0] in ("switch", "light") and not h.entities[f].get("category") for f in h.siblings(e)):
            continue
        a, b, s = h.periods(e)
        off = (s == "off") & (b - a > 300)
        if off.sum() >= 3:
            t = h.numbers(mine[0])[0]
            with np.errstate(all="ignore"):
                w = np.array([np.median(h.at(mine[0], np.linspace(q + 120, r - 5, 12))) for q, r in zip(a[off], b[off])])
            told = np.array([np.any((t > q + 30) & (t < r - 5)) for q, r in zip(a[off], b[off])])  # many plugs write nothing more once they are off, and the last number stays
            cut = w < 5
            since = len(cut) - 1 - int(np.argmax(cut[::-1])) if cut.any() else -1  # the last time that it cut the power
            if since >= 2 and np.mean(cut[: since + 1]) > 0.9:
                yield finding("fault" if len(cut) - since > 3 and told[since + 1:].all() else "ok", [e], mine, watts=float(np.nanmedian(w[-3:])), n=int(off.sum()))


@check("heating")
def heating(x):
    """When a thermostat calls, does the room really get warmer (or cooler)?"""
    h = x.home
    for e in h.find("climate"):
        a, b, s = h.periods(e, 1)
        r = []
        for way, name in ((1, "heating"), (-1, "cooling")):
            for i in np.where((s == name) & (b - a > 1.5 * HOUR))[0]:
                end = min(b[i], a[i] + 6 * HOUR)
                v = h.at(e, np.array([a[i], end]), 2)
                r.append(way * (v[1] - v[0]) / ((end - a[i]) / HOUR))
        r = np.array([q for q in r if np.isfinite(q)])
        moved = r[r != 0]  # a floor that only keeps the room warm moves nothing, and does its job
        if len(r) >= 5 and len(moved):
            right = 100 * float(np.mean(moved > 0))
            state = "ok" if right >= 75 and len(moved) >= 0.4 * len(r) else "warning" if right < 40 and len(moved) >= 5 else None
            if state:
                yield finding(state, [e], [e], n=len(moved), degrees=float(np.median(moved)), right=right)


# --- energy ------------------------------------------------------------------------------------------------------------------------
@check("storage")
def storage(x):
    """The true size of the battery: energy that went through, divided by the change of charge."""
    h = x.home
    for s in h.energy.get("energy_sources", []):
        soc, out, into = s.get("stat_soc"), s.get("stat_energy_from"), s.get("stat_energy_to")
        if s.get("type") != "battery" or not {soc, out, into} <= set(h.entities) or len(h.numbers(soc)[0]) < 50:
            continue
        t, v = h.numbers(soc)
        size = {}
        for way, counter in ((-1, out), (1, into)):
            i, energy, charge, n = 0, 0.0, 0.0, 0
            while i < len(v) - 1:
                j = i
                while j < len(v) - 1 and way * (v[j + 1] - v[j]) >= 0 and t[j + 1] - t[i] < 14 * HOUR:
                    j += 1
                if abs(v[j] - v[i]) >= 15:
                    q = h.at(counter, np.array([t[i], t[j]]))
                    if q[1] > q[0]:
                        energy, charge, n = energy + q[1] - q[0], charge + abs(v[j] - v[i]), n + 1
                i = max(j, i + 1)
            if n >= 3:
                size[way] = 100 * energy / charge
        if len(size) == 2:
            back = 100 * size[-1] / size[1]
            yield finding("warning" if back < 70 else "ok", [soc], [out, into], out=size[-1], into=size[1], back=back)


@check("counter_reset")
def counter_reset(x):
    """Energy counters that fall to zero and come back: the statistics count that energy twice."""
    h = x.home
    for e in h.find("sensor", "energy", test=lambda e: e.get("kind") == "total_increasing"):
        t, v = h.numbers(e)
        if len(v) > 20:
            holes = [i for i in np.where((v[1:] < 0.5 * v[:-1]) & (v[:-1] > 50))[0] if (v[i + 1:][t[i + 1:] < t[i] + 6 * HOUR] >= 0.98 * v[i]).any()]
            if holes:
                used = e in str(h.energy)
                yield finding("warning" if used else "note", [e], n=len(holes), kind="energy" if used else None)


# --- Home Assistant itself ---------------------------------------------------------------------------------------------------------
@check("automations_off")
def automations_off(x):
    """Automations that were off all the time: did somebody forget them?"""
    h = x.home
    off = [a for a in h.find("automation") if set(h.periods(a)[2]) - set(DEAD) == {"off"} and h.watched(a) >= 7]
    if off:
        yield finding("note", off, n=len(off), names=", ".join(h.entities[a]["name"] for a in off[:4]), days=h.days)


@check("backup")
def backup(x):
    h = x.home
    for e in h.find("sensor", "timestamp", test=lambda e: e["platform"] == "backup"):
        v = [q for q in h.periods(e)[2] if q not in DEAD]
        if "success" in e and v:
            made = np.unique([float(np.datetime64(q[:19]).astype("datetime64[s]").astype(float)) for q in v])
            usual = float(np.median(np.diff(made))) if len(made) > 2 else 7 * DAY  # some make one every night, some every week
            yield finding("warning" if h.end - made[-1] > max(3 * DAY, 2.5 * usual) else "ok", [e], hours=(h.end - made[-1]) / HOUR, n=len(made), usual=usual / HOUR)
