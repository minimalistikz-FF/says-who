"""One home with everything wrong that trial.py does not hide, and its twin where the same devices are fine. Each check must speak in the first and keep quiet
in the second:

    python test/checks.py
"""
import contextlib
import io
import json
import re
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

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
    v[(t > a + 5 * DAY) & (t < a + 5 * DAY + 900)] -= 40 * wrong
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
    expect("absent", "fault", e, "device")

    _, d = new("sensor", "Study", "Study air", slow, np.round(warm, 2), cls="temperature", unit="°C", kind="measurement")
    e, _ = new("sensor", "Study", "Study air", slow, ["unknown"] * len(slow) if wrong else np.round(450 + 20 * warm), cls="carbon_dioxide", unit="ppm", kind="measurement", device=d)
    expect("absent", "note", e)

    e, _ = new("sensor", "Study", "Study shelf", slow, np.round(warm + 4 * wrong + r.normal(0, 0.05, len(slow)), 2), cls="temperature", unit="°C", kind="measurement")
    expect("neighbours", "warning", e)

    e, _ = new("sensor", "Attic", "Attic remote", [a, b - DAY], [80, 8 if wrong else 79], cls="battery", unit="%", kind="measurement")
    expect("battery", "fault", e)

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

    done = b - (10 * DAY if wrong else 9 * HOUR)
    e, _ = f.new("sensor", None, "", [a, done], ["%s+00:00" % np.datetime64(int(x), "s") for x in (a, done)], cls="timestamp", platform="backup", name="Last successful backup")
    f.entities[-1]["id"], f.series["sensor.last_success"] = "sensor.last_success", f.series.pop(e)
    expect("backup", "fault", "sensor.last_success")

    seen = np.arange(a + HOUR, b - 4 * DAY, 5 * HOUR)
    t, s = pairs(seen, 200)
    e, _ = new("binary_sensor", "Workshop", "Workshop motion", t[:-1] if wrong else t, s[:-1] if wrong else s, cls="motion")
    expect("blind", "warning", e, "stuck")

    k = slow < b - (5 * DAY if wrong else 0)
    e, _ = new("sensor", None, "Greenhouse air", slow, np.round(np.where(k, warm - 3, warm[k][-1] - 3), 2), cls="temperature", unit="°C", kind="measurement")
    expect("silent", "fault", e, "stuck")

    k = (slow < a + 8 * DAY) | (slow > a + 8 * DAY + (30 * HOUR if wrong else 0))
    e, _ = new("sensor", None, "Cellar air", slow[k], np.round(warm[k] - 8, 2), cls="temperature", unit="°C", kind="measurement")
    expect("silent", "warning", e)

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


def judge(wrong, sentences):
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


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    good, sentences = True, example()
    (expected, sick, broken), (_, healthy, crashed) = judge(True, sentences), judge(False, sentences)
    for q in expected:
        ok = q in sick and q not in healthy
        good &= ok
        print("%s %-16s %s" % ("ok   " if ok else "FAIL ", q[0], sick[q]["title"] + ". " + sick[q]["text"] if q in sick else "nothing said about %s" % q[3]) + (" BUT ALSO WHEN IT IS FINE" if q in healthy else ""))
    more = [q for q in healthy if q[1] in ("fault", "warning")]
    print("in the healthy home: %s" % ([healthy[q]["title"] for q in more] or "no alarm"))
    tried = {q[0] for q in expected} | {"broken_link", "never_seen", "weaker", "wrong_room", "meters", "line", "faults", "stuck_relay"}  # the second group is for trial.py
    calm, alarms = just_restarted()
    print("%s right after a restart nothing breaks, and who was taken out of the recorder is left alone%s" % (("ok   ", "") if calm else ("FAIL ", " %s %s" % alarms)))
    rested, found = long_stop()
    print("%s a fridge that breaks is found also if Home Assistant had been off for hours%s" % (("ok   ", "") if rested else ("FAIL ", " %s" % found)))
    at_home, told = abroad()
    print("%s the hours and the starts are those of the home, wherever it is read%s" % (("ok   ", "") if at_home else ("FAIL ", " %s %s %s" % told)))
    print("checks without a test: %s" % ([c for c, _ in checks.CHECKS if c not in tried] or "none"))
    for e in broken + crashed:
        print("CRASHED", e)
    sys.exit(not (good and calm and rested and at_home) or bool(more or broken or crashed))


if __name__ == "__main__":
    main()
