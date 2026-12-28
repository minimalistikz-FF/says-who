"""Runs the checks and gives each device its card: who saw it work, how many days would pass before knowing that it silently broke and,
if nobody can testify, which sensor would."""
import time
import traceback

import numpy as np

from .checks import CHECKS, COMMANDS, MEASURES, Case
from .house import DEAD
from .life import life
from .links import DOORS, EYES, days_to_notice

FORMAT = 2  # of the answer: an integration that finds an older one among its files asks again
ORDER = {"fault": 0, "warning": 1, "note": 2, "ok": 3, "error": 4}
THE_LINE = {"line", "voltage"}  # they judge the electric line, not the sensor that measures it
KINDS = (("cover", {"cover"}), ("climate", {"climate", "water_heater", "humidifier"}), ("lock", {"lock"}), ("robot", {"vacuum", "lawn_mower"}), ("eye", {"camera"}))
AIR = {"temperature", "humidity", "illuminance", "carbon_dioxide", "pm25", "pm10", "pressure", "atmospheric_pressure", "volatile_organic_compounds", "volatile_organic_compounds_parts"}


def kind(h, entities):
    """What a device is, from what it can do. None = nothing to prove (networks, bridges, remotes, services)."""
    e = [h.entities[x] for x in entities]
    domains = {d for x in e for d in x.get("domains") or [x["id"].split(".")[0]]}
    main = [x for x in e if not x.get("category")]
    mine = {x["id"].split(".")[0] for x in main}
    classes, every = {x.get("class") for x in main}, {x.get("class") for x in e}
    if "device_tracker" in domains or every & {"data_rate", "data_size"} or any(x.get("via") == e[0]["device"] for x in h.entities.values()) or "permit_join" in str(entities):
        return None  # routers and bridges: if they fall, everybody notices
    for k, d in KINDS:
        if domains & d and (k == "eye" or mine & d):
            return k
    # the entity that has the name of the device says what it is: a fridge has a light, but it is not called like the light
    head = {x["id"].split(".")[0] for x in main if x["name"] in (x.get("device_name"), x["id"]) or x["name"].lower() == h.name(x["id"]).lower()}
    if "light" in head or mine == {"light"}:
        return "light"
    if "media_player" in mine:
        used = any(np.sum(np.isin(h.periods(x["id"])[2], ("off", "standby"))) >= 3 for x in main if x["id"].startswith("media_player."))
        return "screen" if used else None
    if classes & (EYES | DOORS) and not mine & {"switch", "select", "light"}:
        return "eye"
    if head & {"switch", "fan", "valve", "siren"}:
        return "switch"
    if ("enum" in every or "select" in mine) and mine & {"switch", "select", "number", "binary_sensor"}:
        return "appliance"
    if mine & {"switch", "fan", "valve", "siren", "light"}:
        return "light" if "light" in mine else "switch"
    if classes & {"power", "energy", "voltage", "current", "water", "gas"}:
        return "meter"
    if classes & AIR:
        return "lux" if classes & AIR == {"illuminance"} else "air"
    return None


def devices(h, admit=()):
    """`admit`: who reports faults of its own is a device too, whatever it is."""
    per = {}
    for e, d in h.entities.items():
        if d.get("device") and not d.get("service") and len(h.history(e)[0]):
            per.setdefault(d["device"], []).append(e)
    r = {}
    for k, entities in per.items():
        what = kind(h, entities) or ("appliance" if k in admit else None)
        if what:
            r[k] = dict(id=k, kind=what, entities=entities, name=h.name(entities[0]), area=next((h.entities[e]["area"] for e in entities if h.entities[e].get("area")), None))
    return r


