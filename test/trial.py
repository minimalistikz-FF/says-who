"""Says Who on trial: how many hidden faults it finds in homes it has never seen, how soon, and how many it makes up in healthy ones.

    python test/trial.py                                everything, about ten minutes
    python test/trial.py healthy --homes 100            only one part: healthy, faulty, nights, promise or strangers, with so many homes
    python test/trial.py --from 500000                  other homes: the thresholds must hold in homes nobody has looked at
    python test/trial.py healthy --days 10              the history that Home Assistant keeps if you never touched it (healthy and faulty only)
"""
import argparse
import json
import os
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

for v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[v] = "1"  # one thread for each process, or they steal the processor from each other

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "custom_components/says_who"), str(ROOT / "test")]
from engine import checks, diagnose, links  # noqa: E402
from engine.house import House  # noqa: E402
from fake_house import DAY, FAULTS, FakeHouse  # noqa: E402

# which checks may answer for each hidden fault
ANSWERS = {"light_dies": {"broken_link"}, "light_dead": {"never_seen"}, "light_sometimes": {"broken_link"}, "cover_dies": {"broken_link"}, "cover_dead": {"never_seen"}, "pump_dies": {"broken_link", "heating"}, "eye_dies": {"broken_link"},
           "eye_dead": {"blind"}, "air_stops": {"silent"}, "relay_welds": {"stuck_relay"}, "plug_lies": {"meters"}, "estimate_lies": {"meters"}, "line_weak": {"line"}, "machine_trips": {"faults"}, "wrong_room": {"wrong_room"},
           "fridge_stops": {"stopped"}, "fridge_runs": {"stopped"}, "water_leaks": {"water"}, "goes_away": {"gone"}}
NEED_A_WITNESS = {"light_dies", "light_dead", "light_sometimes", "cover_dies", "cover_dead", "pump_dies", "eye_dies"}


def home(job, days=None):
    """One home: what was hidden, what was found, what was made up."""
    seed, faults, news = job
    f = FakeHouse(seed, faults, days, meter=True if set(faults) & {"line_weak", "machine_trips", "plug_lies", "cover_dead", "estimate_lies"} else None, news=news)
    h, t = f.house(), time.time()
    x = checks.Case(h)
    d = diagnose.diagnose(h, case=x)
    out = dict(seed=seed, news=list(news), seconds=time.time() - t, devices=len(d["devices"]), seen=d["seen"] / max(d["known"], 1), errors=[r["values"]["error"] for r in d["findings"] if r["state"] == "error"], meter=f.with_meter,
               right_meter=d["meter_id"] in f.meters if f.with_meter else d["meter_id"] is None, phases=f.phases if f.with_meter else 0, faults=[], invented=[], tried=d["tried"], links=d["links"])
    out["wrong_links"], out["judged"], out["watts"] = truth_of_links(f, d)
    guilty = set()
    for v in f.truth:
        if v["entity"] is None:
            continue
        who = h.who(v["entity"])
        guilty.add(who)
        card = d["devices"].get(who, {})
        mine = [r for r in d["findings"] if r["code"] in ANSWERS[v["code"]] and r["state"] in ("fault", "warning", "note") and who in {h.who(e) for e in r["about"]}]
        first = mine[0] if mine else None
        witness = compared(x, v["entity"]) if v["code"] in ("light_dead", "cover_dead") else any(w["role"] in ("seen", "sees") for w in card.get("witnesses", []))
        out["faults"].append(dict(code=v["code"], found=bool(mine), red=any(r["state"] == "fault" for r in mine), note=bool(mine) and all(r["state"] == "note" for r in mine), witness=witness,
                                  off=(first["values"]["when"] - v["when"]) / DAY if first and first["code"] == "broken_link" else None,
                                  cause=first["by"][:1] in ([v.get("cause")], [f.meter]) if first and v["code"] == "machine_trips" else None, lit=v.get("lit")))  # the heavy load lowers the voltage: both are true
    for r in d["findings"]:
        if r["state"] in ("fault", "warning") and f.smaller in r["about"]:
            out["bulbs"] = r["state"]  # a lamp of 10 W that becomes one of 3 leaves no trace on the main meter: nobody can tell it from a dead one
        elif r["state"] in ("fault", "warning") and not {h.who(e) for e in r["about"] + r["by"]} & guilty:
            out["invented"].append((r["code"], r["state"], r["kind"], seed, r["names"][:2], {a: round(b, 2) if isinstance(b, float) else b for a, b in r["values"].items()}))
    return out


