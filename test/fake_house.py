"""Invented homes to put Says Who on trial: people who move around, lamps, motors, plugs, thermostats, sensors with names in four languages.

Each home is born from a number (the seed) and can hide faults of which we know device, moment and cause. The physics is simple, the dirt in
the data is the real one: only changes are written, meters are read every 5 to 60 seconds, devices stop answering for a while, Home Assistant
restarts and writes everything again, and half of the loads are things Home Assistant knows nothing about.

And nobody lives at random. People cross the hallway to reach the bedroom, switch on the light and the computer together, and have lamps that follow
the television by themselves. All this looks like a proof, and proves nothing: who believes it is found out (see truth_of_links in trial.py).

And life changes. People leave for a week while a timer goes on lighting a lamp every evening, guests go home and nobody enters their room any more. Whoever
calls that a broken motion sensor is found out too.
"""
import json
import os
import sqlite3
import time
from datetime import datetime, timezone

import numpy as np

DAY = 86400
ROOMS = {
    "en": ["Living room", "Kitchen", "Bedroom", "Guest room", "Study", "Bathroom", "Hallway", "Attic", "Workshop"],
    "de": ["Wohnzimmer", "Küche", "Schlafzimmer", "Kinderzimmer", "Büro", "Bad", "Flur", "Garage", "Waschküche"],
    "nl": ["Woonkamer", "Keuken", "Slaapkamer", "Kinderkamer", "Kantoor", "Badkamer", "Gang", "Schuur", "Bijkeuken"],
    "fr": ["Salon", "Cuisine", "Chambre", "Chambre enfants", "Bureau", "Salle de bain", "Couloir", "Garage", "Buanderie"]}
WEIGHT = np.array([5, 4, 2, 2, 2, 2, 3, 0.5, 0.7])
WORDS = {"en": ("light", "motion", "blind", "plug", "climate", "thermostat", "brightness", "door", "mains"), "de": ("Licht", "Bewegung", "Rollladen", "Steckdose", "Klima", "Thermostat", "Helligkeit", "Tür", "Zähler"),
         "nl": ("lamp", "beweging", "rolluik", "stekker", "klimaat", "thermostaat", "helderheid", "deur", "meter"), "fr": ("lampe", "mouvement", "volet", "prise", "climat", "thermostat", "luminosité", "porte", "compteur")}
PLUGS = ("Kettle", "Dehumidifier", "Fan heater", "Toaster", "Aquarium", "Record player")
FAULTS = ("light_dies", "light_dead", "light_sometimes", "cover_dies", "cover_dead", "pump_dies", "eye_dies", "eye_dead", "air_stops", "relay_welds", "plug_lies", "line_weak", "machine_trips", "wrong_room", "estimate_lies",
          "fridge_stops", "fridge_runs", "water_leaks", "goes_away")

SPARED = {"light_dies": 5, "light_dead": 5, "light_sometimes": 5, "cover_dies": 3, "cover_dead": 3, "eye_dies": 3, "eye_dead": 3, "air_stops": 3, "relay_welds": 2, "plug_lies": 2, "wrong_room": 2, "pump_dies": 2, "estimate_lies": 2}