def diagnose(home, log=None, case=None):
    """The whole job: from a House to a dictionary with findings, devices and advice, ready to become JSON (None stands for never)."""
    t = time.time()
    x = case or Case(home)
    if log:
        log("  links          %.1f s" % (time.time() - t))
    found, order = [], [c for c, _ in CHECKS]
    for code, f in CHECKS:
        t = time.time()
        try:
            for r in f(x) or ():
                found.append(dict(r, code=code, names=list(dict.fromkeys(home.name(e) for e in r["about"])), area=home.entities[r["about"][0]].get("area"),
                                  by_names=list(dict.fromkeys(home.name(e) for e in r["by"]))))
        except Exception:  # a check that trips over a strange home must not stop the others
            found.append(dict(code=code, state="error", about=[], by=[], values={"error": traceback.format_exc(limit=3)}, names=[], area=None, by_names=[], chart=None, kind=None))
        if log and time.time() - t > 0.05:
            log("  %-14s %.1f s" % (code, time.time() - t))
    found.sort(key=lambda r: (ORDER[r["state"]], order.index(r["code"])))
    for r in found:
        if r["about"]:  # the same thing tomorrow has the same key, and a worse one has another: who ignores it now will hear about that
            r["key"] = "%s:%s:%s" % (r["code"], r["state"], home.who(r["about"][0])) + (":%d" % len(r["about"]) if r["kind"] in ("many", "together") else "")
    d = devices(home, {home.who(e) for r in found if r["code"] == "faults" for e in r["about"]})
    cards(home, x, d, found)
    week = life(home, x, d)
    known = [v for v in d.values() if not v["absent"]]
    return plain(dict(format=FORMAT, days=home.days, start=home.start, end=home.end, entities=len(home.entities), states=sum(len(home.history(e)[0]) for e in home.entities), left_out=len(home.left_out),
                meter=home.entities[x.meter]["name"] if x.meter else None, meter_id=x.meter, every=x.every, tried=len(x.tried), links=len(x.links) + len(x.companions), checks=len(CHECKS), findings=found, issues=issues(home, d, found), devices=d,
                seen=sum(v["seen"] for v in known), known=len(known), week=sum(v["days"] <= 7 for v in known), advice=advice(home, x, d), life=week))


def issues(h, d, found):
    """One for each thing to look at, the worst first: what several checks say about the same device is one story."""
    r = {}
    for i, q in enumerate(found):
        if q["state"] in ("fault", "warning"):
            k = h.who(q["about"][0])
            r.setdefault("the line" if q["code"] in THE_LINE else k, []).append(i)
    return [dict(state=found[v[0]]["state"], device=k if k in d else None, findings=v) for k, v in r.items()]


def cards(h, x, d, found):
    """State, witnesses and days to notice of every device."""
    for v in d.values():
        v.update(witnesses=[], findings=[], days=float("inf"), seen=False, shared=False, dead=False, wait=None, absent=all(h.alive(e) < 0.02 for e in v["entities"]), used=used(h, v))

    def testify(e, other, q, role, **more):
        v = d.get(h.who(e))
        if v is None:
            return
        broken, days = q.get("broken"), q.get("days", float("inf"))
        v["witnesses"].append(dict(role=role, id=h.who(other), name=h.name(other), entity=e, by=other, days=days, broken=bool(broken), when=broken["when"] if broken else None, **more))
        if role == "shared" and not broken:
            v["shared"] = True
        elif not broken:
            v["seen"], v["days"] = True, min(v["days"], days)
        elif role in ("seen", "sees", "shared"):
            v["dead"] = True

    own = {(q["fact"]["entity"], q["witness"]) for q in x.links if q["how"] != "people" and len(q["fact"]["members"]) == 1}
    for q in x.links:
        f = q["fact"]
        more = dict({k: q[k] for k in ("n", "hit", "chance", "value", "low", "high", "how")}, what=f["value"], light=q["witness"] in x.light, group=len(f["members"]))
        if q["how"] == "people":
            testify(q["witness"], f["entity"], q, "sees", **more)
            if not f["commanded"]:
                testify(f["entity"], q["witness"], q, "seen_people", **more)
            elif f["domain"] == "lock" and h.entities[q["witness"]].get("class") in DOORS:  # somebody nearby proves nothing, a door that opens does
                testify(f["entity"], q["witness"], q, "opens", **more)
        else:
            for e in f["members"]:  # moved always together with others: the witness cannot tell which of them it is
                if len(f["members"]) == 1 or (e, q["witness"]) not in own:
                    testify(e, q["witness"], q, "seen" if len(f["members"]) == 1 else "shared", **more, others=[h.name(o) for o in f["members"] if h.who(o) != h.who(e)])
            testify(q["witness"], f["entity"], q, "feels", **more)
    for q in x.companions:
        for a, b in (p for p in ((q["a"], q["b"]), (q["b"], q["a"])) if not p[0].startswith("climate.")):  # that a thermostat measures well does not prove that it heats
            testify(a, b, {}, "follows", n=q["n"], hit=abs(q["r"]), chance=0.0, value=q["r"], low=0.0, high=0.0, how="follows", what="", light=False, group=1)
    for i, r in enumerate(found):
        for k in ({h.who(e) for e in r["about"]} & set(d)) if r["code"] not in THE_LINE else ():
            d[k]["findings"].append(i)
            if r["code"] in ("blind", "never_seen", "absent", "stuck_relay", "stopped", "gone") and r["state"] in ("fault", "warning") or r["code"] == "silent" and r["kind"]:
                d[k]["dead"] = True  # it does not work, and now you know
            if r["code"] == "silent" and r["state"] in ("ok", "note") or r["code"] == "stopped" and r["state"] == "ok":
                d[k]["days"] = min(d[k]["days"], r["values"]["limit"] / 24)  # if it stops, its silence gives it away
            if r["code"] in ("neighbours", "heating", "storage", "stuck_relay") and r["state"] == "ok" and r["by"]:
                by = next((e for e in r["by"] if h.who(e) != k), r["by"][0])
                testify(r["about"][0] if h.who(r["about"][0]) == k else r["about"][-1], by, {}, r["code"], n=r["values"].get("n", 0), hit=0.0, chance=0.0, value=r["values"].get("gap", 0.0), low=0.0, high=0.0, how=r["code"], what="", light=False, group=1)
    for q in x.pending:  # clues: some more events are needed
        for e in q["fact"]["members"]:
            v = d.get(h.who(e))
            if v and q["how"] != "people" and not v["seen"] and q["witness"] in x.meters + x.light:
                v["wait"] = min(v["wait"] or 1e9, q["wait"])
    for v in d.values():
        v["witnesses"].sort(key=lambda q: (q["broken"], q["role"] == "shared", q["days"]))
        worst = min((ORDER[found[i]["state"]] for i in v["findings"]), default=3)
        v["proof"] = "absent" if v["absent"] else "seen" if v["seen"] else "soon" if v["wait"] or v["shared"] else "unseen" if v["used"] is None or v["used"] * h.days >= 5 else "idle"
        v["state"] = "fault" if worst == 0 else "warning" if worst == 1 else v["proof"]