def compared(x, e):
    """Is there somebody who could tell that a device never worked: who watched it often enough, and sees others of its kind in the same way."""
    h = x.home
    for q in x.tried:
        if q["fact"]["members"] == [e] and q["how"] in ("step", "level") and q["n"] >= 10 and (not e.startswith("light.") or h.entities[q["witness"]].get("area") == h.entities[e]["area"]):
            for p in x.links:
                if p["witness"] == q["witness"] and p["how"] == q["how"] and p["fact"]["domain"] == q["fact"]["domain"] and p["fact"]["members"] != [e] and len(p["fact"]["members"]) == 1:
                    if not e.startswith("light.") or h.entities[p["fact"]["entity"]].get("area") == h.entities[e]["area"]:
                        return True
    return False


def truth_of_links(f, d):
    """The witnesses that the physics of the invented home rules out: a lamp seen by the light sensor of another room, a lamp felt by the plug of the computer, a dead device
    that is "seen", a motion sensor that vouches for something in another room, or for a machine. And the watts given to each device against the real ones."""
    entity, bad, judged, watts = {e["id"]: e for e in f.entities}, [], 0, []
    for v in d["devices"].values():
        for w in v["witnesses"]:
            a, b, true = entity[w["entity"]], entity[w["by"]], f.effect.get(w["entity"])
            if w["role"] in ("sees", "seen_people"):
                judged += 1
                if a["area"] != b["area"] or w["role"] == "seen_people" and v["kind"] != "eye":
                    bad.append((w["role"], v["name"], a["area"], w["name"], b["area"], round(w["hit"], 2), round(w["chance"], 2)))
            elif w["role"] == "seen" and true is not None and w["how"] != "mirror":
                judged += 1
                if b["class"] == "illuminance":
                    wrong = true["kind"] != "light" or f.rooms.index(b["area"]) != true["room"] or true["watts"] == 0
                else:
                    wrong = true["watts"] == 0 or not f.with_meter or w["by"] not in [f.meters[k] for k in true["lines"]]
                    if w["group"] == 1 and true["kind"] in ("light", "cover", "plug") and true["watts"] and not wrong:
                        watts.append(w["value"] / true["watts"])
                if wrong:
                    bad.append((w["role"], v["name"], a["area"], w["name"], b["area"], round(w["hit"], 2), round(w["chance"], 2)))
    return bad, judged, watts


def night_after_night(job, keeps=10):
    """One home looked at every night, with what Home Assistant still remembered on that night and the diagnosis of the night before: when an alarm comes, whether it stays, when it goes away."""
    seed, faults, news = job
    f = FakeHouse(seed, faults, 50 if faults else 40, meter=True if faults else None, news=news, repaired=14)
    v, before, shown = next((v for v in f.truth if v["entity"]), None), None, set()
    out = dict(seed=seed, code=v and v["code"], nights=0, false=[], with_false=0, bulb=0, seconds=[], errors=[], when=v and v["when"], history=[])
    for night in np.arange(f.midnight + 3.7 * 3600 + keeps * DAY, f.t1, DAY):
        if faults and (v is None or night < v["when"] - DAY):
            continue
        h, t = f.house(night, keeps), time.time()
        before = diagnose.diagnose(h, before=before)
        out["seconds"].append(time.time() - t)
        out["errors"] += [r["values"]["error"] for r in before["findings"] if r["state"] == "error"]
        alarms = {r["key"]: r for r in before["findings"] if r["state"] in ("fault", "warning")}
        mine = {k for k, r in alarms.items() if v and h.who(v["entity"]) in {h.who(e) for e in r["about"] + r["by"]}}
        bulb = {k for k, r in alarms.items() if f.smaller in r["about"]}
        others = set(alarms) - mine - bulb
        out["false"] += [(alarms[k]["code"], alarms[k]["state"], alarms[k]["kind"], seed, round((night - f.t0) / DAY), alarms[k]["names"][:2]) for k in others - shown]
        out["nights"], out["with_false"], out["bulb"], shown = out["nights"] + 1, out["with_false"] + bool(others), out["bulb"] + bool(bulb), others
        if v:
            card = before["devices"].get(h.who(v["entity"]), {})
            out["history"].append((night, any(alarms[k]["code"] in ANSWERS[v["code"]] for k in mine), any(w["role"] in ("seen", "sees") and not w["broken"] for w in card.get("witnesses", [])) or v["code"] == "air_stops"))
    return out


