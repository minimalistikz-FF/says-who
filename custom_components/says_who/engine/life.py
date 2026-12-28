"""The last seven days of every device, the picture at the centre of the page: when it answered, what it did, and whether anything else noticed.

It judges nothing. Every mark is an event that the links have already weighed: the page only gives it a colour.
"""
import numpy as np

from .house import DAY, DEAD
from .kinds import DOORS, PEOPLE
from .links import facts

DAYS, SLOT = 7, 600  # one mark every ten minutes: a screen cannot show more
UNKNOWN, MISSED, NOTICED, LOST = 0, 1, 2, 3  # nothing could tell; not this time; noticed; it always was, and since it broke it no longer is
STRENGTH = np.array([0, 1, 3, 2])  # two events in the same ten minutes: what somebody noticed comes first
WAVES = ("power", "temperature", "humidity", "carbon_dioxide", "illuminance", "pm25", "pressure", "atmospheric_pressure", "voltage", "water", "gas", "energy")
USED = {"light", "switch", "cover", "climate", "fan", "lock", "valve", "siren", "humidifier", "water_heater", "vacuum", "lawn_mower", "media_player"}


def since(h):
    return max(h.start, h.end - DAYS * DAY)


def life(h, x, d):
    """Adds to every device its week. Times are counted in slots of ten minutes from `since`."""
    first, marks, bands = since(h), {k: [] for k in d}, {k: [] for k in d}

    def place(t):
        return np.round((np.asarray(t, float) - first) / SLOT, 1)

    def add(k, t, how):
        if k in marks:
            marks[k].append((np.asarray(t, float), np.broadcast_to(how, len(t))))

    for f in facts(h):
        k, end = h.who(f["entity"]), np.where(np.isfinite(f["end"]), f["end"], f["start"])
        add(k, f["start"], UNKNOWN)
        if f["domain"] in USED and f["value"] != "moving":
            long = (end - f["start"] > SLOT) & (end > first)
            bands.get(k, []).extend(zip(np.maximum(f["start"][long], first), end[long]))
    for y in x.real:  # a plug that is always on lives in the steps of its load
        if y not in x.meters:
            add(h.who(y), h.grid[x.steps[y][0]], UNKNOWN)
    own = {(q["fact"]["entity"], q["witness"]) for q in x.links if q["how"] != "people" and len(q["fact"]["members"]) == 1}
    for q in x.links:
        f, t = q["fact"], q["times"]
        how = np.where(q["hits"], NOTICED, np.where(t >= q["broken"]["when"], LOST, MISSED) if q["broken"] else MISSED)
        if q["how"] == "people":  # it proves that who sees is awake. About what was used it says something only if it is a door, or the lock of one
            add(h.who(q["witness"]), t, how)
            if f["cls"] in DOORS or f["domain"] == "lock" and h.entities[q["witness"]].get("class") in DOORS:
                add(h.who(f["entity"]), t, how)
        elif len(f["members"]) == 1:
            add(h.who(f["entity"]), t, how)
        elif q["broken"]:
            for e in f["members"]:
                if (e, q["witness"]) not in own:
                    add(h.who(e), t, how)
    for e in h.find("climate"):  # a call that made the room warmer was noticed by its thermometer
        a, b, s = h.periods(e, 1)
        for way, name in ((1, "heating"), (-1, "cooling")):
            i = np.flatnonzero((s == name) & (b - a > 5400))
            if len(i):
                rise = way * (h.at(e, np.minimum(b[i], a[i] + 6 * 3600), 2) - h.at(e, a[i], 2))
                add(h.who(e), a[i], np.where(rise > 0, NOTICED, UNKNOWN))
    for k, v in d.items():
        t, how = (np.concatenate([q[i] for q in marks[k]] or [np.zeros(0)]) for i in (0, 1))
        ok = (t >= first) & (t < h.end)
        slots, how = ((t[ok] - first) // SLOT).astype(int), how[ok].astype(int)
        best = {}
        for s, w in zip(slots.tolist(), how.tolist()):
            if s not in best or STRENGTH[w] > STRENGTH[best[s]]:
                best[s] = w
        if all(q["role"] == "shared" for q in v["witnesses"]) and v["proof"] != "seen":  # its card says that nothing can tell, or not yet: its week must not say the opposite
            best = {s: UNKNOWN if w == NOTICED else w for s, w in best.items()}
        v["life"] = dict(marks=[q for s in sorted(best) for q in (s, best[s])], bands=[place(q).tolist() for q in joined(sorted(bands[k]))], gaps=[place(q).tolist() for q in gaps(h, v, first)], wave=None)
        if v["kind"] in ("air", "lux") or v["kind"] == "meter" and (not best or x.meter in v["entities"]):
            v["life"]["wave"] = wave(h, x, v, first)
    return dict(since=first, slot=SLOT, slots=int(np.ceil((h.end - first) / SLOT)), pulse=pulse(h, x, first), links=noticed(h, x, d, first))


def noticed(h, x, d, first):
    """[device, witness, when, how, mutual]: the page draws a line between the two marks of the same moment. `how`: the witness "felt" it, "saw" who used it,
    "opened", or saw somebody "too". When it is not `mutual` the line says something about the witness only, and the device does not show it."""
    trusted, out = {(k, q["id"], q["role"] == "sees") for k, v in d.items() for q in v["witnesses"] if not q["broken"] and q["role"] != "shared"}, {}
    for q in x.links:
        f, people, t = q["fact"], q["how"] == "people", np.asarray(q["times"], float)
        a, b = h.who(f["entity"]), h.who(q["witness"])
        mutual = (a, b, False) in trusted
        if a != b and len(f["members"]) == 1 and (mutual or people and (b, a, True) in trusted):
            t = t[np.asarray(q["hits"], bool) & (t >= first) & (t < h.end)]
            how = "felt" if not people else "opened" if h.entities[q["witness"]].get("class") in DOORS else "too" if f["cls"] in PEOPLE else "saw"
            out.setdefault((a, b, how, mutual), set()).update(((t - first) // SLOT).astype(int).tolist())
    return [[a, b, sorted(s), how, mutual] for (a, b, how, mutual), s in out.items() if s]


def pulse(h, x, first):
    """What the whole home draws, ten minutes by ten minutes: the steps of its curve are the marks of the devices."""
    if not x.meter:
        return None
    y = x.way[x.meter] * h.on_grid(x.meter)[max(0, int((first - h.grid[0]) // 10)):]
    y = y[: len(y) // 60 * 60].reshape(-1, 60)
    with np.errstate(all="ignore"):
        y = np.where(np.isfinite(y).sum(1) > 10, np.nanmean(np.where(np.isfinite(y).any(1, keepdims=True), y, 0), 1), np.nan)
    return dict(device=h.who(x.meter), v=[None if not np.isfinite(q) else round(float(q)) for q in y])


def joined(parts, near=0.0):
    out = []
    for a, b in parts:
        if out and a - out[-1][1] <= near:
            out[-1][1] = max(b, out[-1][1])
        else:
            out.append([a, b])
    return out


def gaps(h, v, first):
    """When it did not answer: nothing of it, or the sensor of its own connection said so."""
    best = max(v["entities"], key=h.alive)
    a, b, s = h.periods(best)
    away = [(p, q) for p, q in zip(a[np.isin(s, DEAD)], b[np.isin(s, DEAD)])]
    if len(a) and a[0] > first:
        away.append((first, a[0]))  # it was not there yet
    for e in v["entities"]:
        if h.entities[e].get("class") == "connectivity":
            a, b, s = h.periods(e)
            if (b - a)[s == "off"].sum() < 0.3 * (h.end - h.start):
                away += [(p, q) for p, q in zip(a[s == "off"], b[s == "off"])]
    around = [(p - 60, q + 600) for p, q in h.restarts]
    away = [(max(p, first), q) for p, q in away if q > first and q - p > 20 and not any(r <= p and q <= s for r, s in around)]  # at a restart everything is away for a moment
    return joined(sorted(away), SLOT / 4)


def wave(h, x, v, first):
    """The measure of a sensor, hour by hour. Of a counter, how much it moved in that hour."""
    mine = [e for e in v["entities"] if h.entities[e].get("class") in WAVES and len(h.numbers(e)[0]) > 20 and not h.entities[e].get("category")]
    if not mine:
        return None
    e = x.meter if x.meter in v["entities"] else min(mine, key=lambda e: (WAVES.index(h.entities[e]["class"]), -len(h.numbers(e)[0])))
    t = np.arange(first + 60, h.end, 120.0)
    y = np.where(h.gone(e, t), np.nan, h.at(e, t))
    n = int(np.ceil(len(t) / 30))
    y = np.r_[y, np.full(n * 30 - len(y), np.nan)].reshape(n, 30)
    with np.errstate(all="ignore"):
        y = np.where(np.isfinite(y).sum(1) > 5, np.nanmean(np.where(np.isfinite(y).any(1, keepdims=True), y, 0), 1), np.nan)
    power, unit = h.entities[e]["class"] == "power", h.entities[e].get("unit") or ""
    if h.entities[e].get("kind") in ("total", "total_increasing"):
        y, unit = np.r_[np.maximum(np.diff(y), 0), np.nan], "kW" if unit == "kWh" else unit + "/h"  # when it starts again from zero, nothing flowed back
    return dict(unit="W" if power else unit, of=h.entities[e]["class"], v=[None if not np.isfinite(q) else round(float(q), 0 if power or abs(q) >= 1000 else 1) for q in y])
