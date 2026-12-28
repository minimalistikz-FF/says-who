"""One home with everything wrong that trial.py does not hide, and its twin where the same devices are fine. Each check must speak in the first and keep quiet
in the second. Both are full of things that seem wrong and are not:

    python test/checks.py
"""
import contextlib
import gzip
import io
import json
import os
import re
import sqlite3
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from types import SimpleNamespace

for v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[v] = "1"  # one thread for each home, or they steal the processor from each other

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "custom_components/says_who"), str(ROOT / "test")]
from engine import checks, cli, diagnose, export, house, links, words  # noqa: E402
from fake_house import DAY, DEMO, FakeHouse  # noqa: E402
import trial  # noqa: E402

HOUR = 3600.0


def furnish(f, wrong):
    """Adds the devices. Returns what must be found: code of the check, state, kind, entity."""
    r, a, b, expected = f.r, f.t0, f.t1, []
    slow = np.arange(a, b, 1200.0)
    warm = 20 + np.sin((slow - a) / DAY * 2 * np.pi) + np.cumsum(r.normal(0, 0.05, len(slow)))

    def new(domain, room, name, t, s, **more):
        return f.new(domain, room, "", t, [str(x) for x in s], name=name, **more)

    def expect(code, state, entity, kind=None):
        expected.append((code, state, kind, entity))

    def pairs(times, lasting):
        """on at each time, off after a while."""
        return np.r_[a, np.c_[times, times + lasting].ravel()], ["off"] + ["on", "off"] * len(times)

    def draws(times, lasting, watts):
        """The main meter feels it: these devices work, their fault is another one."""
        k = np.ceil((times - t0) / f.every).astype(int)  # the first reading after the command
        for i, n in zip(k, np.broadcast_to(np.ceil(lasting / f.every), k.shape).astype(int)):
            power[i: i + n] += watts

    t, s = f.series[f.meter]  # the main meter speaks only when it changes: here one reading after the other
    t0, watch = t[0], np.arange(t[0], b, f.every)
    last = np.searchsorted(t, watch, side="right") - 1
    away, power = np.isin(s[last], ("unavailable", "unknown")), np.array([float(x) if x not in ("unavailable", "unknown") else 0.0 for x in s[last]])

    t = np.arange(a, b, 30.0)
    v = 230 + 3 * np.sin(t / 5000)
    v[(t > a + 5 * DAY) & (t < a + (6.5 if wrong else 5.02) * DAY)] -= 40  # half an hour is within the standard, a day and a half is not
    e, _ = new("sensor", "Attic", "Attic voltage", t, np.round(v, 1), cls="voltage", unit="V", kind="measurement")
    expect("voltage", "warning", e)

    e, _ = new("binary_sensor", "Bathroom", "Leak sensor", *((np.array([a, b - 5 * DAY]), ["off", "on"]) if wrong else pairs(np.array([a + 3 * DAY]), 900)), cls="moisture")
    expect("alarm", "warning", e)

    opened = np.arange(a + HOUR, b - HOUR, 6 * HOUR)
    e, _ = new("binary_sensor", "Attic", "Attic window", *((np.array([a, b - 2 * DAY]), ["off", "on"]) if wrong else pairs(opened, 600)), cls="window")
    expect("open_door", "warning", e)
    t, s = pairs(opened, 600)
    _, d = new("binary_sensor", "Kitchen", "Back door", t, s, cls="door")
    k = t < (b - 6 * DAY if wrong else b)
    e, _ = new("sensor", "Kitchen", "Back door", t[k], ["open" if x == "on" else "closed" for x, y in zip(s, k) if y], device=d)
    expect("twins", "warning", e)

    e, _ = new("light", "Workshop", "Old lamp", *(([a, a + 9 * DAY], ["unavailable"] * 2) if wrong else pairs(opened, 300)))
    draws(opened, 300, 0 if wrong else 60)
    expect("absent", "warning", e, "device")

    _, d = new("sensor", "Study", "Study air", slow, np.round(warm, 2), cls="temperature", unit="°C", kind="measurement")
    e, _ = new("sensor", "Study", "Study air", slow, ["unknown"] * len(slow) if wrong else np.round(450 + 20 * warm), cls="carbon_dioxide", unit="ppm", kind="measurement", device=d)
    expect("absent", "note", e)

    e, _ = new("sensor", "Study", "Study shelf", slow, np.round(warm + 4 * wrong + r.normal(0, 0.05, len(slow)), 2), cls="temperature", unit="°C", kind="measurement")
    expect("neighbours", "warning", e)

    e, _ = new("sensor", "Attic", "Attic remote", [a, b - DAY], [80, 8 if wrong else 79], cls="battery", unit="%", kind="measurement")
    expect("battery", "warning", e)
    _, d = new("sensor", None, "Somebody's phone", slow, np.round(55 - 45 * np.cos((slow - b) / DAY * 2 * np.pi)), cls="battery", unit="%", kind="measurement", platform="mobile_app")  # at 10% every night, and nobody must change it

    e, _ = new("binary_sensor", "Attic", "Attic bridge", *pairs(np.arange(a, b, 2 * HOUR if wrong else 5 * DAY) + 60, 90), cls="connectivity")
    f.series[e] = f.series[e][0], np.array(["on" if x == "off" else "off" for x in f.series[e][1]], object)
    expect("drops", "warning", e)

    t, s = [a], ["closed~0"]
    for i, day in enumerate(np.arange(a + 9 * HOUR, b - DAY, DAY)):
        run = 22 * (1.4 if wrong and i > f.days - 7 else 1) + r.normal(0, 0.2)
        t += [day, day + run, day + 9 * HOUR, day + 9 * HOUR + run]
        s += ["opening~0", "open~100", "closing~100", "closed~0"]
        draws(np.array([day, day + 9 * HOUR]), run, 150)
    e, _ = new("cover", "Attic", "Attic awning", t, s)
    expect("cover_run", "warning", e)

    # nobody can say that these two are broken: a plug with nothing in it any more, and an air conditioner that rests for the winter, off at the breaker
    used = np.arange(a + 3 * HOUR, b - HOUR, 5 * HOUR)
    e, _ = new("switch", "Attic", "Attic heater", *pairs(used, 900))
    draws(used[used < b - 7 * DAY] if wrong else used, 900, 800)
    expect("broken_link", "warning", e)
    cool = np.arange(a + HOUR, a + 9 * DAY, 9 * HOUR)
    t, s = np.r_[a, np.c_[cool, cool + 2 * HOUR].ravel()], ["off~off~20.0"] + ["cool~cooling~24.0", "off~off~23.0"] * len(cool)
    e, _ = new("climate", "Attic", "Attic conditioner", np.r_[t, b - 6 * DAY] if wrong else t, s + ["unavailable"] * wrong)
    draws(cool, 2 * HOUR, 700)
    expect("gone", "warning", e)

    # and these are fine, whatever they seem. A microwave that from some day on often defrosts: it draws less, and it works
    cook = np.arange(a + 1.4 * HOUR, b - HOUR, 7.3 * HOUR)
    new("switch", "Attic", "Attic microwave", *pairs(cook, 240))
    defrosts = (cook > a + 11 * DAY) & (r.random(len(cook)) < 0.6)
    draws(cook[~defrosts], 240, 1400)
    draws(cook[defrosts], 240, 420)
    # things that are never as warm as the room they are in
    new("sensor", "Study", "Aquarium", slow, np.round(26 + np.cumsum(r.normal(0, 0.04, len(slow))) * 0.2 + r.normal(0, 0.03, len(slow)), 2), cls="temperature", unit="°C", kind="measurement")
    new("sensor", "Study", "Wine cooler", slow, np.round(11 + 1.5 * np.sin(slow / 1500) + r.normal(0, 0.1, len(slow)), 1), cls="temperature", unit="°C", kind="measurement")
    # a fridge with two doors that have nothing to do with each other, and an entity for "the door" that has said "open" since it was born
    _, d = new("binary_sensor", "Kitchen", "Big fridge", *pairs(opened + 900, 20), cls="door")
    new("binary_sensor", "Kitchen", "Big fridge freezer", *pairs(opened[::3] + 1500, 20), cls="door", device=d)
    new("sensor", "Kitchen", "Big fridge", [a], ["open"], device=d)
    # a safe that nobody ever shook, and a store room where nobody goes
    new("binary_sensor", "Cellar", "Safe", [a], ["off"], cls="vibration")
    new("binary_sensor", "Store room", "Store room motion", [a], ["off"], cls="motion")
    # a curtain with a battery of its own, among blinds that all draw power from the meter
    day = np.arange(a + 8 * HOUR, b - DAY, DAY)
    _, d = new("cover", "Attic", "Attic curtain", np.r_[a, np.c_[day, day + 15, day + 10 * HOUR, day + 10 * HOUR + 15].ravel()], ["closed~0"] + ["opening~0", "open~100", "closing~100", "closed~0"] * len(day))
    new("sensor", "Attic", "Attic curtain", [a], [77], cls="battery", unit="%", kind="measurement", device=d)
    # a floor full of water, that is still getting colder when the call ends, and gives its warmth back later
    t, s = [a], ["heat~idle~20.0"]
    for x in np.arange(a + 2 * HOUR, b - 8 * HOUR, 9 * HOUR):
        t += [x, x + HOUR, x + 2 * HOUR, x + 4 * HOUR, x + 8 * HOUR]
        s += ["heat~heating~20.0", "heat~heating~19.9", "heat~idle~19.8", "heat~idle~20.4", "heat~idle~20.0"]
        draws(np.array([x]), 2 * HOUR, 80)
    new("climate", "Loft", "Loft floor", t, s)
    # an oven that is used every four days, and has nothing to say in between
    roast = np.concatenate([q + np.arange(0, 2 * HOUR, 120) for q in np.arange(a + 10 * HOUR, b - 3.6 * DAY, 4 * DAY)])
    new("sensor", None, "Oven", roast, np.round(20 + 160 * np.minimum(1, (roast - a - 10 * HOUR) % (4 * DAY) / HOUR) + r.normal(0, 1, len(roast)), 1), cls="temperature", unit="°C", kind="measurement")
    # voltages that are not those of the mains: solar panels, a battery, a car that charges twice a week
    sun = np.maximum(0, np.sin((slow - a) / DAY * 2 * np.pi))
    for name, v in (("Solar panels", np.where(sun > 0.05, 340 + 40 * sun, 0)), ("Battery bank", 52 + 2 * sun), ("Car charger", np.where((slow - a) % (3 * DAY) < 4 * HOUR, 228.0, 0))):
        new("sensor", None, name + " voltage", slow, np.round(v + r.normal(0, 0.3, len(slow)) * (v > 0), 1), cls="voltage", unit="V", kind="measurement")
    # words that are not faults: a washing machine without errors, a camera that does its job, a radio with songs about trouble
    wash = np.arange(a + 5 * HOUR, b - DAY, 2 * DAY)
    new("sensor", "Bathroom", "Washing machine error", np.r_[a, np.c_[wash, wash + 2 * HOUR].ravel()], ["unavailable"] + ["no_error", "unavailable"] * len(wash))
    _, d = new("camera", None, "Porch camera", [a], ["idle"])
    new("sensor", None, "Porch camera last event", opened, ["Motion alarm", "Person", "Vehicle"] * (len(opened) // 3) + ["Person"] * (len(opened) % 3), device=d)
    f.entities[-1]["domains"] = ["camera", "sensor"]
    new("sensor", None, "Radio song", slow, ["%s number %d" % (("Stuck with you", "Fault line", "Morning")[i % 3], i) for i in range(len(slow))])
    # soil that stays moist for days after every rain
    rain = np.arange(a + DAY, b, 6 * DAY)
    new("binary_sensor", None, "Flower bed", *(q[:-1] for q in pairs(rain, 4 * DAY)), cls="moisture")
    # a boiler that has been warm for a week, and a machine with a switch that was never meant to cut its power
    new("binary_sensor", None, "Boiler hot", [a, b - 7 * DAY], ["off", "on"], cls="heat")
    boost, always = np.arange(a + 4 * HOUR, b - HOUR, 11 * HOUR), np.arange(a, b, 60.0)
    _, d = new("switch", None, "Ventilation boost", *pairs(boost, 1200))
    new("sensor", None, "Ventilation boost", always, np.round(40 + r.normal(0, 0.5, len(always)), 1), cls="power", unit="W", kind="measurement", device=d)
    # a plug that writes nothing more once it is off, so that its last watts stay, and a floor that only keeps the room warm
    t, s = pairs(np.arange(a + 2 * HOUR, b - HOUR, 9 * HOUR), 1800)
    _, d = new("switch", "Cellar", "Cellar pump", t, s)
    new("sensor", "Cellar", "Cellar pump", t[1::2] + 2, np.round(60 + r.normal(0, 0.5, len(t[1::2])), 1), cls="power", unit="W", kind="measurement", device=d)
    draws(t[1::2], 1800, 60)
    calls = np.arange(a + HOUR, b - 6 * HOUR, 8 * HOUR)
    new("climate", "Cellar", "Cellar floor", np.r_[a, np.c_[calls, calls + 5 * HOUR].ravel()], ["heat~idle~20.0"] + ["heat~heating~20.0", "heat~idle~20.0"] * len(calls))
    draws(calls, 5 * HOUR, 80)

    t, s, T = [a], ["heat~idle~20.0"], 20.0
    for x in np.arange(a + 3 * HOUR, b - 6 * HOUR, 8 * HOUR):
        t += [x, x + HOUR, x + 3 * HOUR, x + 7 * HOUR]
        s += ["heat~heating~20.0", "heat~heating~%.1f" % (19.9 if wrong else 20.5), "heat~idle~%.1f" % (19.8 if wrong else 21.0), "heat~idle~20.0"]
        draws(np.array([x]), 3 * HOUR, 80)
    e, _ = new("climate", "Attic", "Attic thermostat", t, s)
    expect("heating", "warning", e)

    day = np.arange(a, b - DAY, DAY)
    t = np.concatenate([d + np.arange(0, 24 * HOUR, 900.0) for d in day])
    h = (t - a) % DAY / HOUR
    charge = np.where(h < 9, h / 9 * 80, np.where(h < 12, 80, np.maximum(0, 80 - (h - 12) / 12 * 80))) + 10
    into = np.floor((t - a) / DAY) * 8 + np.minimum(h / 9, 1) * 8
    out = (np.floor((t - a) / DAY) * 8 + np.clip((h - 12) / 12, 0, 1) * 8) * (0.6 if wrong else 0.93)
    e, _ = new("sensor", None, "Home battery", t, np.round(charge), cls="battery", unit="%", kind="measurement")
    i, _ = new("sensor", None, "Battery in", t, np.round(into, 2), cls="energy", unit="kWh", kind="total_increasing")
    o, _ = new("sensor", None, "Battery out", t, np.round(out, 2), cls="energy", unit="kWh", kind="total_increasing")
    f.energy["energy_sources"].append(dict(type="battery", stat_soc=e, stat_energy_to=i, stat_energy_from=o))
    expect("storage", "warning", e)

    v = np.round(500 + (slow - a) / DAY * 5, 2)
    if wrong:
        v[400:403] = 0
    e, _ = new("sensor", None, "Boiler energy", slow, v, cls="energy", unit="kWh", kind="total_increasing")
    f.energy["device_consumption"].append(dict(stat_consumption=e))
    expect("counter_reset", "warning", e, "energy")

    e, _ = new("automation", None, "Watering", [a, a + DAY], ["off", "off" if wrong else "on"])
    expect("automations_off", "note", e)

    done = np.arange(a, b - (6 * DAY if wrong else 9 * HOUR), DAY)
    e, _ = f.new("sensor", None, "", done, ["%s+00:00" % np.datetime64(int(x), "s") for x in done], cls="timestamp", platform="backup", name="Last successful backup")
    f.entities[-1]["id"], f.series["sensor.last_success"] = "sensor.last_success", f.series.pop(e)
    expect("backup", "warning", "sensor.last_success")

    seen = np.arange(a + HOUR, b - 4 * DAY, 5 * HOUR)
    t, s = pairs(seen, 200)
    e, _ = new("binary_sensor", "Workshop", "Workshop motion", t[:-1] if wrong else t, s[:-1] if wrong else s, cls="motion")
    expect("blind", "warning", e, "stuck")

    k = slow < b - (5 * DAY if wrong else 0)
    e, _ = new("sensor", None, "Greenhouse air", slow, np.round(np.where(k, warm - 3, warm[k][-1] - 3), 2), cls="temperature", unit="°C", kind="measurement")
    expect("silent", "warning", e, "stuck")

    k = (slow < a + 8 * DAY) | (slow > a + 8 * DAY + (30 * HOUR if wrong else 0))
    e, _ = new("sensor", None, "Cellar air", slow[k], np.round(warm[k] - 8, 2), cls="temperature", unit="°C", kind="measurement")
    expect("silent", "note", e)

    starts = np.arange(a + 600, b - (3 * DAY if wrong else 0) - 2400, 2400.0)
    e, _ = new("sensor", "Attic", "Pond pump", np.r_[a, np.c_[starts, starts + 700].ravel()][: -1 if wrong else None], ([0] + [65, 0] * len(starts))[: -1 if wrong else None], cls="power", unit="W", kind="measurement")
    draws(starts, 700, 65)
    if wrong:
        draws(starts[-1:] + 700, b - starts[-1] - 700, 65)
    expect("stopped", "warning", e, "runs")
    for v in f.truth:
        expect({"fridge_stops": "stopped", "water_leaks": "water", "goes_away": "gone"}[v["code"]], "warning" if v["code"] == "water_leaks" else "fault", v["entity"])
    f.series[f.meter] = watch, np.where(away, "unavailable", np.array(["%g" % x for x in power], object))
    return expected


def example():
    """The check that docs/checks.md teaches to write must work as it is written there."""
    page = (ROOT / "docs/checks.md").read_text(encoding="utf-8")
    code, sentences = (re.search("```%s\n(.*?)```" % k, page, re.S)[1] for k in ("python", "json"))
    exec(code, vars(checks))
    return json.loads("{%s}" % sentences)


def sworn():
    """Nobody swears to what is in another room, a motion sensor says nothing about a lamp, and what looks like a proof and is only a habit is not one."""
    wrong, judged, habits = [], 0, set()
    for seed in (31, 32, 33, 34):
        f = FakeHouse(seed, (), days=21, rich=seed % 2 == 0)
        d = diagnose.diagnose(f.house())
        bad, k, _ = trial.truth_of_links(f, d)
        wrong, judged, habits = wrong + bad, judged + k, habits | {e["name"].split(" power")[0] for e in f.entities}
    return not wrong and judged > 80 and {"Computer", "Television plug", "Backlight", "Fridge door door"} <= habits, (wrong, judged, len(habits))


def known_errors():
    """Five things that the trials taught. A plug that measures itself is taken away from the main meter to hear the others better, and must be there when it is its turn. One small plug that goes down
    by chance does not turn a meter upside down. A lamp that the phone switches on with the rest of the home does not prove that somebody is in its room. And who goes on every two minutes must be compared with when it is off, not with itself. And a microwave that
    defrosts for some days draws less than usual: nobody may say that it is felt no more than by chance."""
    f = FakeHouse(23, (), days=21, rich=True, language="en", meter=True)
    x = checks.Case(f.house())
    mine = [q for q in x.tried for y in x.taken[x.meter] if q["how"] == "step" and q["witness"] == x.meter and q["fact"]["domain"] == "switch" and x.home.who(y) == x.home.who(q["fact"]["entity"])]
    there = len(mine) > 1 and all(q["value"] > 0.6 * f.effect[q["fact"]["entity"]]["watts"] for q in mine)

    def way(yesterday, *agree):
        case = SimpleNamespace(agree={("meter", y): q for y, q in enumerate(agree)}, known=SimpleNamespace(way=yesterday))
        return checks.Case._which_way(case, "meter", list(range(len(agree))))
    small, clear, back = (-0.73, 0.3, 18), (1.02, 0.04, 21), (-0.98, 0.03, 30)
    ways = way({}, small), way({}, small, clear), way({}, back), way({"meter": -1}), way({"meter": -1}, clear), way({}, small, small)
    h = FakeHouse(12012085, ("relay_welds",)).house()
    blamed = [r["names"] for r in diagnose.diagnose(h)["findings"] if r["code"] in ("broken_link", "blind") and r["state"] in ("fault", "warning")]
    t = np.arange(0, 7200, 10.0)
    on = np.arange(1800, 5400, 240.0)  # 2 minutes at 1000 W and 2 without
    x = 200 + 1000.0 * np.any((t >= on[:, None]) & (t < on[:, None] + 120), 0)
    iron = links.Instrument(SimpleNamespace(grid=t), "meter", x, 10).level(on, on + 120, np.full((2, len(on)), 120.0))
    lost = links.Instrument(SimpleNamespace(grid=t), "meter", x, 10).level(on, on + 120, np.array([[np.nan, -np.inf, 120.0]] * 2).repeat(5, 1))
    felt = bool(np.all(np.abs(iron - 1000) < 100)) and np.isnan(lost).tolist() == [True] * 10 + [False] * 5
    r, dice = np.r_[np.full(60, 1600.0), 390, 470, 276, 349, 422, 1464, -130, 575, 536, 352, 1290, 1420, 1514], np.random.default_rng(1)
    noise = np.where(dice.random(400) < 0.05, dice.normal(0, 2500, 400), dice.normal(0, 500, 400))
    defrosts = dict(answers=r, times=DAY / 4 * np.arange(len(r)), hits=r > 800, value=1600.0, how="step", luck=[(noise, np.linspace(0, DAY / 4 * len(r), 400))])
    works, dead = links.why(defrosts, 60)[0], links.why(dict(defrosts, answers=np.where(np.arange(len(r)) < 60, r, 5.0), hits=np.arange(len(r)) < 60), 60)[0]
    felt &= works in ("noisy", "sometimes") and dead == "dead"
    return there and felt and ways == (1, 1, -1, -1, 1, -1) and not blamed, ([(q["fact"]["entity"], q["value"]) for q in mine], iron.round(), ways, blamed, works, dead)


def two_minds():
    """The week of a device and its card say the same thing: no green mark where nothing could tell, and no "nobody noticed" about who has, or had, a witness."""
    out = []
    for home, faults in ((98, DEMO), (41, ()), (42, ()), (43, ("light_dies", "eye_dies"))):
        for v in words.page(diagnose.diagnose(FakeHouse(home, faults, days=21, rich=True).house()))["devices"]:
            once, green = any(q["broken"] for q in v["witnesses"]), 2 in v["life"]["marks"][1::2]
            if v["nobody"] and (v["by"] or once or green) or green and not v["by"] and not once:
                out.append((home, v["name"], v["nobody"]))
    return not out, out


def misquoted():
    """The sentences that the documents quote must be sentences that Says Who can say."""
    say, out = words.Speaker().w["finding"], []
    can = [re.compile(re.sub(r"\\{\w+\\}", ".+?", re.escape(v["title"] + "|" + v["text"]).replace(" a\\ day", " (?:a )?day")) + "(?: .*)?") for v in say.values() if isinstance(v, dict)]
    for page in ("README.md", "docs/checks.md", "docs/how-it-works.md"):
        for title, text in re.findall(r"^> \*\*(.+?)\*\* (.+)$", (ROOT / page).read_text(encoding="utf-8"), re.M):
            if not any(c.fullmatch(title.rstrip(".") + "|" + text) for c in can):
                out.append("%s: %s" % (page, title))
    return out


def judge(wrong):
    sentences = example()
    f = FakeHouse(23, ("fridge_stops", "water_leaks", "goes_away") if wrong else (), days=21, rich=True, language="en", meter=True, now=1.7979e9)
    expected = furnish(f, wrong)
    h = f.house()
    d = diagnose.diagnose(h)
    speaker = words.Speaker("Europe/Amsterdam")
    speaker.w["finding"].update(sentences)
    said = {(r["code"], r["state"], r["kind"], e): speaker.finding(r) for r in d["findings"] if r["state"] in ("fault", "warning", "note") for e in r["about"]}
    return expected, said, [r["values"]["error"] for r in d["findings"] if r["state"] == "error"]


def just_restarted():
    """Whoever installs Says Who restarts, and gets the first diagnosis a few minutes later. What had been taken out of the recorder before is silent since then, but it is not broken."""
    f = FakeHouse(23, (), days=21, rich=True, language="en", meter=True, now=1.7979e9)
    f.new("sensor", None, "Old meter", *f.series[f.meter], cls="power", unit="W", kind="measurement")
    before, out = f.t1 - 6 * DAY, [e["id"] for e in f.entities if e["class"] == "power" and e["id"] != f.meter]
    f.restart(before)
    f.restart(f.t1 - 120)
    for e in out:
        f.take_out(e, before)
    h, speaker = f.house(), words.Speaker("Europe/Amsterdam")
    wrong = [speaker.finding(r)["title"] for r in diagnose.diagnose(h)["findings"] if r["state"] in ("fault", "warning", "error")]
    return h.left_out == set(out) and not wrong, (sorted(h.left_out ^ set(out)), wrong)


def long_stop():
    """Home Assistant is off for eight hours, and nobody writes. A fridge did not rest for eight hours: it still has its rhythm, and when it breaks a week later somebody must say it."""
    f = FakeHouse(23, ("fridge_stops",), days=21, rich=True, language="en", meter=True, now=1.7979e9)
    a, b = f.t1 - 9 * DAY, f.t1 - 9 * DAY + 8 * HOUR
    for e, (t, v) in f.series.items():
        last, p, q = np.searchsorted(t, b, side="right") - 1, np.searchsorted(t, a, side="right"), np.searchsorted(t, b + 5, side="right")
        f.series[e] = np.r_[t[:p], b + 5, t[q:]], np.r_[v[:p], v[last: last + 1], v[q:]]
    f.starts = sorted([*f.starts, b])
    found = [(r["code"], r["about"][0]) for r in diagnose.diagnose(f.house())["findings"] if r["state"] in ("fault", "warning", "error")]
    return found == [("stopped", f.truth[0]["entity"])], found


def written_again():
    """The battery of a thermometer dies, and the plug of a freezer that stopped does not answer right now. Home Assistant restarts, and writes the last values again: they are no news."""
    f = FakeHouse(23, ("air_stops", "fridge_stops"), days=21, rich=True, language="en", meter=True, now=1.7979e9)
    air, plug = (next(v["entity"] for v in f.truth if v["code"] == c) for c in ("air_stops", "fridge_stops"))
    for hours in (60, 9, 1):
        f.restart(f.t1 - hours * HOUR)
    t, v = f.series[plug]
    f.series[plug] = np.r_[t, f.t1 - 900], np.r_[v, np.array(["unavailable"], object)]
    found = sorted((r["code"], r["state"], r["about"][0]) for r in diagnose.diagnose(f.house())["findings"] if r["state"] in ("fault", "warning", "error"))
    return found == [("silent", "fault", air), ("stopped", "fault", plug)], found


def lost_witness():
    """From some day on the main meter speaks of something else. The devices did not all break in one evening: one line about the meter, and nothing about them."""
    f = FakeHouse(23, (), days=21, rich=True, language="en", meter=True, now=1.7979e9)
    t, v = f.series[f.meter]
    after = t > f.t1 - 7 * DAY
    v = v.copy()
    v[after] = v[np.searchsorted(t, t[after] - 8.4 * DAY, side="right") - 1]
    f.series[f.meter] = t, v
    said = [r for r in diagnose.diagnose(f.house())["findings"] if r["state"] in ("fault", "warning", "error")]
    return [(r["code"], r["state"], r["kind"], *r["about"]) for r in said] == [("broken_link", "warning", "common", f.meter)], [(r["code"], r["state"], r["kind"], r["names"]) for r in said]


def left_behind():
    """Devices that somebody removed years ago without deleting them: one line for all, and not twenty."""
    f = FakeHouse(23, (), days=21, rich=True, language="en", meter=True, now=1.7979e9)
    gone = {f.new("light", "Attic", "", [f.t0, f.t0 + 9 * DAY], ["unavailable"] * 2, name="Old lamp %d" % i)[0] for i in range(20)}
    said = [r for r in diagnose.diagnose(f.house())["findings"] if r["state"] in ("fault", "warning", "error")]
    return len(said) == 1 and said[0]["code"] == "absent" and set(said[0]["about"]) == gone, [(r["code"], r["state"], r["kind"], r["names"]) for r in said]


def two_ways():
    """Solar panels, and a meter that measures how much flows and not which way. In the last days the sun shines, and a kettle makes the meter go down: nothing is broken."""
    f = FakeHouse(23, (), days=21, rich=True, language="en", meter=True, now=1.7979e9)
    noon = np.concatenate([f.midnight + DAY * d + HOUR * np.array([10.2, 11.4, 12.6, 13.9, 15.1]) for d in range(1, 20)])
    noon = noon[(noon > f.t0 + HOUR) & (noon < f.t1 - HOUR)]
    e, _ = f.new("switch", "Attic", "", np.r_[f.t0, np.c_[noon, noon + 200].ravel()], ["off"] + ["on", "off"] * len(noon), name="Attic kettle")
    t, v = f.series[f.meter]
    alive = ~np.isin(v, ("unavailable", "unknown"))
    x, k = np.array([float(q) if ok else 0.0 for q, ok in zip(v, alive)]), np.searchsorted(noon, t, side="right") - 1
    x += 2000 * ((k >= 0) & (t - noon[np.maximum(k, 0)] < 200))
    hours = (t - f.midnight) % DAY / HOUR
    x -= np.where(t > f.t1 - 4 * DAY, 4500 * np.maximum(0, np.sin((hours - 7) / 11 * np.pi)) * (hours > 7) * (hours < 18), 0)
    f.series[f.meter] = t, np.where(alive, np.array(["%g" % abs(round(q)) for q in x], object), v)
    d = diagnose.diagnose(f.house())
    said = [(r["code"], r["state"], r["kind"], r["names"]) for r in d["findings"] if r["state"] in ("fault", "warning", "error")]
    return not said and any(w["role"] == "seen" for w in d["devices"][next(q["device"] for q in f.entities if q["id"] == e)]["witnesses"]), said


def reasons():
    """A witness no longer notices a device: why? Four stories, two hundred times each, in a home that is never quiet. A dead kettle leaves nothing. One that works while the sun shines, on a meter that
    cannot tell what comes in from what goes out, makes it go down. A loose contact works every other time. A microwave that every other time defrosts works too: it only draws less."""
    r, told, n = np.random.default_rng(3), {}, 200

    def noise(n):
        return r.normal(0, 40, n) + (r.random(n) < 0.4) * r.normal(0, 800, n)
    for story, before, uses in (("dead", 2800, 4), ("sun", 2800, 4), ("loose", 1500, 26), ("defrosts", 1500, 26)):
        for _ in range(n):
            works = r.random(uses) < 0.45
            after = {"dead": 0, "sun": np.maximum(before - 2 * r.uniform(800, 3500, uses), -before), "loose": before * works, "defrosts": np.where(works, before, 0.27 * before)}[story]
            answers = np.r_[np.full(40, before), np.zeros(uses) + after] + noise(40 + uses)
            q = dict(how="step", value=float(before), answers=answers, hits=answers > before / 2, times=np.arange(40.0 + uses) * 20000, luck=[(noise(200), np.full(200, 1e9)), (noise(200), np.full(200, 1e9))])
            told.setdefault(story, []).append(links.why(q, 40)[0])
    share = {story: float(np.mean([w == {"sun": "dead", "defrosts": "sometimes"}.get(story, story if story == "dead" else "sometimes") for w in v])) for story, v in told.items()}
    return share["dead"] > 0.95 and share["loose"] > 0.9 and share["sun"] < 0.1 and share["defrosts"] < 0.05, share


def too_new():
    """Home Assistant was installed half an hour ago: there is nothing to read yet, and it says so."""
    try:
        house.House([dict(id="light.lamp", name="Lamp", device=None, area=None, platform="hue")], {"light.lamp": (np.array([0.0, 1800.0]), np.array(["off", "on"], object))})
    except ValueError as e:
        return "less than an hour" in str(e), str(e)
    return False, "nothing said"


def half_a_meter():
    """The clamp of the main meter tells half of the truth. The plugs are all wrong by the same amount, so they are right: one line about the meter, and nothing about them."""
    f = FakeHouse(23, (), days=21, rich=True, language="en", meter=True, now=1.7979e9)
    t, v = f.series[f.meter]
    f.series[f.meter] = t, np.array([x if x in ("unavailable", "unknown") else "%g" % (float(x) / 2) for x in v], object)
    said = [r for r in diagnose.diagnose(f.house())["findings"] if r["state"] in ("fault", "warning", "error")]
    return [(r["code"], r["state"], r["kind"], *r["about"]) for r in said] == [("meters", "warning", "main", f.meter)] and abs(said[0]["values"]["ratio"] - 0.5) < 0.05, [(r["code"], r["state"], r["kind"], r["names"], r["values"].get("ratio")) for r in said]


def not_forgotten():
    """A blind breaks. Two weeks later Home Assistant has forgotten the days when it worked: only Says Who remembers what its witness used to feel, and the alarm must still be there. Even if that memory
    is lost, what was found stays. Then somebody repairs the blind: after a few runs the alarm must be gone, without anybody touching it."""
    f = FakeHouse(25, ("cover_dies",), days=52, rich=True, language="en", meter=True, now=1.7979e9, repaired=18)
    broke, blind, before, told = f.truth[0]["when"], f.truth[0]["entity"], None, {}

    def alarms(d):
        return [(r["code"], r["state"], r.get("kept", False)) for r in d["findings"] if r["state"] in ("fault", "warning") and blind in r["about"]]
    for days in (-9, -7, -5, -3, -1, 1, 3, 5, 7, 9, 11, 14, 17, 20, 23):
        yesterday, before = before, diagnose.diagnose(f.house(broke + days * DAY), before=before)
        told[days] = alarms(before)
        if days == 14:
            told["memory lost"] = alarms(diagnose.diagnose(f.house(broke + days * DAY), before=dict(yesterday, memory=None)))
            told["first time"] = alarms(diagnose.diagnose(f.house(broke + days * DAY)))
    found = [("broken_link", "fault", False)]
    good = not any(told[k] for k in told if k in range(-9, 1)) and all(told[k] == found for k in (5, 7, 9, 11, 14, 17)) and told["memory lost"] == [("broken_link", "fault", True)] and told["first time"] != found and not told[23]
    return good, (told, "")


def away_for_days():
    """The main meter does not answer for three days. It is still the main meter, nobody is told to buy one, and when it comes back it is a witness of the same devices as before."""
    f = FakeHouse(25, (), days=21, rich=True, language="en", meter=True, now=1.7979e9)
    t, v = f.series[f.meter]
    p, q = np.searchsorted(t, [f.t1 - 6 * DAY, f.t1 - 3 * DAY])
    f.series[f.meter] = np.r_[t[:p], f.t1 - 6 * DAY, t[q:]], np.r_[v[:p], np.array(["unavailable"], object), v[q:]]
    before, felt, buy = None, {}, []
    for days in (-9, -7.5, -6.1, -3.2, -2.9):
        before = diagnose.diagnose(f.house(f.t1 + days * DAY), before=before)
        felt[days] = sum(any(w["by"] == before["meter_id"] and w["role"] == "seen" for w in v["witnesses"]) for v in before["devices"].values())
        buy += [a for a in before["advice"] if a["what"] == "meter"]
    return min(felt[-3.2], felt[-2.9]) >= 0.95 * felt[-6.1] > 10 and not buy, (felt, len(buy))


def unchanged():
    """Who has said nothing new for longer than the recorder remembers is not in its database any more. Home Assistant knows how it is now, and that it has been like that all the time. But who changed
    after the oldest state of all, and is not in the database, was left out of it: nothing is known."""
    f = FakeHouse(23, (), days=20, rich=True, language="en", meter=True, now=time.time() - 60)
    eye, lamp = f.new("binary_sensor", "Cellar", "Cellar motion", [f.t0], ["off"], cls="motion")[0], f.new("light", "Cellar", "Cellar lamp", [f.t0], ["off"])[0]
    f.starts = []  # nobody restarted Home Assistant in these days, or it would have written these two again
    with tempfile.TemporaryDirectory() as d:
        f.write(d)
        db = sqlite3.connect(d + "/home-assistant_v2.db")
        db.execute("delete from states where last_updated_ts < ?", (f.t1 - 10 * DAY,))
        db.commit()
        run, home = db.execute, export.registries(d)
        without = house.House.ask(run, home)
        home["now"] = {eye: dict(state="off", at=f.t0, device_class="motion", friendly_name="Cellar motion"), lamp: dict(state="on", at=f.t1 - 2 * DAY, brightness=255)}
        with_it = house.House.ask(run, home)
        db.close()
    said = [(r["code"], r["state"]) for r in diagnose.diagnose(with_it)["findings"] if eye in r["about"]]
    return not {eye, lamp} & set(without._series) and with_it.watched(eye) > 9 and lamp not in with_it._series and said == [("blind", "note")], (len(without.history(eye)[0]), with_it.watched(eye), said)


def abroad():
    """A home keeps its own hours, also when a computer that lives elsewhere reads it: from its folder, and from the file of export.py. And both know when Home Assistant started."""
    f, told, own = FakeHouse(5, (), days=8, rich=False, language="en", meter=True, now=time.time() - 60), [], sys.argv
    f.restart(f.t1 - 2 * DAY)
    with tempfile.TemporaryDirectory() as d:
        f.write(d, "Asia/Tokyo")
        with open(d + "/home.says", "wb") as out:
            export.export(d, out)
        for source in (d, d + "/home.says"):
            house.set_zone("Europe/Amsterdam")
            sys.argv = ["says_who", source, "--out", d + "/page.html", "--json", d + "/page.json"]
            with contextlib.redirect_stdout(io.StringIO()):
                cli.main()
            told.append((json.loads(Path(d, "page.json").read_text(encoding="utf-8"))["zone"], house.local(0).hour))
        db = export.open_database(d)
        starts = [export.starts(db.execute), [s for _, s in house.House.read(d + "/home.says").restarts]]
        db.close()
    sys.argv = own
    return told == [("Asia/Tokyo", 9)] * 2 and all(np.allclose(s, f.starts, atol=0.001) for s in starts), (told, starts, f.starts)


def private():
    """People, their phones, the room they are in, pictures and notifications are never read, whatever kind of entity holds them."""
    f = FakeHouse(5, (), days=8, rich=False, language="en", meter=True, now=time.time() - 60)
    for domain, platform in (("person", "person"), ("device_tracker", "mobile_app"), ("sensor", "mobile_app"), ("sensor", "bermuda"), ("sensor", "places"), ("camera", "generic"), ("calendar", "local_calendar"), ("notify", "notify")):
        f.new(domain, None, "Secret", [f.t0, f.t1 - DAY], ["secret one", "secret two"], platform=platform)
    f.new("sensor", None, "Doorbell", [f.t0, f.t1 - DAY], ["ready", "ringing"])
    with tempfile.TemporaryDirectory() as d:
        f.write(d)
        out = io.BytesIO()
        export.export(d, out)
    text = gzip.decompress(out.getvalue()).decode().lower()
    return "secret" not in text and "ringing" in text, sorted(set(re.findall(r'"id": "([a-z_]+\.[^"]*secret[^"]*)"', text)))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    good = True
    with ProcessPoolExecutor(min(7, os.cpu_count() or 1)) as p:
        homes = [p.submit(judge, True), p.submit(judge, False), *map(p.submit, (just_restarted, long_stop, written_again, lost_witness, half_a_meter, left_behind, not_forgotten, unchanged, abroad, private, sworn, two_ways, too_new, reasons, away_for_days, two_minds, known_errors))]
        (expected, sick, broken), (_, healthy, crashed), (calm, alarms), (rested, found), (awake, old), (one, said), (half, half_said), (short, long), (memory, kept), (known, unknown), (at_home, told), (discreet, leaked), (honest, liars), (sunny, clouds), (new, words_said), (fair, shares), (back, felt), (agreed, minds), (taught, errors) = [q.result() for q in homes]
    for q in expected:
        ok = q in sick and q not in healthy
        good &= ok
        print("%s %-16s %s" % ("ok   " if ok else "FAIL ", q[0], sick[q]["title"] + ". " + sick[q]["text"] if q in sick else "nothing said about %s" % q[3]) + (" BUT ALSO WHEN IT IS FINE" if q in healthy else ""))
    more = [q for q in healthy if q[1] in ("fault", "warning")]
    print("in the healthy home: %s" % ([healthy[q]["title"] for q in more] or "no alarm"))
    tried = {q[0] for q in expected} | {"broken_link", "never_seen", "weaker", "wrong_room", "meters", "line", "faults", "stuck_relay"}  # the second group is for trial.py
    print("%s right after a restart nothing breaks, and who was taken out of the recorder is left alone%s" % (("ok   ", "") if calm else ("FAIL ", " %s %s" % alarms)))
    print("%s a fridge that breaks is found also if Home Assistant had been off for hours%s" % (("ok   ", "") if rested else ("FAIL ", " %s" % found)))
    print("%s an old value that Home Assistant writes again is no news%s" % (("ok   ", "") if awake else ("FAIL ", " %s" % old)))
    print("%s when the main meter goes wrong, one line says so and no device is blamed%s" % (("ok   ", "") if one else ("FAIL ", " %s" % said)))
    print("%s when the main meter reads half, the line is about the meter and not about the plugs%s" % (("ok   ", "") if half else ("FAIL ", " %s" % half_said)))
    print("%s twenty devices that nobody has any more are one line%s" % (("ok   ", "") if short else ("FAIL ", " %s" % long)))
    print("%s what broke before Home Assistant began to remember is still on the page, until somebody repairs it%s" % (("ok   ", "") if memory else ("FAIL ", " %s %s" % kept)))
    print("%s who has not changed for longer than Home Assistant remembers is known all the same%s" % (("ok   ", "") if known else ("FAIL ", " %s %s %s" % unknown)))
    print("%s the hours and the starts are those of the home, wherever it is read%s" % (("ok   ", "") if at_home else ("FAIL ", " %s %s %s" % told)))
    print("%s people, phones, pictures and notifications are not read%s" % (("ok   ", "") if discreet else ("FAIL ", " %s" % leaked)))
    print("%s nobody swears to what is in another room, or to a habit%s" % (("ok   ", "") if honest else ("FAIL ", " %s %s %s" % liars)))
    print("%s a meter that goes down when a kettle goes on, because the sun shines, blames nobody%s" % (("ok   ", "") if sunny else ("FAIL ", " %s" % clouds)))
    print("%s with less than an hour of history it says so%s" % (("ok   ", "") if new else ("FAIL ", " %s" % words_said)))
    print("%s a load that is smaller, or goes the wrong way, is not a load that is missing%s" % (("ok   ", "") if fair else ("FAIL ", " %s" % shares)))
    print("%s a main meter that does not answer for days is still the main meter%s" % (("ok   ", "") if back else ("FAIL ", " %s %s" % felt)))
    print("%s a plug that measures itself, a meter turned upside down by a small one, a lamp switched from afar, an iron compared with itself, a microwave that defrosts%s" % (("ok   ", "") if taught else ("FAIL ", " %s" % (errors,))))
    print("%s the marks of the week and the words of the card agree%s" % (("ok   ", "") if agreed else ("FAIL ", " %s" % minds)))
    lies = misquoted()
    print("sentences quoted in the documents that it cannot say: %s" % (lies or "none"))
    print("checks without a test: %s" % ([c for c, _ in checks.CHECKS if c not in tried] or "none"))
    for e in broken + crashed:
        print("CRASHED", e)
    sys.exit(not (good and calm and rested and awake and one and half and short and memory and known and at_home and discreet and honest and sunny and new and fair and back and agreed and taught) or bool(more or broken or crashed or lies))


if __name__ == "__main__":
    main()