def promise(seed):
    """Is the time to notice true? It is promised from the days before the fault, and measured after it."""
    code = ("light_dies", "eye_dies", "pump_dies", "cover_dies")[seed % 4]
    f = FakeHouse(seed, [code], days=28, meter=True)
    if not f.truth or f.truth[0]["entity"] is None:
        return None
    v, out = f.truth[0], []
    for q in checks.Case(f.house()).links:
        mine = q["witness"] == v["entity"] if code == "eye_dies" else [v["entity"]] == q["fact"]["members"] and q["how"] != "people"
        n = int(np.sum(q["times"] < v["when"]))
        if mine and n >= 8:
            days = links.days_to_notice(float(np.mean(q["hits"][:n])), q["chance"], q["times"][:n], f.t0, v["when"], q["sure"])
            took = None
            for k in range(n + 3, len(q["hits"]) + 1):  # as if it looked again just before the next try
                i = links.break_point(q["hits"][:k], q["chance"], q["times"][:k], np.r_[q["times"], f.t1][k], sure=q["sure"])
                if i is not None:
                    took = (max(q["times"][k - 1], q["times"][i] + DAY) - v["when"]) / DAY
                    break
            out.append(dict(code=code, promised=days, took=took, left=(f.t1 - v["when"]) / DAY))
    return min(out, key=lambda q: q["promised"]) if out else None


def building(job):
    """Many homes in one, like the flats of a building. Whoever vouches for a device of another flat is wrong, and nobody can doubt it."""
    first, n = job
    entities, series = [], {}
    for k in range(n):
        f = FakeHouse(first + k, days=21, now=1.8e9)
        for e in f.entities:
            if len(f.series[e["id"]][0]):
                entities.append(dict(e, id=e["id"].replace(".", ".%d_" % k, 1), device="%d %s" % (k, e["device"]), area=e["area"] and "%d %s" % (k, e["area"])))
                series[entities[-1]["id"]] = f.series[e["id"]]
    h, t = House(entities, series), time.time()
    x = checks.Case(h)
    d = diagnose.diagnose(h, case=x)
    kept = [(q["how"], q["fact"]["entity"], q["witness"]) for q in x.links] + [("follows", q["a"], q["b"]) for q in x.companions]
    flat = [[e.split(".")[1].split("_")[0] for e in q[1:]] for q in kept]
    return dict(first=first, seconds=time.time() - t, devices=len(d["devices"]), tried=d["tried"], links=len(kept), errors=[r["values"]["error"] for r in d["findings"] if r["state"] == "error"],
                wrong=[q for q, (a, b) in zip(kept, flat) if a != b], alarms=[(r["code"], r["kind"], r["names"][:2]) for r in d["findings"] if r["state"] in ("fault", "warning")])


def spread(function, jobs):
    with ProcessPoolExecutor(min(6, os.cpu_count() or 1)) as p:
        return list(p.map(function, jobs, chunksize=2 if len(jobs) > 20 else 1))


