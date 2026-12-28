"""Runs the checks and gives each device its card: who saw it work, how many days would pass before knowing that it silently broke and,
if nobody can testify, which sensor would."""
import time
import traceback

import numpy as np

from .checks import CHECKS, COMMANDS, HOUR, MEASURES, Case, while_off
from .house import DAY, DEAD
from .kinds import DOORS, PEOPLE, kind
from .life import life
from .links import days_to_notice, healed
from .memory import learned

FORMAT = 2  # of the answer: an integration that finds an older one among its files asks again
ORDER = {"fault": 0, "warning": 1, "note": 2, "ok": 3, "error": 4}
THE_LINE = {"line", "voltage"}  # they judge the electric line, not the sensor that measures it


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


def diagnose(home, log=None, case=None, before=None):
    """The whole job: from a House to a dictionary with findings, devices and advice, ready to become JSON (None stands for never). `before`: the diagnosis of yesterday, with its memory."""
    t, before = time.time(), before or {}
    x = case or Case(home, before.get("memory"))
    for r in before.get("findings", ()):
        x.before.setdefault(r["code"], set()).update({home.who(e) for e in r["about"] if e in home.entities} if r["state"] in ("fault", "warning") else ())
    if log:
        log("  links          %.1f s" % (time.time() - t))
    found, order = [], [c for c, _ in CHECKS]
    for code, f in CHECKS:
        t = time.time()
        try:
            for r in f(x) or ():
                found.append(dict(r, code=code, who=home.who(r["about"][0]), names=list(dict.fromkeys(home.name(e) for e in r["about"])), area=home.entities[r["about"][0]].get("area"),
                                  by_names=list(dict.fromkeys(home.name(e) for e in r["by"]))))
        except Exception:  # a check that trips over a strange home must not stop the others
            found.append(dict(code=code, state="error", who=None, about=[], by=[], values={"error": traceback.format_exc(limit=3)}, names=[], area=None, by_names=[], chart=None, kind=None))
        if log and time.time() - t > 0.05:
            log("  %-14s %.1f s" % (code, time.time() - t))
    found += remembered(home, x, found, before)
    welded = {r["who"] for r in found if r["code"] == "stuck_relay" and r["state"] == "fault"}  # its current flows all the time: that nobody feels it start any more is the same news
    found = [r for r in found if r["code"] != "broken_link" or r["who"] not in welded]
    found.sort(key=lambda r: (ORDER[r["state"]], order.index(r["code"])))
    for r in found:
        if r["about"]:  # the same thing tomorrow has the same key, and a worse one has another: who ignores it now will hear about that
            r["key"] = "%s:%s:%s" % (r["code"], r["state"], r["who"]) + (":%d" % len(r["about"]) if r["kind"] in ("many", "together") else "")
    d = devices(home, {r["who"] for r in found if r["code"] == "faults"})
    cards(home, x, d, found)
    week = life(home, x, d)
    known = [v for v in d.values() if not v["absent"]]
    return plain(dict(format=FORMAT, days=home.days, start=home.start, end=home.end, entities=len(home.entities), states=sum(len(home.history(e)[0]) for e in home.entities), left_out=len(home.left_out),
                meter=home.entities[x.meter]["name"] if x.meter else None, meter_id=x.meter, every=x.every, tried=len(x.tried), links=len(x.links) + len(x.companions), checks=len(CHECKS), findings=found, issues=issues(d, found), devices=d,
                seen=sum(v["seen"] for v in known), known=len(known), week=sum(v["days"] <= 7 for v in known), advice=advice(home, x, d), life=week, memory=learned(home, x)))


def remembered(h, x, found, before):
    """Home Assistant forgets after ten days, and a lamp that died two weeks ago is still dead. What was found yesterday, and today cannot be judged any more, stays until there is good news."""
    end, now, out = before.get("end", h.end), {(r["code"], r["who"]) for r in found}, []
    for r in before.get("findings", ()):
        if r["code"] == "gone":  # some of those that went away together may be back
            about = [e for e in r["about"] if e in h.entities and len(h.history(e)[0]) and h.periods(e)[2][-1] == "unavailable"]
            r = dict(r, about=about, names=[h.name(e) for e in about], who=h.who(about[0]) if about else None, kind="together" if len(about) > 1 else None, values=dict(r["values"], n=len(about)))
        if (r["state"] in ("fault", "warning") and r["code"] in GOOD_NEWS and r["about"] and (r["code"], r["who"]) not in now and all((e in h.entities or e in h.registry) and e not in h.left_out for e in r["about"])
                and not GOOD_NEWS[r["code"]](h, x, r, end - HOUR * (r["values"].get("hours") or 0))):
            out.append(dict(r, kept=True, values={k: v + (h.end - end) / {"days": DAY, "hours": HOUR}[k] if k in ("days", "hours") and v else v for k, v in r["values"].items()}))
    return out


