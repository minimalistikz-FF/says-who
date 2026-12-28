"""Says Who in real homes, night after night, as Home Assistant keeps them if nobody told it otherwise: ten days of history, and what was remembered of the nights before.

Two universities published what the sensors of real homes recorded. The data are theirs and are not in this repository: download them, and say where they are.

    REFIT   University of Strathclyde. 20 homes of the United Kingdom: the main meter and nine appliances, every 8 seconds, for almost two years.
            The files House_1.csv, House_2.csv... of https://doi.org/10.5281/zenodo.5063428
    CASAS   Washington State University. 81 homes: motion sensors, doors, light and temperature, from eleven days to four years.
            The files hh101.csv... of the labeled homes, https://doi.org/10.5281/zenodo.15708568

    python test/real_homes.py refit <folder>                        as they are
    python test/real_homes.py casas <folder> broken                 something breaks in secret, and is repaired two weeks later
    python test/real_homes.py casas <folder> twins                  who vouches for a sensor that lived in another month?
    python test/real_homes.py refit <folder> --from 120 --nights 40 --homes 1 2 5

Of REFIT the engine gets the main meter and, for each appliance, only when it was on, like a switch that does not measure. Beside each one there is a twin, that went on and off at the hours of the same
family four weeks away: nobody can have noticed it, and whoever vouches for it is wrong.

Nobody wrote down what broke in those homes. So every alarm is printed with what the raw data say, to be read one by one.
"""
import argparse
import calendar
import json
import os
import re
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from functools import partial
from pathlib import Path

for v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[v] = "1"  # one thread for each process, or they steal the processor from each other

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "custom_components/says_who")]
from engine import checks, diagnose, words  # noqa: E402
from engine.house import DAY, House  # noqa: E402

KEEPS = 10  # days of history
BREAKS, REPAIRED = 12, 26  # something is broken between these two nights
MONTH = 28 * DAY  # how far a twin lived: the same days of the week
ZONES = {"refit": "Europe/London", "casas": "America/Los_Angeles"}


# --- a home, as Home Assistant would have recorded it -------------------------------------------------------------------------------
def entity(eid, name, area, cls=None, unit=None, device=None):
    domain = eid.split(".")[0]
    return dict(id=eid, name=name, unit=unit, kind="measurement" if domain == "sensor" else None, platform="mqtt", category=None, device=device or eid, device_name=name, service=False, area=area, members=None, domains=[domain],
                parent=None, parent_name=None, via=None, **{"class": cls})


def with_holes(t, v, longest=120):
    """Only the changes are written. If the instrument was silent for more than `longest` seconds it was not there, and when it comes back it says its value again."""
    hole = np.flatnonzero(np.diff(t) > longest)
    keep = np.r_[True, v[1:] != v[:-1]]
    keep[hole + 1] = True
    when, what = np.r_[t[keep], t[hole] + 60], np.r_[v[keep].astype(str).astype(object), np.full(len(hole), "unavailable", object)]
    o = np.argsort(when, kind="stable")
    return when[o], what[o]


