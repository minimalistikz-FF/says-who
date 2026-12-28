"""Reads what Home Assistant already recorded and writes it in one compressed file. Standard library only, so it runs anywhere:

    python export.py /config > home.says                                                      on the computer of Home Assistant
    ssh server 'docker exec -i homeassistant python3 - /config' < export.py > home.says       from another one

The database is opened read-only. People, phones, positions, pictures, calendars and notifications are never read (NEVER), and neither is what integrations that
follow people or phones write in ordinary sensors (NEVER_FROM).

The file: a first line of JSON with entities, devices, areas, time zone, the settings of the Energy dashboard and when Home Assistant started, then one
line for each state, "index;time;state". Lights, covers and thermostats carry the attributes that are needed: "opening~35", "heat~heating~21.5". When a sensor
kept sending the same value the time is "start+seconds": this tells a value that does not change from a sensor that went silent.
"""
import gzip
import json
import os
import sqlite3
import sys
import time
from datetime import datetime, timezone

NEVER = {"person", "device_tracker", "zone", "conversation", "image", "tts", "stt", "todo", "scene", "script", "button", "event", "update", "camera", "notify", "calendar",
         "text", "input_text", "sun", "time", "date", "datetime", "input_datetime", "ai_task", "assist_satellite", "wake_word", "geo_location"}
NEVER_FROM = {"mobile_app", "ibeacon", "private_ble_device", "life360", "icloud", "icloud3", "bermuda", "mqtt_room", "traccar_server", "googlefindmy", "places", "proximity", "says_who"}
ATTRIBUTES = {"cover": ("current_position",), "climate": ("hvac_action", "current_temperature"), "light": ("brightness",)}


def registries(folder):
    """Entities, devices, areas, time zone and the settings of the Energy dashboard, as Home Assistant keeps them in its folder."""
    def read(name):
        try:
            with open(os.path.join(folder, ".storage", name), encoding="utf-8") as f:
                return json.load(f)["data"]
        except (OSError, KeyError, ValueError):
            return {}
    d = read("core.device_registry")
    return {"entities": read("core.entity_registry").get("entities", []), "devices": d.get("devices", []) + d.get("child_devices", []), "areas": read("core.area_registry").get("areas", []), "energy": read("energy"),
            "zone": read("core.config").get("time_zone")}


def describe(run, home):
    """What there is in the home: one description for each entity worth reading, with its number in the database, if it is there: who has not changed for longer than the recorder remembers
    is only in `home["now"]`, that the integration takes from Home Assistant."""
    known = {e["entity_id"]: e for e in home["entities"]}
    devices = {x["id"]: x for x in home["devices"]}
    areas = {a["id"]: a["name"] for a in home["areas"]}
    domains = {}
    for eid, e in known.items():
        domains.setdefault(e.get("device_id"), set()).add(eid.split(".")[0])
    entities, numbers, now, written = [], [], home.get("now") or {}, {eid: mid for mid, eid in run("select metadata_id, entity_id from states_meta", {})}
    for eid in sorted({*written, *now}):
        domain, r, mid = eid.split(".")[0], known.get(eid, {}), written.get(eid)
        if domain in NEVER or r.get("platform") in NEVER_FROM or r.get("disabled_by"):
            continue
        last = list(run("select state from states where metadata_id = :m order by last_updated_ts desc limit 1", {"m": mid})) if mid is not None else []
        if last and last[0][0] is None or not last and eid not in now:
            continue  # removed or renamed: the last state ever written is empty
        row = list(run("select a.shared_attrs from states s join state_attributes a on a.attributes_id = s.attributes_id where s.metadata_id = :m "
                       "and s.state not in ('unavailable', 'unknown') order by s.last_updated_ts desc limit 1", {"m": mid})) if last else []
        a = json.loads(row[0][0]) if row and row[0][0] else now.get(eid, {})
        d = devices.get(r.get("device_id"), {})
        p = devices.get(d.get("parent_device_id"), {})
        entities.append({
            "id": eid, "name": a.get("friendly_name") or eid, "class": r.get("device_class") or r.get("original_device_class") or a.get("device_class"),
            "unit": a.get("unit_of_measurement"), "kind": a.get("state_class"), "platform": r.get("platform"), "category": r.get("entity_category"),
            "device": d.get("id"), "device_name": d.get("name_by_user") or d.get("name"), "service": d.get("entry_type") == "service",
            "parent": d.get("parent_device_id"), "parent_name": p.get("name_by_user") or p.get("name"), "via": d.get("via_device_id"),
            "domains": sorted(domains.get(d.get("id"), ())) if d else [domain],
            "area": areas.get(r.get("area_id") or d.get("area_id")), "members": a.get("entity_id") if isinstance(a.get("entity_id"), list) else None})
        numbers.append(mid if last else None)
    return entities, numbers