def used(h, v):
    """How many times a day a device is commanded (None if it is not that kind of thing): without use there is nothing to observe."""
    if v["kind"] in ("air", "lux", "meter", "eye", "appliance"):
        return None
    n = []
    for e in v["entities"]:
        if e.split(".")[0] in COMMANDS + ("vacuum", "media_player") and not h.entities[e].get("category") and h.watched(e) > 0:
            s = h.periods(e, 1 if e.startswith("climate.") else 0)[2]
            s = s[~np.isin(s, DEAD)]
            moves = np.isin(s, ("opening", "closing")).sum() if np.isin(s, ("opening", "closing")).any() else np.sum(s[1:] != s[:-1])
            n.append(float(moves) / max(h.watched(e), 1))
    return max(n) if n else None


def uses(h, v):
    """The moments when a device was switched on or began to move."""
    t = []
    for e in v["entities"]:
        if e.split(".")[0] in COMMANDS and not h.entities[e].get("category"):
            a, _, s = h.periods(e, 1 if e.startswith("climate.") else 0)
            t.append(a[1:][~np.isin(s[1:], DEAD + ("off", "idle", "closed", "open", "locked")) & ~np.isin(s[:-1], DEAD)])
    return np.sort(np.concatenate(t)) if t else np.zeros(0)


def advice(h, x, d):
    """Which sensor to add, and how much sooner you would know about the devices that today nobody sees, or sees badly."""
    weak = [v for v in d.values() if v["proof"] not in ("absent", "idle") and v["state"] != "fault" and v["days"] > 7]
    lit, areas, r = {h.entities[e].get("area") for e in x.light}, {}, []
    if not x.meter:
        r.append(dict(what="meter", area=None, for_=[v for v in weak if v["kind"] in ("light", "switch", "cover", "climate", "appliance")], hit=0.8, chance=0.15))
    for v in weak:
        if v["kind"] == "light" and v["area"] and v["area"] not in lit:
            areas.setdefault(v["area"], []).append(v)
    r += [dict(what="light", area=a, for_=v, hit=0.95, chance=0.05) for a, v in areas.items()]
    out = []
    for q in r:
        gain = [(v, then) for v in q["for_"] for then in [days_to_notice(q["hit"], q["chance"], uses(h, v), h.start, h.end)] if then <= 31 and then < v["days"] / 2]  # or it is not worth buying
        if gain:
            out.append(dict(what=q["what"], area=q["area"], ids=[v["id"] for v, _ in gain], devices=[v["name"] for v, _ in gain], today=[v["days"] for v, _ in gain], then=[t for _, t in gain], n=len(gain)))
    return sorted(out, key=lambda q: (-q["n"], min(q["then"])))


def plain(o):
    """Without the types of numpy: ready to become JSON."""
    if isinstance(o, dict):
        return {str(k): plain(v) for k, v in o.items()}
    if isinstance(o, (list, tuple, set)):
        return [plain(v) for v in o]
    if isinstance(o, np.ndarray):
        return [plain(v) for v in o.tolist()]
    if isinstance(o, (bool, np.bool_)):
        return bool(o)
    if isinstance(o, (float, np.floating)):
        return round(float(o), 4) if np.isfinite(o) else None
    return int(o) if isinstance(o, np.integer) else o