# --- REFIT -------------------------------------------------------------------------------------------------------------------------
# what is plugged in, from the read-me of the data. The engine does not get it: it is here to read the results, and to leave out what nobody switches on and off
PLUGGED = {
    1: "Fridge|Chest freezer|Upright freezer|Tumble dryer|Washing machine|Dishwasher|Computer|Television|Electric heater", 2: "Fridge-freezer|Washing machine|Dishwasher|Television|Microwave|Toaster|Hi-Fi|Kettle|Overhead fan",
    3: "Toaster|Fridge-freezer|Freezer|Tumble dryer|Dishwasher|Washing machine|Television|Microwave|Kettle", 4: "Fridge|Freezer|Fridge-freezer|Washing machine 1|Washing machine 2|Computer|Television|Microwave|Kettle",
    5: "Fridge-freezer|Tumble dryer|Washing machine|Dishwasher|Computer|Television|Microwave|Kettle|Toaster", 6: "Freezer|Washing machine|Dishwasher|Computer 1|TV and satellite|Microwave|Kettle|Toaster|Computer 2",
    7: "Fridge|Freezer 1|Freezer 2|Tumble dryer|Washing machine|Dishwasher|Television|Toaster|Kettle", 8: "Fridge|Freezer|Washer dryer|Washing machine|Toaster|Computer|Television|Microwave|Kettle",
    9: "Fridge-freezer|Washer dryer|Washing machine|Dishwasher|Television|Microwave|Kettle|Hi-Fi|Electric heater", 10: "Blender|Toaster|Chest freezer|Fridge-freezer|Washing machine|Dishwasher|Television|Microwave|Food mixer",
    11: "Fridge|Fridge-freezer|Washing machine|Dishwasher|Computer|Microwave|Kettle|Router|Hi-Fi", 12: "Fridge-freezer|?|?|Computer|Microwave|Kettle|Toaster|Television|?",
    13: "Television|Freezer|Washing machine|Dishwasher|?|Network|Microwave 1|Microwave 2|Kettle", 15: "Fridge-freezer|Tumble dryer|Washing machine|Dishwasher|Computer|Television|Microwave|Hi-Fi|Toaster",
    16: "Fridge-freezer 1|Fridge-freezer 2|Electric heater 1|Electric heater 2|Washing machine|Dishwasher|Computer|Television|Dehumidifier", 17: "Freezer|Fridge-freezer|Tumble dryer|Washing machine|Computer|Television|Microwave|Kettle|TV of the bedroom",
    18: "Fridge|Freezer|Fridge-freezer|Washer dryer|Washing machine|Dishwasher|Computer|Television|Microwave", 19: "Fridge-freezer|Washing machine|Television|Microwave|Kettle|Toaster|Bread maker|Lamp 80 W|Hi-Fi",
    20: "Fridge|Freezer|Tumble dryer|Washing machine|Dishwasher|Computer|Television|Microwave|Kettle", 21: "Fridge-freezer|Tumble dryer|Washing machine|Dishwasher|Food mixer|Television|Kettle and toaster|Vivarium|Pond pump"}
BY_HAND = re.compile("kettle|toaster|microwave|television|tv|computer|lamp|heater|hi-fi|dehumidifier|fan|blender|mixer|washing|washer|dishwasher|dryer", re.I)