class FakeHouse:
    def __init__(self, seed, faults=(), days=None, meter=None, now=None, language=None, rich=False, news=(), phases=None, repaired=np.inf):
        """`news`: things that happen in a home without being faults, and must not raise an alarm: "new_load", "smaller_bulb", "dimmed", "one_boiler". `repaired`: how many days after it broke."""
        self.repaired = repaired
        self.seed, self.r, self.lines = seed, np.random.default_rng(seed), np.random.default_rng([seed, 9])
        r = self.r
        three = self.lines.random() < 0.2 and not rich and not set(faults) & {"line_weak", "machine_trips"}
        self.phases = phases or (3 if three else 1)  # three phases without a total: each device hangs from one of them, and each one has its own meter
        self.news, self.smaller = set(news), None
        self.spared = {} if rich else {code: int(r.integers(0, n)) for code, n in SPARED.items()}  # the fault does not always fall on the first device
        self.days = days or int(r.integers(14, 29))
        self.t1 = float(now or 1.77e9 + DAY * int(r.integers(0, 300)))
        self.t0 = self.t1 - DAY * self.days
        self.midnight = self.t0 - self.t0 % DAY
        self.language = language or str(r.choice(list(ROOMS)))
        self.words = WORDS[self.language]
        self.entities, self.series, self.truth, self.energy, self.starts = [], {}, [], {"energy_sources": [], "device_consumption": []}, []
        self.jumps = [(self.t0 - 1, 0.0, p) for p in range(self.phases)]  # the true steps of power of the home, and their phase
        self.effect = {}  # entity → its true effect: watts, room, phases
        self.faults, self.wanted, self.rich = set(faults), set(faults), rich
        n = 9 if rich else int(r.integers(4, 10))
        self.rooms = ROOMS[self.language][:n]
        self.weight = WEIGHT[:n] / WEIGHT[:n].sum()
        self.with_meter = bool(r.random() < 0.8) if meter is None else meter
        for part in (self._people, self._unknown_loads, self._lamps, self._covers, self._plugs, self._machines, self._heating, self._air, self._habits, self._eyes, self._alone):
            part()
        if self.with_meter:
            self._main_meter()
        self._dirt()

    # --- tools ---
    def some_time(self):
        """When a fault begins, in the middle of the history."""
        return self.t0 + DAY * self.r.uniform(0.45, 0.62) * self.days

    def new(self, domain, room, what, t, s, cls=None, unit=None, kind=None, device=None, category=None, platform="mqtt", name=None):
        i = len(self.entities)
        title = name or ("%s %s" % (room, what) if room else what)
        slug = "".join(q if q.isascii() and q.isalnum() else "_" for q in title.lower())
        eid = "%s.%s" % (domain, "0x%012x" % int(self.r.integers(2**47)) if self.r.random() < 0.25 and not self.rich else "%s_%d" % (slug, i))
        self.entities.append(dict(id=eid, name="%s %s" % (title, cls) if cls else title, unit=unit, kind=kind, platform=platform, category=category, device=device or "d%03d" % i, device_name=title, service=False, area=room,
                                  members=None, domains=[domain], parent=None, parent_name=None, via=None, **{"class": cls}))
        self.series[eid] = np.asarray(t, float), np.asarray(s, object)
        return eid, device or "d%03d" % i

    def on_off(self, a, b, on="on", off="off"):
        """From starts and ends, even overlapping, to a history of on and off."""
        out = []
        for i in np.argsort(a):
            if out and a[i] <= out[-1][1] + 1:
                out[-1][1] = max(out[-1][1], b[i])
            else:
                out.append([a[i], b[i]])
        out = np.array(out).reshape(-1, 2)
        return np.r_[self.t0, out.ravel()], np.array([off] + [on, off] * len(out), object), out

    def works(self, t, until):
        """Before it breaks, and after somebody repaired it."""
        return (t < until) | (t > until + self.repaired * DAY)

    def load(self, a, b, watts, until=None, line=None):
        """A device takes some watts from a to b; if it breaks, only until then. Returns the phase it hangs from."""
        a, b, line = np.atleast_1d(a), np.atleast_1d(b), int(self.lines.integers(self.phases)) if line is None else line
        watts, ok = np.broadcast_to(watts, a.shape), np.ones(len(a), bool) if until is None else self.works(a, until)
        self.jumps += [(t, w, line) for t, w in zip(np.r_[a[ok], b[ok]], np.r_[watts[ok], -watts[ok]])]
        return line

    def fault(self, code, **facts):
        """Hides this fault here, if it is wanted and still free."""
        if code in self.faults and self.spared.get(code):
            self.spared[code] -= 1
        elif code in self.faults:
            self.faults.discard(code)
            self.truth.append(dict(dict(code=code, entity=None), **facts))
            return True
        return False

    def dies(self, late, early, entity, **facts):
        """When a device stops working: in the middle of the history, before it began, or never (None)."""
        if self.fault(late, entity=entity, when=(q := self.some_time()), **facts):
            return q
        return self.t0 if self.fault(early, entity=entity, when=self.t0, **facts) else None

    @staticmethod
    def changes(t, v, digits="%g"):
        """Home Assistant writes only when the value changes."""
        k = np.r_[True, v[1:] != v[:-1]] if len(v) else np.zeros(0, bool)
        return t[k], np.array([digits % x for x in v[k]], object)

    def lazy(self, t, v, least):
        """An instrument that speaks only when the value has changed by at least so much."""
        k, last = [], np.inf
        for i, x in enumerate(v):
            if abs(x - last) >= max(least, 1e-9):
                k.append(i)
                last = x
        return t[k], np.array(["%g" % x for x in v[k]], object)

    def regular(self, every, jitter=0.1):
        n = int(np.ceil((self.t1 - self.t0) / every))
        return np.sort(self.t0 + every * np.arange(n) + self.r.uniform(0, jitter * every, n))

    # --- life ---
    def _people(self):
        r, acts, away = self.r, [], set(self.r.choice(self.days, int(self.r.integers(0, 3)), replace=False).tolist())
        for g in range(self.days + 1):
            if g in away:
                continue
            m = self.midnight + DAY * g
            up, night = m + 3600 * r.normal(7, 0.4), m + 3600 * r.normal(23, 0.5)
            blocks = [(up, m + 3600 * r.normal(8.5, 0.3)), (m + 3600 * r.normal(17.5, 0.8), night)] if g % 7 < 5 and r.random() < 0.8 else [(up, night)]
            for a, b in blocks:
                if b > a + 600:
                    acts += list(np.sort(r.uniform(a, b, r.poisson((b - a) / 3600 * 9))))
        self.acts = np.array([a for a in acts if self.t0 + 600 < a < self.t1 - 600])
        self.where = r.choice(len(self.rooms), len(self.acts), p=self.weight)
        self.stay = r.gamma(2, 150, len(self.acts))
        dice = np.random.default_rng([self.seed, 12])  # of their own, so that the rest of the home stays the same
        keep, self.holiday, self.guest = np.ones(len(self.acts), bool), None, None
        if not self.rich and dice.random() < 0.3:  # everybody leaves for some days
            a = self.t0 + DAY * dice.uniform(0.4, 1.0) * self.days
            self.holiday = a, a + DAY * dice.uniform(5, 12)
            keep &= (self.acts < self.holiday[0]) | (self.acts > self.holiday[1])
        if not self.rich and dice.random() < 0.3 and len(self.rooms) > 3:  # a guest goes home, and nobody enters that room any more
            self.guest = 3, self.t0 + DAY * dice.uniform(0.3, 0.7) * self.days
            keep &= (self.where != 3) | (self.acts < self.guest[1])
        self.acts, self.where, self.stay = self.acts[keep], self.where[keep], self.stay[keep]
        h = (self.acts - self.midnight) % DAY / 3600
        self.dark = (h < 7.8) | (h > 17.2)

    def _unknown_loads(self):
        """What Home Assistant does not know: the fridge, the kettle, the oven, the television."""
        r = self.r
        t = self.regular(3600.0 if self.rich else float(self.lines.uniform(3000, 4200)), 0.2)
        self.load(t, t + r.uniform(900, 1500, len(t)), r.uniform(60, 120))
        for w, d, often in ((2000, 180, 0.02), (1200, 120, 0.02), (90, 5400, 0.02), (300, 600, 0.03), (2200, 1800, 0.008)):
            t = self.acts[r.random(len(self.acts)) < often]
            self.load(t, t + d * r.uniform(0.5, 1.6, len(t)), w * r.uniform(0.8, 1.2, len(t)))
        if "new_load" in self.news:  # a heat pump that changes its mind every minute, from the middle of the history on
            t, on = self.some_time(), 0.0
            while t < self.t1:
                n = int(r.integers(40, 120))
                a = t + np.cumsum(r.uniform(20, 60, n))
                w = np.clip(500 + np.cumsum(r.normal(0, 60, n)), 200, 1200)
                self.jumps += [(q, x, 0) for q, x in zip(a, np.diff(np.r_[0, w]))] + [(a[-1] + 30, -w[-1], 0)]
                t = a[-1] + r.uniform(1200, 5400)

    def _lamps(self):
        r, self.lamps, self.used = self.r, [], []
        self.lit = [i for i in range(len(self.rooms)) if r.random() < (0.6 if self.rich else 0.4)]
        self.automatic = [i for i in range(1, len(self.rooms)) if r.random() < 0.15]  # rooms where the motion sensor switches the light on
        for i, room in enumerate(self.rooms):
            for k in range(int(r.integers(1, 3))):
                w = float(r.choice([5, 8, 12, 25, 40, 60, 120]) * r.uniform(0.8, 1.2))
                mine = (self.where == i) & self.dark & (r.random(len(self.acts)) < (0.7 if k == 0 else 0.3))
                a = self.acts[mine] + (r.uniform(5.2, 6.0, mine.sum()) if i in self.automatic else r.uniform(0, 8, mine.sum()))
                t, v, p = self.on_off(a, a + self.stay[mine] + (r.uniform(600, 7200, mine.sum()) if i == 0 else 0))
                if len(p) < 3:
                    continue
                shown = room
                if len(self.lit) > 1 and i in self.lit and self.fault("wrong_room", when=self.t0, real=room):
                    shown = self.rooms[next(j for j in self.lit if j != i)]
                e, _ = self.new("light", shown, self.words[0] + (" %d" % (k + 1) if k or shown != room else ""), t, v, platform=str(r.choice(["mqtt", "hue", "zha", "shelly"])))
                if shown != room:
                    self.truth[-1]["entity"] = e
                until = self.dies("light_dies", "light_dead", e, watts=w, lit=i in self.lit)
                size = np.ones(len(p))
                if self.fault("light_sometimes", entity=e, when=(q := self.t0 + DAY * self.lines.uniform(0.45, 0.62) * self.days), watts=w, lit=i in self.lit):
                    size[(p[:, 0] > q) & (self.lines.random(len(p)) < 0.5)] = 0  # from then on every other time it stays dark
                if "smaller_bulb" in self.news and len(p) > 20:
                    self.news.discard("smaller_bulb")
                    size[p[:, 0] > self.some_time()] = 0.3
                    self.smaller = e
                if "dimmed" in self.news and len(p) > 20:  # from now on they like it at 5%, and Home Assistant knows
                    self.news.discard("dimmed")
                    late = p[:, 0] > self.some_time()
                    size[late] = 0.05
                    self.series[e][1][1::2] = np.where(late, "on~13", "on~255")
                line = self.load(p[:, 0] + 0.5, p[:, 1] + 0.5, w * size, until)
                self.effect[e] = dict(watts=0.0 if until == self.t0 else w * float(np.median(size[size > 0])), room=i, kind="light", lines=[line])
                self.lamps.append((i, p, w * r.uniform(4, 12) * size, until))
                self.used.append((i, p))
                if w > 20 and until is None and size.all() and (r.random() < 0.15 or "estimate_lies" in self.faults):  # the watts that somebody wrote in the settings of a lamp
                    lies = self.fault("estimate_lies", when=self.t0)
                    m, _ = self.new("sensor", shown, "", p.ravel(), np.array([str(round(w * (float(r.uniform(3, 6)) if lies else 1.0), 1)), "0"] * len(p), object), cls="power", unit="W", kind="measurement", platform="powercalc",
                                    name=self.entities[-1]["name"] + " estimate")
                    if lies:
                        self.truth[-1]["entity"] = m
        for i in self.lit:
            t = np.sort(np.concatenate([self.regular(300.0, 0.2)] + [np.r_[p[:, 0], p[:, 1]] + r.uniform(1, 20, 2 * len(p)) for j, p, *_ in self.lamps if j == i]))
            h = (t - self.midnight) % DAY / 3600
            clouds = np.interp(t, np.arange(self.t0, self.t1 + 1800, 1800), r.uniform(0.2, 1, len(np.arange(self.t0, self.t1 + 1800, 1800))))
            v = np.maximum(0, np.sin((h - 7) / 11 * np.pi)) * (h > 7) * (h < 18) * 300 * clouds
            for j, p, lux, until in self.lamps:
                if j == i:
                    k = np.maximum(np.searchsorted(p[:, 0], t, side="right") - 1, 0)
                    on = (t >= p[k, 0]) & (t < p[k, 1])
                    v = v + (on if until is None else on & self.works(p[k, 0], until)) * lux[k]
            self.new("sensor", self.rooms[i], self.words[6], *self.changes(t, np.round(v * r.normal(1, 0.02, len(v)))), cls="illuminance", unit="lx", kind="measurement")

    def _covers(self):
        r = self.r
        days = self.midnight + DAY * np.arange(1, self.days)
        up, down = [days + 3600 * h + r.normal(0, 900, len(days)) for h in (7.6, 18.5)]
        many = self.rich or "cover_dead" in self.wanted  # one that never moved can only be told from the others
        for i in r.choice(len(self.rooms), min(int(r.integers(3, 6)) if many else int(r.integers(0, 6)), len(self.rooms)), replace=False):
            w, d, scene = r.uniform(110, 230), r.uniform(18, 32), r.random() < 0.4
            a, b = [x + (r.uniform(0, 3, len(x)) if scene else r.normal(0, 1500, len(x))) for x in (up, down)]
            t, v = [self.t0], ["closed~0"]
            for x, y in zip(a, b):
                t += [x, x + d, y, y + d]
                v += ["opening~0", "open~100", "closing~100", "closed~0"]
            e, _ = self.new("cover", self.rooms[i], self.words[2], t, v, platform="shelly")
            until = self.dies("cover_dies", "cover_dead", e, watts=w, scene=scene)
            x = np.sort(np.r_[a, b])
            line = self.load(x + 0.7, x + d, w, until)
            self.effect[e] = dict(watts=0.0 if until == self.t0 else w, room=int(i), kind="cover", lines=[line])

    def _plugs(self):
        r = self.r
        for i in r.choice(len(self.rooms), 3 if self.rich else int(r.integers(0, 5)), replace=True):
            w, a = float(r.choice([60, 150, 900, 1400, 2000])), self.acts[r.random(len(self.acts)) < 0.05]
            if len(a) < 8:
                continue
            t, v, p = self.on_off(a, a + r.gamma(2, 400, len(a)))
            name = "%s %s %d" % (self.rooms[i], self.words[3], len(self.entities)) if self.language != "en" else "%s %s" % (self.rooms[i], PLUGS[len(self.entities) % len(PLUGS)].lower())
            e, device = self.new("switch", self.rooms[i], "", t, v, platform="tplink", name=name)
            if self.fault("relay_welds", entity=e, when=(q := self.some_time())):  # from then on the current does not stop
                p = np.r_[p[p[:, 0] < q], [[max(q, p[p[:, 0] < q][-1, 1]), self.t1 + 10]]]
            line = self.load(p[:, 0] + 0.3, p[:, 1] + 0.3, w)
            tt = self.regular(float(r.choice([5, 10, 30])))
            k = np.maximum(np.searchsorted(p[:, 0], tt, side="right") - 1, 0)
            scale = float(r.choice([0.55, 1.6])) if (lies := self.fault("plug_lies", when=self.t0)) else 1.0
            x = np.where((tt >= p[k, 0]) & (tt < p[k, 1]), w * scale * r.normal(1, 0.01, len(tt)), 0.0)
            m, _ = self.new("sensor", self.rooms[i], "", *self.changes(tt, np.round(x, 1)), cls="power", unit="W", kind="measurement", device=device, platform="tplink", name=name)
            if lies:
                self.truth[-1]["entity"] = m
            self.effect[e] = self.effect[m] = dict(watts=w, room=int(i), kind="plug", lines=[line])

    def _machines(self):
        """A dishwasher that says what it is doing, a television, a front door with its lock."""
        r = self.r
        if self.rich or r.random() < 0.4:
            a = self.acts[r.random(len(self.acts)) < 0.8 * self.days / max(len(self.acts), 1)]
            a = a[np.r_[True, np.diff(a) > 14400]] if len(a) else a
            t, v, line = [self.t0], ["ready"], int(self.lines.integers(self.phases))
            for x in a:
                t += [x, x + 5400, x + 9000]
                v += ["running", "finished", "ready"]
                self.load([x + 240, x + 3600], [x + 1100, x + 4300], 1900, line=line)
                self.load(x + 20, x + 5400, 70, line=line)
            e, d = self.new("sensor", self.rooms[1], "", t, v, cls="enum", platform="home_connect", name="Dishwasher")
            self.new("select", self.rooms[1], "", [self.t0], ["eco"], device=d, platform="home_connect", name="Dishwasher")
            self.effect[e] = dict(watts=70, room=1, kind="machine", lines=[line])
        if self.rich or r.random() < 0.5:
            a = self.acts[(self.where == 0) & self.dark & (r.random(len(self.acts)) < 0.12)]
            t, v, p = self.on_off(a, a + r.uniform(1800, 9000, len(a)), "playing")
            if len(p) > 4:
                e, _ = self.new("media_player", self.rooms[0], "", t, v, platform="cast", name="Television")
                w = r.uniform(60, 140)
                self.effect[e] = dict(watts=w, room=0, kind="screen", lines=[self.load(p[:, 0] + 1, p[:, 1] + 1, w)])
        if self.rich or r.random() < 0.3:
            hall = self.acts[(self.where == min(6, len(self.rooms) - 1)) & (r.random(len(self.acts)) < 0.25)]
            t, v, _ = self.on_off(hall, hall + r.uniform(20, 60, len(hall)), "unlocked", "locked")
            self.new("lock", self.rooms[min(6, len(self.rooms) - 1)], "", t, v, platform="matter", name="Front door lock")
            t, v, _ = self.on_off(hall + 4, hall + 4 + r.uniform(5, 14, len(hall)))
            self.new("binary_sensor", self.rooms[min(6, len(self.rooms) - 1)], "", t, v, cls="door", platform="zha", name="Front door")

    def _heating(self):
        """Thermostats: a small circulation pump, sometimes a heat pump, and a room that gets warmer."""
        r, self.warm, one, shared = self.r, {}, "one_boiler" in self.news, []  # four thermostats and one boiler: who calls while it is on leaves no trace
        for i in range(min(2 if self.rich else 4 if one else int(r.integers(0, 3)), len(self.rooms))):
            calls, t = [], self.t0 + r.uniform(600, 20000)
            while t < self.t1 - 9000:
                d = r.uniform(2400, 9000)
                calls.append((t, t + d))
                t += d + r.uniform(5400, 20000)
            calls, w = np.array(calls), r.uniform(25, 60)
            until = q if (dead := self.fault("pump_dies", when=(q := self.some_time()), watts=w)) else None
            tt = self.regular(900.0)
            temperature = self._room(tt, calls if until is None else calls[self.works(calls[:, 0], until)], 0.35)
            self.warm[i] = tt, temperature
            edges = np.r_[self.t0, calls.ravel()]
            when = np.r_[edges, tt]
            state = np.maximum(np.searchsorted(edges, when, side="right") - 1, 0) % 2
            o = np.argsort(when, kind="stable")
            s = ["heat~%s~%.1f" % ("heating" if on else "idle", x) for on, x in zip(state[o], np.interp(when[o], tt, temperature))]
            e, _ = self.new("climate", self.rooms[i], "", when[o], s, platform="homekit_controller", name="%s %s" % (self.rooms[i], self.words[5]))
            if dead:
                self.truth[-1]["entity"] = e
            if one:
                shared.append(calls)
                self.effect[e] = dict(watts=80, room=i, kind="climate", lines=[0])
                continue
            lines = [self.load(calls[:, 0] + 1, calls[:, 1] + 1, w, until)]
            if r.random() < 0.5:
                lines.append(self.load(calls[:, 0] + 240, calls[:, 1], r.uniform(500, 1500), until))
            self.effect[e] = dict(watts=w, room=i, kind="climate", lines=lines)

        if shared:
            p = self.on_off(*np.concatenate(shared).T)[2]
            self.load(p[:, 0] + 1, p[:, 1] + 1, 80, line=0)

    def _room(self, tt, calls, gain):
        """The temperature of a room: it follows the outside and gets warmer during the calls."""
        if not hasattr(self, "outside"):
            x = np.arange(self.t0, self.t1 + 3600, 3600.0)
            self.outside = x, 8 + 5 * np.sin((x - self.t0) / DAY * 2 * np.pi - 2) + np.cumsum(self.r.normal(0, 0.35, len(x)))
        out, on = np.interp(tt, *self.outside), np.zeros(len(tt), bool)
        if len(calls):
            k = np.maximum(np.searchsorted(calls[:, 0], tt, side="right") - 1, 0)
            on = (tt >= calls[k, 0]) & (tt < calls[k, 1])
        T, y, dt = np.empty(len(tt)), 20.0 if len(calls) else out[0] + 6, np.r_[0, np.diff(tt)] / 3600
        for i in range(len(tt)):
            y += dt[i] * ((out[i] - y + 9) * 0.02 + gain * on[i] - 0.06)
            T[i] = y
        return T + self.r.normal(0, 0.03, len(tt))

    def _air(self):
        r = self.r
        for i, room in enumerate(self.rooms):
            if r.random() > 0.55:
                continue
            tt = self.regular(float(r.choice([600, 1200, 1800])))
            T = np.interp(tt, *self.warm[i]) + r.uniform(-0.4, 0.4) if i in self.warm else self._room(tt, [], 0)
            T = np.round(T + r.normal(0, 0.03, len(tt)), 1)
            H = np.round(48 + np.cumsum(r.normal(0, 0.25, len(tt))) * 0.5 - (T - 20) * 2, 1)
            e, d = self.new("sensor", room, self.words[4], *self.changes(tt, T), cls="temperature", unit="°C", kind="measurement", platform="zha")
            f, _ = self.new("sensor", room, self.words[4], *self.changes(tt, H), cls="humidity", unit="%", kind="measurement", device=d, platform="zha")
            self.new("sensor", room, self.words[4], [self.t0 + 60], [str(int(r.integers(30, 100)))], cls="battery", unit="%", kind="measurement", device=d, platform="zha", category="diagnostic")
            if self.fault("air_stops", entity=e, when=(q := self.some_time())):
                for x in (e, f):
                    t, v = self.series[x]
                    self.series[x] = t[self.works(t, q)], v[self.works(t, q)]

    def _habits(self):
        """What people do together without any device having to do with the other. With dice of their own, so that the rest of the home stays the same."""
        keep, self.r = self.r, np.random.default_rng([self.seed, 11])
        r, n, acts = self.r, len(self.rooms), self.acts
        moved = np.r_[True, self.where[1:] != self.where[:-1]]
        self.crossed = {i: np.sort((acts - r.uniform(3, 40, len(acts)))[moved & (self.where != i) & (r.random(len(acts)) < 0.8)]) for i in {min(6, n - 1), int(r.integers(n))}}  # the rooms that one crosses to reach the others

        def plug(room, name, p, w, every):
            """A plug that is always on, and measures what somebody switches on and off by hand. Returns when it said so."""
            e, d = self.new("switch", self.rooms[room], "", [self.t0], ["on"], platform="tplink", name=name)
            line, tt = self.load(p[:, 0], p[:, 1], w), np.sort(np.r_[self.regular(every), p.ravel() + r.uniform(0.2, 2, p.size)])  # a big change is told at once
            k = np.maximum(np.searchsorted(p[:, 0], tt, side="right") - 1, 0)
            m, _ = self.new("sensor", self.rooms[room], "", *self.changes(tt, np.round(np.where((tt >= p[k, 0]) & (tt < p[k, 1]), w * r.normal(1, 0.01, len(tt)), 0.4), 1)), cls="power", unit="W", kind="measurement", device=d, platform="tplink", name=name)
            self.effect[e] = self.effect[m] = dict(watts=w, room=room, kind="plug", lines=[line])
            return [tt[np.minimum(np.searchsorted(tt, q), len(tt) - 1)] for q in p.T]

        often = [q for q in self.used if len(q[1]) >= 12]
        if often and r.random() < 0.6:  # who enters the study switches on the light and then the computer; who leaves switches off the computer and then the light, or the other way round
            room, p = often[int(r.integers(len(often)))]
            p = p[r.random(len(p)) < 0.9]
            a, b = p[:, 0] + r.uniform(3, 25, len(p)), p[:, 1] + (r.uniform(-40, -3, len(p)) if r.random() < 0.6 else r.uniform(3, 25, len(p)))
            b = np.minimum(np.maximum(b, a + 5), np.r_[a[1:] - 5, self.t1])
            if (b > a).all():
                plug(room, "Computer", np.c_[a, b], r.uniform(50, 180), 10.0)
        if r.random() < 0.4:  # a lamp behind the television that follows it by itself: when the plug says that it draws power, the lamp goes on
            a = acts[(self.where == 0) & self.dark & (r.random(len(acts)) < 0.12)]
            _, _, p = self.on_off(a, a + r.uniform(1800, 9000, len(a)))
            if len(p) > 6:
                on, off = plug(0, "Television plug", p, r.uniform(70, 160), 10.0)
                on, off, w = on + r.uniform(0.2, 2, len(on)), off + r.uniform(0.2, 2, len(off)), float(r.uniform(4, 10))
                e, _ = self.new("light", self.rooms[0], "", np.r_[self.t0, np.c_[on, off].ravel()], ["off"] + ["on", "off"] * len(on), platform="hue", name="Backlight")
                self.effect[e] = dict(watts=w, room=0, kind="light", lines=[self.load(on + 0.3, off + 0.3, w)])
        if r.random() < 0.3 and any(i == 1 for i, _ in self.used):  # the hood over the hob, that Home Assistant does not know, goes on with the light of the kitchen
            p = next(p for i, p in self.used if i == 1)
            p = p[r.random(len(p)) < 0.6]
            self.load(p[:, 0] + r.uniform(2, 20, len(p)), p[:, 1] - r.uniform(1, 30, len(p)), r.uniform(60, 140))
        if r.random() < 0.4:  # a lamp that a timer lights at every sunset, whoever is at home, and that they also use by hand
            i = 0 if r.random() < 0.5 else min(6, n - 1)
            a = np.r_[self.midnight + DAY * np.arange(self.days + 1) + 3600 * 17.3 + 90 * np.arange(self.days + 1) + r.uniform(0, 3, self.days + 1), acts[(self.where == i) & (r.random(len(acts)) < 0.15)]]
            a = a[(a > self.t0 + 600) & (a < self.t1 - 600)]
            t, v, p = self.on_off(a, a + r.uniform(1200, 7200, len(a)))
            w = float(r.uniform(4, 12))
            e, _ = self.new("light", self.rooms[i], "", t, v, platform="hue", name="Evening lamp")
            self.effect[e] = dict(watts=w, room=i, kind="light", lines=[self.load(p[:, 0] + 0.5, p[:, 1] + 0.5, w)])
        if r.random() < 0.4 and n > 3:  # "everything on", from the phone: it reaches the room of the guests too, and nobody goes there with it
            a = acts[r.random(len(acts)) < 0.05]
            if len(a) > 6:
                for k, i in enumerate((0, 3)):
                    own = acts[(self.where == i) & self.dark & (r.random(len(acts)) < 0.5)]
                    t, v, p = self.on_off(np.r_[a + 0.4 * k, own], np.r_[a, own] + r.uniform(600, 5400, len(a) + len(own)))
                    w = float(r.uniform(4, 12))
                    e, _ = self.new("light", self.rooms[i], "", t, v, platform="hue", name=("Ceiling lamp", "Bedside lamp")[k])
                    self.effect[e] = dict(watts=w, room=i, kind="light", lines=[self.load(p[:, 0] + 0.5, p[:, 1] + 0.5, w)])
        if r.random() < 0.5:  # a fridge that tells about its two doors, and has a third entity for "the door" that nobody ever updated
            for k, share in enumerate((0.35, 0.05)):
                a = acts[(self.where == 1) & (r.random(len(acts)) < share)]
                t, v, _ = self.on_off(a + 2, a + 2 + r.uniform(4, 30, len(a)))
                self.new("binary_sensor", self.rooms[1], "", t, v, cls="door", device="fridge", platform="home_connect", name=("Fridge door", "Freezer door")[k])
            for domain, name, v in (("sensor", "Door", "open" if r.random() < 0.5 else "closed"), ("switch", "Super cooling", "off"), ("select", "Mode", "eco")):
                self.new(domain, self.rooms[1], "", [self.t0], [v], cls="enum" if domain == "sensor" else None, device="fridge", platform="home_connect", name=name)
            for e in self.entities:
                if e["device"] == "fridge":
                    e["device_name"], e["domains"] = "Fridge", ["binary_sensor", "select", "sensor", "switch"]
        self.r = keep

    def _eyes(self):
        r = self.r
        for i, room in enumerate(self.rooms):
            if r.random() > (0.8 if self.rich else 0.6) and i not in self.automatic:
                continue
            mine = self.where == i
            caught = r.random(mine.sum()) < 0.93
            a = self.acts[mine][caught] + (5.0 if i in self.automatic else r.uniform(-3, 5, caught.sum()))
            ghosts = r.uniform(self.t0 + 600, self.t1 - 600, r.poisson(self.days * 0.5))
            cross = self.crossed.get(i, np.zeros(0))
            a, b = np.r_[a, ghosts, cross], np.r_[a + self.stay[mine][caught] * 0.8 + 60, ghosts + 60, cross + 45]
            hidden = len(self.truth)
            if self.fault("eye_dead", when=self.t0):
                t, v = np.array([self.t0]), np.array(["off"], object)
            else:
                if self.fault("eye_dies", when=(q := self.some_time())):
                    a, b = a[self.works(a, q)], b[self.works(a, q)]
                t, v, _ = self.on_off(a, b)
            e, d = self.new("binary_sensor", room, self.words[1], t, v, cls=str(r.choice(["motion", "occupancy"])))
            if len(self.truth) > hidden:
                self.truth[-1]["entity"] = e
            self.new("sensor", room, self.words[1], [self.t0 + 60, self.t0 + 5e5], ["91", "90"], cls="battery", unit="%", kind="measurement", device=d, category="diagnostic")
        a = self.acts[r.random(len(self.acts)) < 0.06]
        if len(a) > 10:
            t, v, _ = self.on_off(a, a + r.uniform(5, 40, len(a)))
            self.new("binary_sensor", self.rooms[1], self.words[7], t, v, cls="door", platform="zha")

    def _alone(self):
        """What lives by itself: a freezer on a plug that measures, and the water. With dice of their own, so that the rest of the home stays the same."""
        keep, self.r = self.r, np.random.default_rng([self.seed, 7])
        r = self.r
        if self.rich or r.random() < 0.5 or self.wanted & {"fridge_stops", "fridge_runs"}:
            every, share, w, t, runs = r.uniform(2100, 4500), r.uniform(0.3, 0.45), r.uniform(45, 110), self.t0 + r.uniform(60, 3000), []
            while t < self.t1:
                runs.append((t, t + every * share * r.uniform(0.8, 1.25)))
                t = runs[-1][1] + every * (1 - share) * r.uniform(0.8, 1.25) + (r.uniform(1800, 5400) if r.random() < every / DAY else 0)  # once a day it melts its ice
            p, q = np.array(runs), self.t1 - 3600 * r.uniform(30, 60) / (3 if self.rich else 1)
            stop, stuck = self.fault("fridge_stops", when=q), self.fault("fridge_runs", when=q)
            if stop or stuck:
                p = p[p[:, 0] < q]
                p[-1, 1] = self.t1 + 10 if stuck else p[-1, 1]
            line = self.load(p[:, 0], p[:, 1], w)
            e, device = self.new("switch", self.rooms[1], "", [self.t0], ["on"], platform="tplink", name="Freezer")
            tt = self.regular(float(r.choice([5, 10, 30])))
            k = np.maximum(np.searchsorted(p[:, 0], tt, side="right") - 1, 0)
            m, _ = self.new("sensor", self.rooms[1], "", *self.changes(tt, np.round(np.where((tt >= p[k, 0]) & (tt < p[k, 1]), w * r.normal(1, 0.01, len(tt)), 0.9), 1)), cls="power", unit="W", kind="measurement", device=device, platform="tplink", name="Freezer")
            self.effect[e] = self.effect[m] = dict(watts=w, room=1, kind="plug", lines=[line])
            if stop or stuck:
                self.truth[-1]["entity"] = m
        if self.rich or r.random() < 0.35 or "water_leaks" in self.wanted:
            a, tt, cubic = self.acts[r.random(len(self.acts)) < 0.35], self.regular(60.0), r.random() < 0.5
            v = 1000 * r.uniform(50, 900) + np.r_[0, np.cumsum(r.gamma(1.5, 8, len(a)))][np.searchsorted(a, tt)]
            if leak := self.fault("water_leaks", when=(q := self.some_time())):
                v = v + np.maximum(0, tt - q) / 3600 * r.uniform(8, 30)
            e, _ = self.new("sensor", None, "", *self.changes(tt, np.floor(v / (least := r.choice([1, 10]))) * least / (1000 if cubic else 1), "%.3f"), cls="water", unit="m³" if cubic else "L", kind="total_increasing", platform="mqtt", name="Water meter")
            if leak:
                self.truth[-1]["entity"] = e
        self.r = keep

    def power(self, t, line=0):
        p = np.array(sorted(q[:2] for q in self.jumps if q[2] == line))
        return np.cumsum(p[:, 1])[np.maximum(np.searchsorted(p[:, 0], t, side="right") - 1, 0)]

    def _main_meter(self):
        r = self.r
        self.every = 10.0 if self.rich or "cover_dead" in self.wanted else float(r.choice([5, 10, 10, 30, 60]))  # seconds between two readings: how good the witness is
        t = self.regular(self.every)
        w = [120 / self.phases + self.power(t, line) for line in range(self.phases)]
        g = np.arange(self.t0, self.t1 + 600, 600)
        clouds, solar = r.uniform(0.3, 1, len(g)), 3000 if r.random() < 0.3 and not self.rich else 0
        self.two_ways = solar > 0 and np.random.default_rng([self.seed, 13]).random() < 1 / 3  # a clamp around the cable measures how much flows, and not whether it comes in or goes out

        def sun(t):
            """An exchange meter with solar panels: what they make shows up as negative."""
            h = (t - self.midnight) % DAY / 3600
            return solar * np.maximum(0, np.sin((h - 7) / 11 * np.pi)) * (h > 7) * (h < 18) * np.interp(t, g, clouds)
        name, platform, box, self.meters = self.words[8] if self.language != "en" else "Main meter", None, None, []
        for line, x in enumerate(w):
            x = np.abs(x - sun(t) / self.phases) if self.two_ways else x - sun(t) / self.phases
            x = np.round(x + r.normal(0, 2 + 0.004 * np.abs(x)))
            platform = platform or str(r.choice(["shelly", "dsmr", "homewizard"]))
            e, box = self.new("sensor", None, name + (" L%d" % (line + 1) if self.phases > 1 else ""), *self.changes(t, x), cls="power", unit="W", kind="measurement", platform=platform, device=box)
            self.meters.append(e)
        self.meter = self.meters[0]
        weak = self.fault("line_weak", when=self.t0)
        if weak or r.random() < 0.5:
            z = r.uniform(0.75, 1.1) if weak else r.uniform(0.12, 0.33)
            tv = self.regular(30.0)
            half = np.arange(self.t0, self.t1 + 1800, 1800)
            v = np.clip(np.interp(tv, half, 231 + np.cumsum(r.normal(0, 0.8, len(half))) * 0.3), 226, 238) - z * (self.power(tv) - sun(tv)) / 230 + r.normal(0, 0.3, len(tv))
            volts, _ = self.new("sensor", self.rooms[-1], "voltmeter", *self.lazy(tv, np.round(v, 1), float(r.choice([0, 1, 5]))), cls="voltage", unit="V", kind="measurement", platform="shelly")
            if weak:
                self.truth[-1].update(entity=volts, ohm=z)
            if self.fault("machine_trips", when=self.t0):  # a machine that stops when the voltage falls too low
                start = tv[(v < np.percentile(v, 1.2)) & (r.random(len(v)) < 0.25)]
                start = start[np.r_[True, np.diff(start) > 3600]][:40] + 8 if len(start) else start
                t, s, _ = self.on_off(start, start + 90, "Undervoltage fault", "Normal")
                x, _ = self.new("sensor", None, "Well pump", t, s, platform="modbus")
                self.truth[-1].update(entity=x, cause=volts, times=len(start))

    def _dirt(self):
        """Holes in the network and restarts: "unavailable" for a while, then every state is written again."""
        r = self.r
        for e in self.series:
            for _ in range(r.poisson(self.days * 0.08)):
                a = r.uniform(self.t0, self.t1)
                self.series[e] = self._hole(*self.series[e], a, a + r.exponential(900))
        restarts = np.sort(r.uniform(self.t0 + DAY, self.t1 - DAY, int(r.integers(0, 4))))
        for a in restarts:
            self.restart(a)
        for e, (t, v) in self.series.items():
            self.series[e] = t[t <= self.t1], v[t <= self.t1]
        dice = np.random.default_rng([self.seed, 8])
        mine = [e for e in self.entities if not e["category"] and e["platform"] in ("mqtt", "hue", "zha", "homekit_controller") and e["id"] != getattr(self, "meter", None) and e["class"] != "water"]
        gone, q = mine[int(dice.integers(len(mine)))]["device"] if mine else None, self.t0 + DAY * dice.uniform(0.45, 0.8) * self.days
        if gone and self.fault("goes_away", entity=next(e["id"] for e in mine if e["device"] == gone), when=q):
            for e in self.entities:
                if e["device"] == gone:  # with everything it measures; at every restart Home Assistant writes again that it is not there
                    (t, v), again = self.series[e["id"]], np.r_[q, restarts[restarts > q] + 40]
                    self.series[e["id"]] = np.r_[t[t < q], again], np.r_[v[t < q], np.full(len(again), "unavailable", object)]

    def restart(self, a):
        """Who depends on a connection says "unavailable" while Home Assistant stops. When it starts again, every state is written again."""
        for e in self.series:
            self.series[e] = self._hole(*self.series[e], a, a + 35 + self.r.uniform(0, 8))
        self.starts = sorted([*self.starts, float(a) + 35])

    def take_out(self, entity, a):
        """Somebody tells the recorder to leave an entity out, and restarts: this was its last word."""
        t, v = self.series[entity]
        self.series[entity] = t[t <= a], v[t <= a]

    @staticmethod
    def _hole(t, v, a, b):
        k = np.searchsorted(t, b, side="right") - 1
        if k < 0:
            return t, v
        out = (t > a) & (t <= b)
        t2, v2 = np.r_[t[~out], a, b], np.r_[v[~out], ["unavailable"], v[k: k + 1]]
        o = np.argsort(t2, kind="stable")
        return t2[o], v2[o]

    # --- ways out ---
    def house(self, night=None, keeps=10):
        """Straight into memory. `night`: as it was on that night, when the recorder remembered only some days: who had not changed for longer is known by its state, and nothing more."""
        from engine.house import House
        series = {e: s for e, s in self.series.items() if len(s[0])}
        if night is not None:
            first, cut = night - keeps * DAY, {}
            for e, (t, v) in series.items():
                i, j = np.searchsorted(t, [first, night])
                if j:
                    cut[e] = (t[i:j], v[i:j]) if j > i else (np.array([first]), v[i - 1: i])
            series = cut
        return House([dict(e) for e in self.entities], series, self.energy, starts=[s for s in self.starts if night is None or night - keeps * DAY < s < night])

    def write(self, folder, zone="Europe/Amsterdam"):
        """The same home as a real configuration folder of Home Assistant: its database and its registries."""
        os.makedirs(os.path.join(folder, ".storage"), exist_ok=True)
        path = os.path.join(folder, "home-assistant_v2.db")
        if os.path.exists(path):
            os.remove(path)
        db = sqlite3.connect(path)
        db.executescript("create table states_meta(metadata_id integer primary key, entity_id text); create table state_attributes(attributes_id integer primary key, shared_attrs text);"
                         "create table states(state_id integer primary key, metadata_id int, state text, attributes_id int, last_updated_ts real, last_reported_ts real);"
                         "create index i on states(metadata_id, last_updated_ts); create table recorder_runs(run_id integer primary key, start datetime);")
        db.executemany("insert into recorder_runs(start) values(?)", [(datetime.fromtimestamp(s, timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f"),) for s in self.starts])
        known, keys = {}, {"cover": ("current_position",), "climate": ("hvac_action", "current_temperature"), "light": ("brightness",)}
        for i, e in enumerate(self.entities, 1):
            db.execute("insert into states_meta values(?,?)", (i, e["id"]))
            base, rows = {k: v for k, v in (("friendly_name", e["name"]), ("device_class", e["class"]), ("unit_of_measurement", e["unit"]), ("state_class", e["kind"])) if v}, []
            for t, s in zip(*self.series[e["id"]]):
                p = str(s).split("~")
                a = json.dumps(dict(base, **dict(zip(keys.get(e["id"].split(".")[0], ()), p[1:]))), ensure_ascii=False)
                rows.append((i, p[0], known.setdefault(a, len(known) + 1), float(t), float(t)))
            db.executemany("insert into states(metadata_id, state, attributes_id, last_updated_ts, last_reported_ts) values(?,?,?,?,?)", rows)
        db.executemany("insert into state_attributes values(?,?)", [(i, a) for a, i in known.items()])
        db.commit()
        db.close()
        areas = {s: "a%d" % i for i, s in enumerate(self.rooms)}
        devices = {e["device"]: dict(id=e["device"], name=e["device_name"], name_by_user=None, area_id=areas.get(e["area"]), entry_type=None, via_device_id=None) for e in self.entities}
        for name, d in {"core.entity_registry": {"entities": [dict(entity_id=e["id"], device_id=e["device"], platform=e["platform"], area_id=None, disabled_by=None, entity_category=e["category"], device_class=None,
                                                                  original_device_class=e["class"]) for e in self.entities]},
                        "core.device_registry": {"devices": list(devices.values())}, "core.area_registry": {"areas": [dict(id=i, name=s) for s, i in areas.items()]}, "energy": self.energy, "core.config": {"time_zone": zone}}.items():
            with open(os.path.join(folder, ".storage", name), "w", encoding="utf-8") as f:
                json.dump({"data": d}, f)


DEMO = ("light_dies", "eye_dead", "plug_lies", "machine_trips", "wrong_room", "fridge_stops")


def demo_house(number=0):
    """The home of the pictures in the README, or another one for every other number."""
    return FakeHouse(number or 98, DEMO, days=21, rich=True, language="en", meter=True, now=time.time() if number else 1.7979e9).house()