def oldest(run):
    """From when on the recorder remembers."""
    return next(iter(run("select min(last_updated_ts) from states", {})), (None,))[0] or 0.0


def still(home, eid, since):
    """Who has been the same since before the oldest state of all was never written again: it had that state all the time. If it changed later than that, the recorder was told to leave it out, and
    nothing is known."""
    s = (home.get("now") or {}).get(eid)
    return [(since, since, "~".join([s["state"]] + [str(s.get(n, "")) for n in ATTRIBUTES.get(eid.split(".")[0], ())]))] if s and s["at"] < since else []


def states(run, mid, eid, since, reported=True):
    """Every state of one entity: when, for how many more seconds it was confirmed, what."""
    names = ATTRIBUTES.get(eid.split(".")[0], ())
    more = "coalesce(s.last_reported_ts, s.last_updated_ts) - s.last_updated_ts" if reported else "0"
    source = "a.shared_attrs from states s left join state_attributes a on a.attributes_id = s.attributes_id" if names else "null from states s"
    for t, dt, s, a in run("select s.last_updated_ts, %s, s.state, %s where s.metadata_id = :m and s.last_updated_ts >= :t order by 1" % (more, source), {"m": mid, "t": since}):
        a = json.loads(a) if a else {}
        s = "unavailable" if s is None else s.replace("\n", " ")
        yield float(t), float(dt), "~".join([s] + [str(a.get(n, "")) for n in names])


def starts(run):
    """When Home Assistant started: the recorder keeps note of it, in UTC, as text in SQLite and as dates elsewhere."""
    noted = [datetime.fromisoformat(t) if isinstance(t, str) else t for t, in run("select start from recorder_runs", {})]
    return sorted((t if t.tzinfo else t.replace(tzinfo=timezone.utc)).timestamp() for t in noted)


def open_database(folder):
    path = os.path.join(folder, "home-assistant_v2.db").replace("\\", "/")
    if not os.path.exists(path):
        sys.exit("No home-assistant_v2.db in %s. If your recorder uses MariaDB or PostgreSQL, install the integration instead." % folder)
    return sqlite3.connect("file:%s?mode=ro" % path, uri=True, timeout=60)


def export(folder, out, days=30):
    run, home = open_database(folder).execute, registries(folder)
    reported = any(c[1] == "last_reported_ts" for c in run("pragma table_info(states)"))
    entities, numbers = describe(run, home)
    since = time.time() - days * 86400
    with gzip.GzipFile(fileobj=out, mode="wb", compresslevel=5, mtime=0) as z:
        z.write((json.dumps({"version": 1, "entities": entities, "energy": home["energy"], "zone": home["zone"], "starts": starts(run)}, ensure_ascii=False) + "\n").encode())
        for i, (mid, e) in enumerate(zip(numbers, entities)):
            lines = ["%d;%.1f%s;%s" % (i, t, "+%d" % dt if dt > 60 else "", s) for t, dt, s in states(run, mid, e["id"], since, reported)]
            if lines:
                z.write(("\n".join(lines) + "\n").encode())


if __name__ == "__main__":
    export(sys.argv[1] if len(sys.argv) > 1 else "/config", sys.stdout.buffer)