class Refit:
    def __init__(self, folder, home):
        x = np.loadtxt(Path(folder) / ("House_%s.csv" % home), delimiter=",", skiprows=1, usecols=range(1, 12), dtype=np.int32)
        x = x[np.argsort(x[:, 0], kind="stable")]
        self.t, self.watts, self.names = x[:, 0].astype(float), x[:, 1:], PLUGGED[int(home)].split("|")
        self.first, self.last = self.t[0], self.t[-1]

    def starts(self, first, length):
        """Four parts of the life of the home, half a year one from the other."""
        return [a for a in self.first + DAY * (first + 180 * np.arange(4)) if a + length < self.last]

    def turns(self, a, b, k):
        """When an appliance went on and off, from the watts of its plug."""
        i, j = np.searchsorted(self.t, [a, b])
        t, x = self.t[i:j], self.watts[i:j, k].astype(float)
        if len(x) < 1000 or np.sum(x > 15) < 20:
            return None
        high, low = np.percentile(x[x > 15], 75), np.percentile(x, 5)
        low = low if low < 0.3 * high else 0.0  # what it takes while it waits
        sure = np.where(x > low + 0.5 * (high - low), 1, np.where(x < low + 0.2 * (high - low), 0, -1))  # in between it stays as it was
        on = sure[np.maximum.accumulate(np.where(sure >= 0, np.arange(len(x)), 0))] == 1
        edge = np.flatnonzero(np.diff(on.astype(int)))
        up, down = t[edge[~on[edge]] + 1], t[edge[on[edge]] + 1]
        down = down[down > up[0]] if len(up) else down
        n = min(len(up), len(down))
        if not n:
            return None
        up, down = up[:n], down[:n]
        apart = np.r_[True, up[1:] - down[:-1] > 60]  # an oven that breathes is one use
        up, down = up[apart], down[np.r_[apart[1:], True]]
        ok = down - up > 25
        return (up[ok], down[ok]) if ok.sum() >= 6 else None

    def home(self, a, days):
        """Main meter and switches of some days."""
        b = a + days * DAY
        i, j = np.searchsorted(self.t, [a, b])
        t, mains = self.t[i:j], self.watts[i:j, 0].astype(float)
        if len(t) < 1000 * days or np.sum(np.diff(mains) != 0) < 1500 * days:
            return None  # the main meter was not working
        entities, series = [entity("sensor.main", "Main meter", None, "power", "W")], {"sensor.main": with_holes(t, mains.round().astype(int))}
        for k, name in enumerate(self.names, 1):
            for twin in (False, True) if BY_HAND.search(name) else ():
                shift = 0 if not twin else MONTH if b + MONTH < self.last else -MONTH
                turns = self.turns(a + shift, b + shift, k)
                if turns:
                    eid = "switch.%s_%d" % ("twin" if twin else "own", k)
                    entities.append(entity(eid, ("Twin of " if twin else "") + name, "Room %d" % (k % 4)))
                    series[eid] = np.r_[a, np.stack(turns, 1).ravel() - shift], np.r_[["off"], np.tile(["on", "off"], len(turns[0]))].astype(object)
        return entities, series

    def candidates(self, links):
        """Who can be broken in secret: the appliances with a witness."""
        return sorted({fact for fact, witness, how, broken, *_ in links if fact.startswith("switch.own_") and how != "people" and not broken})

    def break_it(self, a, days, eid, p, q):
        """From p to q the switch says that it went on and off at the hours of four weeks away, so the main meter cannot have noticed it. The main meter is left as it was: to take the watts out
        of it leaves marks that no real home has, just before each use. Its twin lived in the same hours, and is not there."""
        entities, series = self.home(a, days)
        b, k = a + days * DAY, int(eid.rsplit("_", 1)[1])
        entities, _ = [e for e in entities if e["id"] != "switch.twin_%d" % k], series.pop("switch.twin_%d" % k, None)
        shift = MONTH if b + MONTH < self.last else -MONTH
        away = self.turns(a + shift, b + shift, k)
        if away is None:
            return None
        up, down = (x - shift for x in away)
        now = (up >= p) & (up < q)
        t = series[eid][0][1:].reshape(-1, 2)
        t = np.concatenate([t[(t[:, 0] < p) | (t[:, 0] >= q)], np.stack([up[now], down[now]], 1)])
        t = t[np.argsort(t[:, 0])]
        t[:-1, 1] = np.minimum(t[:-1, 1], t[1:, 0] - 1)
        series[eid] = np.r_[a, t.ravel()], np.r_[["off"], np.tile(["on", "off"], len(t))].astype(object)
        i, j = np.searchsorted(self.t, [t[:, 0] - 60, t[:, 0] + 60])
        return (entities, series), t[j - i >= 5, 0]  # only the uses that the main meter could hear: for weeks, in some homes, it wrote nothing

    def truth(self, alarm, night, end):
        """How many readings a day the main meter really gave, before the day of the alarm and after it."""
        since = alarm["when"] or night - KEEPS * DAY
        before, after = (self.t > since - 10 * DAY) & (self.t < since), (self.t > since + 60) & (self.t < end)
        return "" if alarm["about"] != ["sensor.main"] else "main meter: %.0f readings a day before, %.0f from then to the end" % (before.sum() / 10, after.sum() / max((end - since) / DAY, 0.1))


# --- CASAS -------------------------------------------------------------------------------------------------------------------------
ROOM = re.compile(r"^(Bedroom|Bathroom|Kitchen|Living[Rr]oom|Dining[Rr]oom|Office|Hallway|Entryway|LaundryRoom|SewingRoom|WorkArea|LoungeChair|Hall|Lounge|MainEntryway|MainDoor|OutsideDoor|Garage|Closet|Basement|Den|FamilyRoom"
                  r"|Sun[Rr]oom|Porch|Stairs|MusicRoom|GuestRoom|Patio|BackDoor|SideDoor)([A-Z](?=[A-Z]|$))?")
CLASSES = {"motion": ("binary_sensor", "motion", None), "door": ("binary_sensor", "door", None), "light": ("sensor", "illuminance", "lx"), "temperature": ("sensor", "temperature", "°C")}