def noticed_again(h, x, r, _):
    """Does anything notice the device again, as it did before?"""
    v = r["values"]
    if r["kind"] == "eye":
        return sum(np.sum((h.periods(e)[2] == "on") & (h.periods(e)[0] > v["when"] + 60)) for e in r["about"] if e in h.entities) >= 3
    fine = [q for q in x.links if not q["broken"] and q["hit"] > (v["before"] + v["after"]) / 200]
    if r["kind"] == "common":
        return any(q["witness"] == r["about"][0] and q["fact"]["entity"] in r["by"] for q in fine)
    if any(h.who(q["witness"]) == r["who"] or q["how"] != "people" and h.who(q["fact"]["entity"]) == r["who"] for q in fine):
        return True
    for q in x.tried:
        if [q["fact"]["entity"], q["witness"]] == v["pair"] and q["how"] == v["how"] and "answers" in q:
            size, late = q["answers"] / v["size"], q["times"] > v["when"] + 60
            return healed((np.abs(size - 1) < 0.35 if q["how"] == "mirror" else size > 0.5)[late], q["times"][late], v["before"] / 100, max(v["chance"], v["after"]) / 100) is not None
    return False


def works(h, x, r, _):
    return any(q["how"] != "people" and not q["broken"] and h.who(q["fact"]["entity"]) == r["who"] for q in x.links)


def spoke(h, x, r, since):
    """After a silence, three messages. After the same value for days, another one."""
    return any(np.sum((h.changes(e) if r["kind"] == "stuck" else h.news(e)[0]) > since + 60) >= (1 if r["kind"] == "stuck" else 3) for e in r["about"] if len(h.history(e)[0]))


def turned(h, x, r, since):
    """It started again or, if it never stopped, it did."""
    return any(np.any(h.grid[k[(d < 0) == (r["kind"] == "runs")]] > since + 600) for k, d in (x.steps[e] for e in r["about"] if e in x.steps))


def no_longer_on(h, x, r, _):
    return any(h.periods(e)[2][-1] != "on" for e in r["about"] if len(h.history(e)[0]))


def noticed_somebody(h, x, r, since):
    return no_longer_on(h, x, r, since) if r["kind"] == "stuck" else any(np.any(h.periods(e)[2] == "on") for e in r["about"] if e in h.entities)


def cuts_again(h, x, r, _):
    w = while_off(h, r["about"][0], r["by"][0])[0] if {r["about"][0], r["by"][0]} <= set(h.entities) else ()
    return len(w) >= 3 and bool(np.all(w[-3:] < 5))


def moved_again(h, x, r, _):
    a, _, s = h.periods(r["values"]["still"]) if r["values"]["still"] in h.entities else ((), (), np.zeros(0, str))
    a, s = np.asarray(a)[~np.isin(s, DEAD)], s[~np.isin(s, DEAD)]
    return bool(np.any(a[1:][s[1:] != s[:-1]] > r["values"]["when"] + 60))


GOOD_NEWS = {"broken_link": noticed_again, "never_seen": works, "silent": spoke, "stopped": turned, "gone": lambda *_: False, "alarm": no_longer_on, "blind": noticed_somebody, "stuck_relay": cuts_again,
             "twins": moved_again}


def issues(d, found):
    """One for each thing to look at, the worst first: what several checks say about the same device is one story."""
    r = {}
    for i, q in enumerate(found):
        if q["state"] in ("fault", "warning"):
            r.setdefault("the line" if q["code"] in THE_LINE else q["who"], []).append(i)
    return [dict(state=found[v[0]]["state"], device=k if k in d else None, findings=v) for k, v in r.items()]