def links_line(r):
    wrong = [w for q in r for w in q["wrong_links"]]
    print("  witnesses that physics rules out: %d of %d (%d pairs tried)" % (len(wrong), sum(q["judged"] for q in r), sum(q["tried"] for q in r)), Counter(w[0] for w in wrong).most_common())
    for w in wrong[:: max(1, len(wrong) // 6)][:6]:
        print("     ", w)
    w = np.array([x for q in r for x in q["watts"]])
    print("  watts of the %d devices felt by the meter: median %.2f of the real ones, %.0f%% within 20%%, %.0f%% off by more than twice" % (len(w), np.median(w), 100 * np.mean(np.abs(w - 1) < 0.2), 100 * np.mean((w > 2) | (w < 0.5))))


def healthy(n, first, days=None):
    r = spread(partial(home, days=days), [(first + i, (), ((), ("new_load",), ("smaller_bulb",), ("dimmed",), ("one_boiler",))[i % 5]) for i in range(n)])
    fake = [f for q in r for f in q["invented"]]
    met = [q for q in r if q["meter"]]
    print("HEALTHY HOMES: %d, %d devices each (median), %.1f s for a diagnosis. In a fifth of them a noisy load arrives, in a fifth a lamp gets a smaller bulb, in a fifth they begin to dim one, a fifth has four thermostats and one boiler" % (n, np.median([q["devices"] for q in r]), np.median([q["seconds"] for q in r])))
    print("  false alarms: %d in %d homes" % (len(fake), sum(bool(q["invented"]) for q in r)), Counter(f[:3] for f in fake).most_common(6))
    print("  lamps to look at because their new bulb is too small to be felt: %d of %d, and %d called not working" % (sum("bulbs" in q for q in r), sum("smaller_bulb" in q["news"] for q in r), sum(q.get("bulbs") == "fault" for q in r)))
    for f in fake[:5]:
        print("     ", f)
    print("  main meter found: %d of %d; no meter made up where there is none: %d of %d" % (sum(q["right_meter"] for q in met), len(met), sum(q["right_meter"] for q in r if not q["meter"]), n - len(met)))
    links_line(r)
    print("  devices seen working: %.0f%% with a main meter, %.0f%% with three phases and no total, %.0f%% without a meter (median)" % tuple(100 * np.median([q["seen"] for q in r if q["phases"] == m] or [0]) for m in (1, 3, 0)))
    return r


def faulty(n, first, days=None):
    r = spread(partial(home, days=days), [(first + 10000 + i, (FAULTS[i % len(FAULTS)],), ()) for i in range(n)])
    per = defaultdict(list)
    for q in r:
        for v in q["faults"]:
            per[v["code"]].append(v)
    print("HOMES WITH A HIDDEN FAULT: %d" % n)
    for k in FAULTS:
        v = per[k]
        if v:
            could = [q for q in v if k not in NEED_A_WITNESS or q["witness"]]
            off = [abs(q["off"]) for q in v if q["off"] is not None]
            print("  %-15s hidden %2d, found %2d (%2d called not working, %2d only good to know); of the %2d that had a witness %3.0f%%%s%s" % (k, len(v), sum(q["found"] for q in v), sum(q["red"] for q in v), sum(q["note"] for q in v), len(could), 100 * np.mean([q["found"] for q in could]) if could else 0,
                  "; date off by %.1f days" % np.median(off) if off else "", "; right cause %d of %d" % (sum(bool(q["cause"]) for q in v), sum(q["found"] for q in v)) if k == "machine_trips" else ""))
    other = [f for q in r for f in q["invented"]]
    print("  alarms about healthy devices: %d" % len(other), Counter(f[:3] for f in other).most_common(6))
    for f in other[:5]:
        print("     ", f)
    links_line(r)
    return r


def nights(n, first):
    news = ((), ("new_load",), ("smaller_bulb",), ("dimmed",), ("one_boiler",))
    r = spread(night_after_night, [(first + 40000 + i, (), news[i % 5]) for i in range(n)])
    all_nights, fake = sum(q["nights"] for q in r), [a for q in r for a in q["false"]]
    print("NIGHT AFTER NIGHT, with the ten days that Home Assistant remembers: %d healthy homes, %d nights, %.1f s for a diagnosis (median)" % (n, all_nights, np.median([s for q in r for s in q["seconds"]])))
    print("  new false alarms: %d, one every %s of a home; a false alarm on the page in %.1f%% of the nights" % (len(fake), "%.1f years" % (all_nights / 365 / len(fake)) if fake else "more than %.1f years" % (all_nights / 365), 100 * sum(q["with_false"] for q in r) / all_nights), Counter(a[:3] for a in fake).most_common(6))
    for a in fake[:8]:
        print("     ", a)
    codes, bad = ("light_dies", "eye_dies", "cover_dies", "pump_dies", "air_stops"), []
    s = [q for q in spread(night_after_night, [(first + 50000 + i, (codes[i % len(codes)],), ()) for i in range(n)]) if q["code"] and q["history"]]
    print("  %d homes where something breaks and is repaired two weeks later:" % len(s))
    for k in codes:
        v = [q for q in s if q["code"] == k and q["history"][0][2]]  # the night before it broke there was a witness
        came, kept, went = [], [], []
        for q in v:
            t, on = np.array([p[0] for p in q["history"]]), np.array([p[1] for p in q["history"]])
            back = q["when"] + 14 * DAY
            if on[(t > q["when"]) & (t < back)].any():
                first_night = t[(t > q["when"]) & on][0]
                came.append((first_night - q["when"]) / DAY)
                kept.append(np.mean(on[(t >= first_night) & (t < back)]))
                off = t[(t > back) & ~on]
                went.append((off[0] - back) / DAY if len(off) else np.inf)
        if v:
            print("    %-11s %2d with a witness, found %2d%s" % (k, len(v), len(came), "; %.1f days later (median), on the page in %.0f%% of the nights until it was repaired, gone %.1f days after that (median), still there at the end in %d" % (
                np.median(came), 100 * np.mean(kept), np.median(went), np.sum(~np.isfinite(went))) if came else ""))
        bad += [a for q in s if q["code"] == k for a in q["false"]]
    print("    alarms about healthy devices: %d" % len(bad), Counter(a[:3] for a in bad).most_common(6))
    for a in bad[:8]:
        print("     ", a)
    return r + s


def strangers(n, first):
    r = spread(building, [(first + 30000 + i, min(10, n - i)) for i in range(0, n, 10)])
    print("HOMES JOINED TOGETHER: %d buildings of 10 homes, %d devices each (median), %.0f s for a diagnosis" % (len(r), np.median([q["devices"] for q in r]), np.median([q["seconds"] for q in r])))
    wrong = [w for q in r for w in q["wrong"]]
    print("  witnesses from another home: %d of %d (%d pairs tried)" % (len(wrong), sum(q["links"] for q in r), sum(q["tried"] for q in r)), Counter(w[0] for w in wrong).most_common())
    for w in wrong[:5]:
        print("     ", w)
    print("  false alarms: %d" % sum(len(q["alarms"]) for q in r), Counter(a[:2] for q in r for a in q["alarms"]).most_common(6))
    return r


def promises(n, first):
    r = [q for q in spread(promise, range(first + 20000, first + 20000 + n)) if q]
    print("DAYS TO NOTICE, promised and then measured, %d homes" % n)
    for k in ("light_dies", "eye_dies", "pump_dies", "cover_dies"):
        v = [q for q in r if q["code"] == k and q["promised"] < 0.7 * q["left"]]
        s = [q for q in v if q["took"] is not None]
        if s:
            print("  %-12s %2d homes, noticed %2d; promised %.1f days, it took %.1f (medians); took/promised %.2f, 8 times out of 10 between %.2f and %.2f" % (
                k, len(v), len(s), np.median([q["promised"] for q in s]), np.median([q["took"] for q in s]), *np.percentile([q["took"] / q["promised"] for q in s], [50, 10, 90])))
    return r


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    t, out, parts = time.time(), {}, {"healthy": healthy, "faulty": faulty, "nights": nights, "promise": promises, "strangers": strangers}
    p = argparse.ArgumentParser()
    p.add_argument("part", nargs="?", choices=parts)
    p.add_argument("--homes", type=int, default=130)
    p.add_argument("--from", type=int, default=100000, dest="first", metavar="NUMBER")
    p.add_argument("--days", type=int, help="days of history of each home, instead of 14 to 28")
    p.add_argument("--json")
    a = p.parse_args()
    for name, part in parts.items():
        if a.part in (None, name):
            out[name] = part(a.homes, a.first, *([a.days] if name in ("healthy", "faulty") else []))
    bad = [e for part in ("healthy", "faulty", "nights", "strangers") for q in out.get(part, []) for e in q["errors"]]
    print("checks that crashed: %d" % len(bad), Counter(e.strip().splitlines()[-1] for e in bad).most_common(3), "| %.0f s" % (time.time() - t))
    if a.json:
        Path(a.json).write_text(json.dumps(diagnose.plain(out), ensure_ascii=False), encoding="utf-8")
    sys.exit(bool(bad))