class Casas:
    def __init__(self, folder, home):
        raw, days = {}, {}
        with open(Path(folder) / ("%s.csv" % home), encoding="utf-8", errors="replace") as f:
            for line in f:
                q = line.rstrip("\r\n").split(",")
                try:
                    day = days.get(q[0]) or days.setdefault(q[0], calendar.timegm(datetime.strptime(q[0], "%Y-%m-%d").timetuple()))
                    t, name, value = day + int(q[1][:2]) * 3600 + int(q[1][3:5]) * 60 + float(q[1][6:]), q[2], q[3].strip()
                except (ValueError, IndexError):
                    continue  # a line that was cut
                kind, state = self.what(value)
                if kind:
                    raw.setdefault((name, kind), ([], []))[0].append(t)
                    raw[name, kind][1].append(state)
        self.raw = {}
        for k, (t, s) in raw.items():
            o = np.argsort(t, kind="stable")
            self.raw[k] = np.array(t)[o], np.array(s, object)[o]
        self.first, self.last = min(t[0] for t, _ in self.raw.values()), max(t[-1] for t, _ in self.raw.values())

    @staticmethod
    def what(value):
        """The kind of a sensor, from what it says."""
        if value in ("ON", "OFF"):
            return "motion", value.lower()
        if value in ("OPEN", "CLOSE"):
            return "door", "on" if value == "OPEN" else "off"
        try:
            x = float(value)
        except ValueError:
            return None, None
        if "." in value:
            return ("temperature", value) if 5 < x < 45 else (None, None)
        return ("light", str(int(x))) if 0 <= x <= 100 else (None, None)

    @staticmethod
    def room(name):
        m = ROOM.match(name)
        return name if not m else "Entrance" if m[1] in ("MainEntryway", "MainDoor", "OutsideDoor") else m[1].lower() + (" " + m[2] if m[2] else "")

    def starts(self, first, length):
        a = self.first + first * DAY
        return [a] if self.last - a > (KEEPS + 1) * DAY else []

    def home(self, a, days, broken=None, twins=False):
        """All the sensors for some days. `broken`: a motion sensor, and from when to when it notices nobody. `twins`: beside each motion sensor, in the same room, one that lived the same hours in another month."""
        b, entities, series = a + days * DAY, [], {}

        def add(name, kind, t, s, twin=False):
            domain, cls, unit = CLASSES[kind]
            eid = "%s.%s%s_%s" % (domain, "twin_" if twin else "", name.lower(), kind)
            new = np.r_[True, s[1:] != s[:-1]]
            entities.append(entity(eid, "%s%s %s" % ("Twin of " if twin else "", name, kind), self.room(name), cls, unit))
            series[eid] = t[new], s[new]
        for (name, kind), (t, s) in sorted(self.raw.items()):
            i, j = np.searchsorted(t, [a, b])
            if j - i < 5:
                continue
            mine, said = t[i:j], s[i:j]
            if broken and (name, kind) == (broken[0], "motion"):
                out = (mine >= broken[1]) & (mine < broken[2])
                mine, said = np.r_[mine[~out], broken[1]], np.r_[said[~out], np.array(["off"], object)]
                o = np.argsort(mine, kind="stable")
                mine, said = mine[o], said[o]
            add(name, kind, mine, said)
            if twins and kind == "motion":
                shift = MONTH if b + MONTH <= t[-1] else -MONTH
                i, j = np.searchsorted(t, [a + shift, b + shift])
                if j - i > 20:
                    add(name, kind, t[i:j] - shift, s[i:j], True)
        return entities, series

    def candidates(self, links):
        return sorted({witness for _, witness, how, broken, *_ in links if how == "people" and not broken and witness.endswith("_motion")})

    def break_it(self, a, days, eid, p, q):
        name = next(n for n, k in self.raw if k == "motion" and "binary_sensor.%s_motion" % n.lower() == eid)
        t, s = self.raw[name, "motion"]
        return self.home(a, days, (name, p, q)), t[s == "on"]

    def truth(self, alarm, night, end):
        """How often the sensor really spoke, or saw somebody, before the day of the alarm and after it."""
        out, since = [], alarm["when"] or night - KEEPS * DAY
        for name, kind in self.raw:
            if any(e.endswith(".%s_%s" % (name.lower(), kind)) for e in alarm["about"]):
                t, s = self.raw[name, kind]
                t = t[s == "on"] if kind in ("motion", "door") else t
                before, after = (t > since - 10 * DAY) & (t < since), (t > since + 60) & (t < end)
                out.append("%s %s: %.1f times a day before, %.1f from then to the end" % (name, kind, before.sum() / 10, after.sum() / max((end - since) / DAY, 0.1)))
        return "; ".join(out)


