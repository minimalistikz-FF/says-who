"""The home in memory: its entities, what they are and everything they said. No name of a brand or of a room is written anywhere."""
import gzip
import json
import re
import sys
import time
from datetime import datetime

import numpy as np

from .export import describe, oldest, starts as noted, states, still

DEAD = ("unavailable", "unknown", "None")
DAY = 86400
ZONE = [None]  # the time zone of the home; None is that of the computer


class House:
    def __init__(self, entities, series, energy=None, zone=None, starts=()):
        """`series`: entity id → (times, states) or (times, states, last time each state was confirmed). `zone`: the hours of the home, if this computer may live elsewhere.
        `starts`: when Home Assistant started."""
        self.zone = zone
        if zone:
            set_zone(zone)
        self.entities = {e["id"]: e for e in entities}
        self.energy, self.kinds, self.facts = energy or {}, {}, None  # the last two are filled by who needs them
        self.registry = set()  # everything that exists, also when nothing is known about it
        self.known = set()  # who is remembered from the days before this history (see memory.py)
        self._series, self._num, self._per = {e: v[:2] for e, v in series.items() if len(v[0])}, {}, {}
        self._confirmed = {e: v[2] for e, v in series.items() if len(v) > 2}
        if not self._series:
            raise ValueError("no history: is the recorder of Home Assistant on?")
        self._same_thing()
        names = [e.get("device_name") for e in {e["device"]: e for e in entities if e.get("device")}.values()]
        self._repeated = {n for n in names if names.count(n) > 1}
        self.start, self.end = min(t[0] for t, _ in self._series.values()), max(t[-1] for t, _ in self._series.values())
        self.days = (self.end - self.start) / DAY
        if self.days < 1 / 24:
            raise ValueError("less than an hour of history. If Home Assistant is new, try again tomorrow. If it is not, is its recorder on?")
        self.grid = np.arange(self.start + 60, self.end, 10.0)
        self.restarts = [(max(t[np.searchsorted(t, s) - 1] for t, _ in self._series.values() if t[0] < s), s) for s in starts if self.start < s < self.end]  # the last word before, and the start
        # at every start Home Assistant writes all the states again: who is missing was taken out of the recorder, or removed, and is not broken. A start of a few minutes ago cannot tell yet, the one before can
        told = [s for _, s in self.restarts if s < self.end - 900]
        self.left_out = {e for e, (t, _) in self._series.items() if told and t[-1] < told[-1]}
        for e in self.left_out:
            self._series.pop(e)

    @classmethod
    def read(cls, path):
        """From the file written by export.py."""
        with (gzip.open if open(path, "rb").read(2) == b"\x1f\x8b" else open)(path, "rb") as f:
            head, rows = json.loads(f.readline()), {}
            for line in f:
                i, t, s = line.rstrip(b"\r\n").split(b";", 2)
                v = rows.get(i)
                if v is None:
                    v = rows[i] = ([], [], [])
                t, _, more = t.partition(b"+")
                v[0].append(float(t))
                v[1].append(sys.intern(s.decode()))
                v[2].append(float(t) + float(more or 0))
        return cls(head["entities"], {head["entities"][int(i)]["id"]: (np.array(t), np.array(s, object), np.array(c)) for i, (t, s, c) in rows.items()}, head.get("energy"), head.get("zone"), head.get("starts", ()))

    @classmethod
    def ask(cls, run, home, days=30, reported=True):
        """Straight from the database: `run` executes a query, `home` holds the registries (see export.py)."""
        entities, numbers = describe(run, home)
        series, since = {}, max(time.time() - days * DAY, oldest(run))
        for e, m in zip(entities, numbers):
            rows = [(t, t + dt, sys.intern(s)) for t, dt, s in (states(run, m, e["id"], since, reported) if m is not None else ())] or still(home, e["id"], since)
            if rows:
                t, c, s = zip(*rows)
                series[e["id"]] = np.array(t), np.array(s, object), np.array(c)
        house = cls(entities, series, home.get("energy"), home.get("zone"), noted(run))
        house.registry = {e["entity_id"] for e in home["entities"] if not e.get("disabled_by")} | set(series)
        return house

    def _same_thing(self):
        """The same object seen twice: the only channel of a device, or a second integration ("Plug" and "Plug Matter")."""
        children, first = {}, {}
        for e in self.entities.values():
            if e.get("parent"):
                children.setdefault(e["parent"], set()).add(e["device"])
        for e in self.entities.values():
            if e.get("parent") and len(children[e["parent"]]) == 1:
                e["name"] = (e.get("parent_name") or e["name"]) if e["name"] == e["device_name"] else e["name"]
                e["device"], e["device_name"] = e["parent"], e.get("parent_name") or e["device_name"]
        for e in self.entities.values():
            if e.get("device") and e.get("device_name"):
                first.setdefault((e.get("area"), e["device_name"].lower()), (e["device"], e["device_name"]))
        for e in self.entities.values():
            words, p = (e.get("device_name") or "").rsplit(" ", 1), e.get("platform") or ""
            if e.get("device") and len(words) == 2 and words[1].lower() in (p, p.replace("_", ""), "".join(x[:1] for x in p.split("_"))):
                e["device"], e["device_name"] = first.get((e.get("area"), words[0].lower()), (e["device"], e["device_name"]))

    # --- what an entity said ---
    def history(self, eid):
        return self._series.get(eid, (np.zeros(0), np.zeros(0, object)))

    def part(self, eid, k=0):
        """The state (k = 0) or the attribute k that travels with it."""
        t, s = self.history(eid)
        if eid.split(".")[0] not in ("light", "cover", "climate"):
            return t, s if k == 0 else np.full(len(s), "", object)
        return t, np.array([(x.split("~") + [""] * k)[k] for x in s], object)

    def numbers(self, eid, k=0):
        """Times and values, only where the state is a number. Power always in watts."""
        if (eid, k) not in self._num:
            t, s = self.part(eid, k)
            v = np.full(len(s), np.nan)
            for i, x in enumerate(s):
                try:
                    v[i] = float(x)
                except ValueError:
                    pass
            ok = np.isfinite(v)
            self._num[eid, k] = t[ok], v[ok] * (1000 if self.entities[eid].get("unit") == "kW" else 1)
        return self._num[eid, k]

    def at(self, eid, times, k=0, max_age=None):
        """The value at some times: the last one received, because Home Assistant writes only what changes."""
        t, v = self.numbers(eid, k)
        if not len(t):
            return np.full(len(times), np.nan)
        i = np.searchsorted(t, times, side="right") - 1
        r = np.where(i >= 0, v[np.maximum(i, 0)], np.nan)
        return np.where(times - t[np.maximum(i, 0)] > max_age, np.nan, r) if max_age else r

    def gone(self, eid, times):
        """True where the entity was not answering: in those moments it cannot testify."""
        t, s = self.history(eid)
        dead = np.fromiter((x in DEAD for x in s), bool, len(s))
        return dead[np.maximum(np.searchsorted(t, times, side="right") - 1, 0)] if dead.any() else np.zeros(len(times), bool)

    def on_grid(self, eid):
        """A measure every 10 seconds, empty while the instrument did not answer."""
        if ("grid", eid) not in self._num:
            self._num["grid", eid] = np.where(self.gone(eid, self.grid), np.nan, self.at(eid, self.grid))
        return self._num["grid", eid]

    def periods(self, eid, k=0):
        """Start, end and value of every stretch with the same state."""
        if (eid, k) not in self._per:
            t, s = self.part(eid, k)
            if len(t):
                new = np.r_[True, s[1:] != s[:-1]]
                t, s = t[new], s[new]
            self._per[eid, k] = t, np.r_[t[1:], self.end] if len(t) else t, s.astype(str)
        return self._per[eid, k]

    def news(self, eid):
        """The messages of a sensor: when, the last time each was confirmed, what. After a restart Home Assistant writes the last value again: until somebody confirms it, it is no news."""
        t, s = self.history(eid)
        said, dead = self._confirmed.get(eid, t), np.isin(s.astype(str), DEAD)
        last = np.maximum.accumulate(np.where(dead, -1, np.arange(len(t))))  # the last valid message until each one
        before = np.r_[-1, last[:-1]]
        old = np.r_[False, dead[:-1]] & (before >= 0) & (s == s[np.maximum(before, 0)]) & (said - t < 60)
        ok = ~dead & ~old
        return t[ok], said[ok], s[ok]

    def silences(self, eid):
        """How long each gap between two messages lasted, and when it began. A value that is repeated is not silence."""
        t, said, _ = self.news(eid)
        return np.r_[t[1:], self.end] - said, said

    def changes(self, eid):
        """When the value became another one."""
        t, _, s = self.news(eid)
        return t[np.r_[True, s[1:] != s[:-1]]] if len(t) else t

    def watched(self, eid):
        """Days of history of this entity: a device added yesterday is not judged."""
        t, _ = self.history(eid)
        return (self.end - t[0]) / DAY if len(t) else 0.0

    def alive(self, eid):
        """Share of that time with a valid state."""
        a, b, s = self.periods(eid)
        return float((b - a)[~np.isin(s, DEAD)].sum() / max(1.0, self.end - a[0])) if len(a) else 0.0

    # --- who is who ---
    def find(self, domain=None, cls=None, unit=None, test=None):
        def among(x, y):
            return y is None or x == y if isinstance(y, str) or y is None else x in y
        return [i for i, e in self.entities.items() if i in self._series and among(i.split(".")[0], domain) and among(e.get("class"), cls) and among(e.get("unit"), unit) and (test is None or test(e))]

    def who(self, eid):
        """The physical thing behind an entity: its device, or the entity itself when it has none."""
        e = self.entities[eid]
        return e["device"] if e.get("device") and not e.get("service") else eid

    def name(self, eid):
        e = self.entities[eid]
        n = e.get("device_name") if e.get("device") else e.get("name")
        return n if n and n != eid and n not in self._repeated else eid.split(".")[1].replace("_", " ").capitalize()

    def siblings(self, eid):
        d = self.entities[eid].get("device")
        return [x for x, e in self.entities.items() if d and e.get("device") == d and x != eid]


def set_zone(name):
    try:
        from zoneinfo import ZoneInfo
        ZONE[0] = ZoneInfo(name) if name else None
    except Exception:  # noqa: BLE001 - a zone this computer does not know: its own will do
        ZONE[0] = None


def local(t):
    return datetime.fromtimestamp(float(t), ZONE[0])


def hour(t):
    """Hour of the day, with decimals."""
    d = local(t)
    return d.hour + d.minute / 60


def words(text):
    return set(re.findall(r"[^\W\d_]+", (text or "").lower()))