def cards(h, x, d, found):
    """State, witnesses and days to notice of every device."""
    for v in d.values():
        v.update(witnesses=[], findings=[], days=float("inf"), then="broke", seen=False, shared=False, dead=False, wait=None, weak=False, absent=all(h.alive(e) < 0.02 for e in v["entities"]), used=used(h, v))

    def sooner(v, days, then):
        """`then`: what would be known by that day. What another device would notice comes before what its own silence says."""
        rank = ("broke", "measures", "stops", "quiet").index
        if days < float("inf") and (v["days"] == float("inf") or (rank(then), days) < (rank(v["then"]), v["days"])):
            v["days"], v["then"] = days, then

    def testify(e, other, q, role, **more):
        v = d.get(h.who(e))
        if v is None:
            return
        broken, days = q.get("broken"), q.get("days", float("inf"))
        v["witnesses"].append(dict(role=role, id=h.who(other), name=h.name(other), entity=e, by=other, days=days, broken=bool(broken), when=broken["when"] if broken else None, **more))
        if role == "shared" and not broken:
            v["shared"] = True
        elif not broken:
            v["seen"] = True
            sooner(v, days, "measures" if more["how"] == "mirror" and role == "seen" else "broke")
        elif role in ("seen", "sees", "shared"):
            v["dead"] = True

    def eye(e):
        return d.get(h.who(e), {}).get("kind") == "eye"

    own = {(q["fact"]["entity"], q["witness"]) for q in x.links if q["how"] != "people" and len(q["fact"]["members"]) == 1}
    for q in x.links:
        f = q["fact"]
        more = dict({k: q[k] for k in ("n", "hit", "chance", "value", "low", "high", "how")}, what=f["value"], light=q["witness"] in x.light, group=len(f["members"]))
        if q["how"] == "people":  # who switched the lamp on was seen: the sensor is awake, and the lamp may still be dark
            door = h.entities[q["witness"]].get("class") in DOORS
            if eye(q["witness"]):
                testify(q["witness"], f["entity"], q, "sees", **more, door=door, person=f["cls"] in PEOPLE)
            if f["cls"] in DOORS and eye(f["entity"]) and not q["broken"]:  # it says that it opened, and somebody was there: true. But if it gets stuck, it will never say so again
                testify(f["entity"], q["witness"], {}, "seen_people", **more)
            elif f["domain"] == "lock" and door:
                testify(f["entity"], q["witness"], q, "opens", **more)
        else:
            for e in f["members"]:  # moved always together with others: the witness cannot tell which of them it is
                if len(f["members"]) == 1 or (e, q["witness"]) not in own:
                    testify(e, q["witness"], q, "seen" if len(f["members"]) == 1 else "shared", **more, others=[h.name(o) for o in f["members"] if h.who(o) != h.who(e)])
            testify(q["witness"], f["entity"], q, "feels", **more)
    for q in x.companions:
        for a, b in (p for p in ((q["a"], q["b"]), (q["b"], q["a"])) if not p[0].startswith("climate.")):  # that a thermostat measures well does not prove that it heats
            testify(a, b, {}, "follows", n=q["n"], hit=q["r"], chance=0.0, value=q["r"], low=0.0, high=0.0, how="follows", what="", light=False, group=1)
    for i, r in enumerate(found):
        for k in ({h.who(e) for e in r["about"] if e in h.entities} & set(d)) if r["code"] not in THE_LINE else ():
            d[k]["findings"].append(i)
            if r["code"] in ("blind", "never_seen", "absent", "stuck_relay", "stopped", "gone") and r["state"] in ("fault", "warning") or r["code"] == "silent" and r["kind"]:
                d[k]["dead"] = True  # it does not work, and now you know
            if r["code"] == "silent" and r["state"] in ("ok", "note") or r["code"] == "stopped" and r["state"] == "ok":
                sooner(d[k], r["values"]["limit"] / 24, "quiet" if r["code"] == "silent" else "stops")  # its own silence gives it away
            if r["code"] in ("neighbours", "heating", "storage", "stuck_relay") and r["state"] == "ok" and r["by"]:
                by = next((e for e in r["by"] if h.who(e) != k), r["by"][0])
                testify(r["about"][0] if h.who(r["about"][0]) == k else r["about"][-1], by, {}, r["code"], n=r["values"].get("n", 0), hit=r["values"].get("right", 0.0) / 100, chance=0.5, value=r["values"].get("gap", r["values"].get("back", 0.0)), low=0.0, high=0.0, how=r["code"], what="", light=False, group=1)
    for q in x.tried:
        if q["weak"] and q["how"] != "people" and h.who(q["fact"]["entity"]) in d:
            d[h.who(q["fact"]["entity"])]["weak"] = True
    for q in x.pending:  # clues: some more events are needed
        for e in q["fact"]["members"]:
            v = d.get(h.who(e))
            if v and q["how"] != "people" and not v["seen"] and q["witness"] in x.meters + x.light:
                v["wait"] = min(v["wait"] or 1e9, q["wait"])
    for v in d.values():
        v["witnesses"].sort(key=lambda q: (q["broken"], q["role"] == "shared", q["days"]))
        worst = min((ORDER[found[i]["state"]] for i in v["findings"]), default=3)
        v["proof"] = "absent" if v["absent"] else "seen" if v["seen"] else "soon" if v["wait"] or v["shared"] or v["weak"] else "unseen" if v["used"] is None or v["used"] * h.days >= 5 else "idle"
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
    if not x.meter and x.known.meter not in h.entities:  # it may be there, and not answer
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