# --- night after night -------------------------------------------------------------------------------------------------------------
def live(entities, series, start, nights, zone):
    """One diagnosis each night, with the one of the night before. Returns the alarms, each with its nights, and who was a witness of whom."""
    say, before, alarms, every = words.Speaker(zone), {}, {}, []
    for n in range(int(nights)):
        night, begin, cut = start + (KEEPS + n) * DAY, time.time(), {}
        for e, (t, s) in series.items():
            i, j = np.searchsorted(t, [night - KEEPS * DAY, night])
            if j:
                cut[e] = (t[i:j], s[i:j]) if j > i else (np.array([night - KEEPS * DAY]), s[i - 1: i])  # it has not changed since: this is how it is
        try:
            h = House([dict(e) for e in entities], cut, zone=zone)
        except ValueError:
            continue  # nothing was recorded in these ten days
        h.registry = {e["id"] for e in entities}
        x = checks.Case(h, before.get("memory"))
        before = diagnose.diagnose(h, case=x, before=before)
        for f in before["findings"]:
            if f["state"] in ("fault", "warning", "error"):
                said = say.finding(f) if f["state"] != "error" else dict(title="A check crashed", text=f["values"]["error"])
                alarms.setdefault(f.get("key") or f["code"], dict(state=f["state"], code=f["code"], kind=f["kind"], about=f["about"], title=said["title"], text=said["text"], when=f["values"].get("when"), nights=[]))["nights"].append(n)
        every.append(dict(night=night, seconds=time.time() - begin, size=len(json.dumps(before["memory"], separators=(",", ":"))) / 1000,
                          links=[(q["fact"]["entity"], q["witness"], q["how"], bool(q["broken"])) for q in x.links if len(q["fact"]["members"]) == 1]))
    return dict(start=float(start), nights=len(every), alarms=list(alarms.values()), every=every)


def visit(job, what, folder, mode, first, nights):
    """Everything about one home."""
    source, zone, out = {"refit": Refit, "casas": Casas}[what](folder, job), ZONES[what], []
    length = KEEPS + (nights if mode != "broken" else REPAIRED + 10)
    for a in source.starts(first, length * DAY):
        days = min(length, (source.last - a) / DAY + 1)
        if mode == "twins" and not (a + days * DAY + MONTH <= source.last or a - MONTH >= source.first):
            continue
        home = source.home(a, days) if mode != "twins" else source.home(a, days, twins=True)
        if home is None or mode == "broken" and days < length:
            continue
        if mode != "broken":
            r = live(*home, a, int(days - KEEPS), zone)
            r["truth"] = [source.truth(q, a + (KEEPS + q["nights"][0]) * DAY, a + days * DAY) for q in r["alarms"]]
            r["offered"] = sum("twin_" in e["id"] for e in home[0])
            out.append(dict(r, home=job))
            continue
        healthy = live(*home, a, BREAKS, zone)
        able = source.candidates(healthy["every"][-1]["links"]) if healthy["every"] else []
        p, q = a + (KEEPS + BREAKS - 1) * DAY + 3 * 3600, a + (KEEPS + REPAIRED - 1) * DAY + 3 * 3600
        for eid in able if what == "refit" else [able[i] for i in sorted(np.random.default_rng([7, sum(map(ord, job))]).permutation(len(able))[:3])]:
            broke = source.break_it(a, days, eid, p, q)
            if broke is None:
                continue  # it was not used in the other month
            home, used = broke
            r = live(*home, a, int(days - KEEPS), zone)
            out.append(dict(r, home=job, broken=eid, name=next(e["name"] for e in home[0] if e["id"] == eid), when=p, until=q, lost=int(np.sum((used >= p) & (used < q)))))
    print("  home %s: %d" % (job, len(out)), file=sys.stderr, flush=True)
    return out


