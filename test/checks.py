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
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[v] = "1"  # one thread for each home, or they steal the processor from each other

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "custom_components/says_who"), str(ROOT / "test")]
from engine import checks, cli, diagnose, export, house, words  # noqa: E402
from fake_house import DAY, FakeHouse  # noqa: E402

HOUR = 3600.0


def furnish(f, wrong):
    """Adds the devices. Returns what must be found: code of the check, state, kind, entity."""
    r, a, b, expected = f.r, f.t0, f.t1, []
    slow = np.arange(a, b, 1200.0)
    warm = 20 + np.sin((slow - a) / DAY * 2 * np.pi) + np.cumsum(r.normal(0, 0.05, len(slow))) * 0.3

    def new(domain, room, name, t, s, **more):
        return f.new(domain, room, "", t, [str(x) for x in s], name=name, **more)

    def expect(code, state, entity, kind=None):
        expected.append((code, state, kind, entity))

    def pairs(times, lasting):
        """on at each time, off after a while."""
        return np.r_[a, np.c_[times, times + lasting].ravel()], ["off"] + ["on", "off"] * len(times)

    def draws(times, lasting, watts):
        """The main meter feels it: these devices work, their fault is another one."""
        k = ((times - t0) // f.every).astype(int)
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
    e, _ = new("sensor", "Kitchen", "Back door", t[:1] if wrong else t, (["open"] if wrong else ["open" if x == "on" else "closed" for x in s]), device=d)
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

    # and these are fine, whatever they seem. Things that are never as warm as the room they are in
    new("sensor", "Study", "Aquarium", slow, np.round(26 + np.cumsum(r.normal(0, 0.04, len(slow))) * 0.2 + r.normal(0, 0.03, len(slow)), 2), cls="temperature", unit="°C", kind="measurement")
    new("sensor", "Study", "Wine cooler", slow, np.round(11 + 1.5 * np.sin(slow / 1500) + r.normal(0, 0.1, len(slow)), 1), cls="temperature", unit="°C", kind="measurement")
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


def half_a_meter():
    """The clamp of the main meter tells half of the truth. The plugs are all wrong by the same amount, so they are right: one line about the meter, and nothing about them."""
    f = FakeHouse(23, (), days=21, rich=True, language="en", meter=True, now=1.7979e9)
    t, v = f.series[f.meter]
    f.series[f.meter] = t, np.array([x if x in ("unavailable", "unknown") else "%g" % (float(x) / 2) for x in v], object)
    said = [r for r in diagnose.diagnose(f.house())["findings"] if r["state"] in ("fault", "warning", "error")]
    return [(r["code"], r["state"], r["kind"], *r["about"]) for r in said] == [("meters", "warning", "main", f.meter)] and abs(said[0]["values"]["ratio"] - 0.5) < 0.05, [(r["code"], r["state"], r["kind"], r["names"], r["values"].get("ratio")) for r in said]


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
        homes = [p.submit(judge, True), p.submit(judge, False), *map(p.submit, (just_restarted, long_stop, written_again, lost_witness, half_a_meter, left_behind, abroad, private))]
        (expected, sick, broken), (_, healthy, crashed), (calm, alarms), (rested, found), (awake, old), (one, said), (half, half_said), (short, long), (at_home, told), (discreet, leaked) = [q.result() for q in homes]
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
    print("%s the hours and the starts are those of the home, wherever it is read%s" % (("ok   ", "") if at_home else ("FAIL ", " %s %s %s" % told)))
    print("%s people, phones, pictures and notifications are not read%s" % (("ok   ", "") if discreet else ("FAIL ", " %s" % leaked)))
    lies = misquoted()
    print("sentences quoted in the documents that it cannot say: %s" % (lies or "none"))
    print("checks without a test: %s" % ([c for c, _ in checks.CHECKS if c not in tried] or "none"))
    for e in broken + crashed:
        print("CRASHED", e)
    sys.exit(not (good and calm and rested and awake and one and half and short and at_home and discreet) or bool(more or broken or crashed or lies))


if __name__ == "__main__":
    main()