def tell(what, mode, runs):
    nights, date = sum(r["nights"] for r in runs), lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%d %b %Y")
    each = [n for r in runs for n in r["every"]]
    print("%s, %s: %d homes, %d nights, %.1f years in all; %.1f s for a night (median), memory %.0f kB (median), %.0f at most" % (
        what.upper(), mode, len({r["home"] for r in runs}), nights, nights / 365, np.median([n["seconds"] for n in each]), np.median([r["every"][-1]["size"] for r in runs if r["every"]]), max(n["size"] for n in each)))
    if mode != "broken":
        with_one = sum(len({n for q in r["alarms"] for n in q["nights"]}) for r in runs)
        print("alarms: %d, and one on the page in %.1f%% of the nights" % (sum(len(r["alarms"]) for r in runs), 100 * with_one / nights), Counter((q["state"], q["code"], q["kind"]) for r in runs for q in r["alarms"]).most_common())
        for r in runs:
            for q, truth in zip(r["alarms"], r["truth"]):
                print("  home %s, %s, %s, nights %d to %d (%d). %s. %s%s" % (r["home"], date(r["start"] + (KEEPS + q["nights"][0]) * DAY), q["state"], q["nights"][0], q["nights"][-1], len(q["nights"]), q["title"], q["text"], " | RAW DATA " + truth if truth else ""))
        ever = [{(f, w, how) for n in r["every"] for f, w, how, _ in n["links"]} for r in runs]
        print("pairs that were ever linked: %d; with a twin: %d, and %d twins were there" % (sum(map(len, ever)), sum("twin_" in f or "twin_" in w for v in ever for f, w, _ in v), sum(r["offered"] for r in runs)))
        for n in (0, 5, 10, 20, 30):
            known = [{f if what == "refit" else w for f, w, how, _ in r["every"][n]["links"] if (how != "people") == (what == "refit") and "twin_" not in f + w} for r in runs if len(r["every"]) > n]
            print("  with a witness on night %d: %d, in %d homes" % (n, sum(map(len, known)), len(known)))
        return
    never = [r for r in runs if not r["lost"]]  # not used while it was broken, or never with a witness that was recording: nobody could know
    runs = [r for r in runs if r["lost"]]
    came, stayed, went, off, others, missed, red = [], [], [], [], [], [], 0
    for r in runs:
        t = np.array([n["night"] for n in r["every"]])
        mine = [q for q in r["alarms"] if r["broken"] in q["about"] and q["code"] in ("broken_link", "blind")]
        others += [(r["home"], q["title"]) for q in r["alarms"] if r["broken"] not in q["about"]]
        on = np.isin(np.arange(len(t)), [n for q in mine for n in q["nights"]])
        sick = (t > r["when"]) & (t < r["until"])
        if not (on & sick).any():
            missed.append("home %s, %s: %s, used %d times while it was broken" % (r["home"], date(r["when"]), r["name"], r["lost"]))
            continue
        begin, over = t[on & sick][0], t[(t > r["until"]) & ~on]
        came.append((begin - r["when"]) / DAY)
        stayed.append(np.mean(on[(t >= begin) & (t < r["until"])]))
        went.append((over[0] - r["until"]) / DAY if len(over) else np.inf)
        off += [abs(q["when"] - r["when"]) / DAY for q in mine if q["when"]][:1]
        red += any(q["state"] == "fault" for q in mine)
    print("broken in secret, used and with a witness that was recording: %d; found: %d, %d of them called not working; left out, because nobody could know: %d" % (len(runs), len(came), red, len(never)))
    often = [r for r in runs if r["lost"] >= 10]
    print("  used ten times or more in the two weeks: %d, found %d" % (len(often), sum(not any(q.startswith("home %s, %s: %s," % (r["home"], date(r["when"]), r["name"])) for q in missed) for r in often)))
    print("  found after %.1f days (median), 9 out of 10 within %.1f; the day was wrong by %.2f days (median), 9 out of 10 by less than %.2f" % (*np.percentile(came, [50, 90]), *np.percentile(off, [50, 90])))
    print("  on the page in %.0f%% of the nights until it was repaired; gone %.1f days after that (median); after ten days still there: %d" % (100 * np.mean(stayed), np.median(went), np.sum(~np.isfinite(went))))
    print("  alarms about the others: %d" % len(others), Counter(q for _, q in others).most_common(8))
    for q in missed:
        print("  missed:", q)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=("refit", "casas"))
    p.add_argument("folder")
    p.add_argument("mode", nargs="?", choices=("healthy", "broken", "twins"), default="healthy")
    p.add_argument("--from", type=float, default=0, dest="first", metavar="DAYS", help="how many days after the first record to begin")
    p.add_argument("--nights", type=int, default=40)
    p.add_argument("--homes", nargs="*", help="only these ones")
    p.add_argument("--json", help="also write everything here")
    a = p.parse_args()
    here = [q.stem.replace("House_", "") for q in sorted(Path(a.folder).glob("House_*.csv" if a.what == "refit" else "*.csv"), key=lambda q: -q.stat().st_size)]  # the longest first
    with ProcessPoolExecutor(min(6, os.cpu_count() or 1)) as pool:
        runs = [r for v in pool.map(partial(visit, what=a.what, folder=a.folder, mode=a.mode, first=a.first, nights=a.nights), a.homes or here) for r in v]
    if a.json:
        Path(a.json).write_text(json.dumps(runs), encoding="utf-8")
    tell(a.what, a.mode, runs)


if __name__ == "__main__":
    main()
