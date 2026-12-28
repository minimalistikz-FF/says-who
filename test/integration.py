"""Runs the integration in a real, throwaway Home Assistant that has lived for two weeks in an invented home (fake_house.py). No network needed.

    docker run --rm --init --network none -v "$PWD:/w:ro" --entrypoint python3 ghcr.io/home-assistant/home-assistant:stable /w/test/integration.py

DB_URL chooses another database for the recorder (MariaDB, PostgreSQL). With --stay it does not stop at the end, to look at the page with a browser.
"""
import asyncio
import json
import logging
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time
import traceback

REPO = Path(__file__).resolve().parents[1]
CONFIGURATION = """
homeassistant: {name: Test, unit_system: metric, time_zone: Europe/Amsterdam, latitude: 0, longitude: 0, elevation: 0}
logger: {default: warning, logs: {custom_components.says_who: debug}}
recorder: {commit_interval: 1%s}
frontend:
"""


STAY = "--stay" in sys.argv
EXAMPLE = next(q for q in re.findall(r"```yaml\n(.*?)```", (REPO / "docs/install.md").read_text(encoding="utf-8"), re.S) if q.startswith("automation:"))  # the one of the guide must work


class Complaints(logging.Handler):
    """Errors of ours, or caused by us."""

    def __init__(self):
        super().__init__(logging.WARNING)
        self.heard = []

    def emit(self, record):
        trace = "".join(traceback.format_exception(*record.exc_info)) if record.exc_info else ""
        text = f"{record.levelname} {record.name}: {record.getMessage()} {trace[-900:]}"
        if "says_who" in text and "has not been tested by Home Assistant" not in text or record.name.startswith("asyncio"):
            self.heard.append(text)


class Test:
    def __init__(self, hass):
        self.hass, self.good = hass, []

    def check(self, what, good, detail=None):
        self.good.append(bool(good))
        print(("ok    " if good else "FAIL  ") + what + ("" if good or detail is None else f"  {str(detail)[:1500]}"), flush=True)

    async def move_in(self, entry):
        """The invented home, in the registries and in the database of this Home Assistant."""
        from homeassistant.components.recorder import get_instance
        from homeassistant.components.recorder.db_schema import RecorderRuns, StateAttributes, States, StatesMeta
        from homeassistant.components.recorder.util import session_scope
        from homeassistant.const import EntityCategory
        from homeassistant.helpers import area_registry as ar, device_registry as dr, entity_registry as er
        from homeassistant.util import dt as dt_util
        from sqlalchemy import insert

        from engine.diagnose import diagnose
        from engine.house import set_zone
        from fake_house import DAY, FakeHouse

        home = FakeHouse(17, ("light_dies", "eye_dead", "plug_lies", "fridge_stops"), days=14, rich=True, language="en", meter=True, now=time.time() - 60)
        self.silent, _ = home.new("sensor", None, "Old meter", *home.series[home.meter], cls="power", unit="W", kind="measurement")
        home.restart(home.t1 - 4 * DAY)
        home.take_out(self.silent, home.t1 - 4 * DAY)
        areas = {name: ar.async_get(self.hass).async_create(name).id for name in home.rooms}
        devices, entities = {}, er.async_get(self.hass)
        for e in home.entities:
            if e["device"] not in devices:
                d = dr.async_get(self.hass).async_get_or_create(config_entry_id=entry.entry_id, identifiers={("fake", e["device"])}, name=e["device_name"])
                dr.async_get(self.hass).async_update_device(d.id, area_id=areas.get(e.get("area")))
                devices[e["device"]] = d.id
            domain, name = e["id"].split(".")
            entities.async_get_or_create(domain, e["platform"], e["id"], suggested_object_id=name, device_id=devices[e["device"]], original_device_class=e["class"],
                                         entity_category=EntityCategory(e["category"]) if e["category"] else None)
        more = {"cover": ("current_position",), "climate": ("hvac_action", "current_temperature"), "light": ("brightness",)}

        def write():
            with session_scope(hass=self.hass) as session:
                known, rows = {}, []
                session.add_all(RecorderRuns(start=dt_util.utc_from_timestamp(t), end=dt_util.utc_from_timestamp(t + 60)) for t in home.starts)
                for e in home.entities:
                    meta = StatesMeta(entity_id=e["id"])
                    session.add(meta)
                    session.flush()
                    base = {k: v for k, v in (("friendly_name", e["name"]), ("device_class", e["class"]), ("unit_of_measurement", e["unit"]), ("state_class", e["kind"])) if v}
                    for t, s in zip(*home.series[e["id"]]):
                        value, *rest = str(s).split("~")
                        text = json.dumps({**base, **dict(zip(more.get(e["id"].split(".")[0], ()), rest))})
                        if text not in known:
                            attributes = StateAttributes(shared_attrs=text, hash=hash(text) % 2**31)
                            session.add(attributes)
                            session.flush()
                            known[text] = attributes.attributes_id
                        rows.append(dict(metadata_id=meta.metadata_id, state=value, attributes_id=known[text], last_updated_ts=float(t), last_reported_ts=float(t), origin_idx=0))
                    session.commit()  # little by little: the recorder has its own things to write
                for i in range(0, len(rows), 5000):
                    session.execute(insert(States), rows[i: i + 5000])
                    session.commit()
                return len(rows)
        print("      %d states written" % await get_instance(self.hass).async_add_executor_job(write), flush=True)
        if hasattr(dr.async_get(self.hass), "async_get_or_create_child"):  # a device inside another one, new in 2026
            first = next(iter(devices.values()))
            dr.async_get(self.hass).async_get_or_create_child(config_entry_id=entry.entry_id, parent_device_id=first, identifiers={("fake", "child")}, name="Child")
            self.check("devices inside other devices are read too", any(d["parent_device_id"] == first for d in entry.runtime_data._registries()["devices"]))

        def straight():  # what the engine says without Home Assistant in the middle
            set_zone("Europe/Amsterdam")
            return diagnose(home.house())
        return home, await self.hass.async_add_executor_job(straight)

    async def ask(self, token, *questions):
        """What a browser would do: a websocket with a token."""
        import aiohttp

        async with aiohttp.ClientSession() as session, session.ws_connect(f"ws://127.0.0.1:{self.hass.http.server_port}/api/websocket", max_msg_size=0) as ws:
            await ws.receive_json()
            await ws.send_json({"type": "auth", "access_token": token})
            await ws.receive_json()
            out = []
            for i, q in enumerate(questions, 1):
                await ws.send_json({"id": i, **(q if isinstance(q, dict) else {"type": q})})
                out.append(await ws.receive_json())
            async with session.get(f"http://127.0.0.1:{self.hass.http.server_port}/says_who_files/says-who.js") as r:
                out.append((r.status, await r.text()))
            return out

    async def token(self, group):
        user = await self.hass.auth.async_create_user(group, group_ids=[group])
        return self.hass.auth.async_create_access_token(await self.hass.auth.async_create_refresh_token(user, client_id="http://127.0.0.1/"))

    async def go(self):
        from homeassistant.helpers import issue_registry as ir

        hass, check = self.hass, self.check
        flow = await hass.config_entries.flow.async_init("says_who", context={"source": "user"})
        check("it can be added, and asks for its settings", flow["type"] == "form" and not flow["errors"], flow)
        flow = await hass.config_entries.flow.async_configure(flow["flow_id"], {"days": 20, "time": "03:40:00", "repairs": True})
        check("it is added", flow["type"] == "create_entry", flow)
        await hass.async_block_till_done()
        entry = hass.config_entries.async_entries("says_who")[0]
        check("it is running", entry.state.value == "loaded", entry.state)
        check("its page is in the sidebar", "says-who" in hass.data["frontend_panels"], list(hass.data["frontend_panels"]))
        check("no diagnosis yet, and it says so", hass.states.get("sensor.says_who_not_working").state == "unknown", [s.entity_id for s in hass.states.async_all() if "says_who" in s.entity_id])
        home, expected = await self.move_in(entry)

        late, stop = [], asyncio.Event()

        async def heart():
            while not stop.is_set():
                t = time.monotonic()
                await asyncio.sleep(0.02)
                late.append(time.monotonic() - t - 0.02)
        beat = asyncio.create_task(heart())
        t = time.monotonic()
        await hass.services.async_call("says_who", "run", blocking=True)
        took = time.monotonic() - t
        stop.set()
        await beat
        examiner = entry.runtime_data
        check("the diagnosis is made", examiner.diagnosis is not None and examiner.error is None, examiner.error)
        if examiner.diagnosis is None:
            return
        check("Home Assistant did not notice: %.1f s of work, never late by more than %.2f s" % (took, max(late)), max(late) < 0.7, sorted(late)[-3:])
        d = examiner.diagnosis
        kept = {name: Path(hass.config.path(".storage", name)) for name in ("says_who", "says_who.ignored", "says_who.memory")}
        main, learned = await hass.async_add_executor_job(lambda: [kept[name].read_text(encoding="utf-8") for name in ("says_who", "says_who.memory")])
        memory = json.loads(learned)["data"]
        check("what it learned is put aside for tomorrow: %d pairs, %d kB" % (len(memory["pairs"]), len(learned) // 1000), len(memory["pairs"]) > 5 and "memory" not in d and "memory" not in json.loads(main)["data"], memory)
        check("no check stumbled", not [f for f in d["findings"] if f["state"] == "error"], [f["values"] for f in d["findings"] if f["state"] == "error"])
        # a minute has passed, and a witness on the edge may have changed its mind
        found, wanted = ({(f["code"], f["state"], *f["about"]) for f in x["findings"]} for x in (d, expected))
        check("it finds what the engine alone finds: %d things, %d of them wrong" % (len(found), len([f for f in found if f[1] in ("fault", "warning")])), found == wanted and found, sorted(found ^ wanted))
        check("and the same witnesses", abs(d["seen"] - expected["seen"]) < 2 and abs(d["links"] - expected["links"]) < 3, [(x["seen"], x["links"], x["entities"], x["states"]) for x in (d, expected)])
        check("who was taken out of the recorder is left alone", d["left_out"] == 1 and not [f for f in d["findings"] if self.silent in f["about"]], (d["left_out"], [f for f in d["findings"] if self.silent in f["about"]]))
        check("the motion sensor that went blind is among them", ("blind", "warning", *[v["entity"] for v in home.truth if v["code"] == "eye_dead"]) in found, sorted(found))
        def numbers():
            return [hass.states.get("sensor.says_who_" + k).state for k in ("not_working", "worth_a_look", "confirmed")]

        def repairs():
            return [i for (domain, _), i in ir.async_get(hass).issues.items() if domain == "says_who"]
        broken, odd = (sum(q["state"] == s for q in d["issues"]) for s in ("fault", "warning"))
        check("the sensors say the same: %d not working, %d worth a look" % (broken, odd), broken and odd and numbers() == [str(broken), str(odd), str(d["seen"])], numbers())
        sent = []
        hass.services.async_register("notify", "notify", lambda call: sent.append(call.data))
        for state, names in (("unavailable", []), ("0", []), ("1", ["Freezer"]), ("0", [])):  # a restart, a fault, and its solution: one message
            hass.states.async_set("sensor.says_who_not_working", state, {"devices": names})
            await hass.async_block_till_done()
        check("the automation of the guide sends one message", [q["message"] for q in sent] == ["Freezer"], sent)
        hass.bus.async_fire("says_who_updated")  # the sensor says its own number again
        await hass.async_block_till_done()
        faults = sum(f["state"] == "fault" for f in d["findings"])
        check("only what does not work is among the repairs, in words", len(repairs()) == faults and all(all(i.translation_placeholders.values()) and "{" not in "".join(i.translation_placeholders.values()) for i in repairs()), (len(repairs()), faults))
        admin = await self.token("system-admin")
        page, other, script = await self.ask(admin, "says_who/page", "says_who/nothing")
        check("the page gets its data", page["success"] and page["result"]["page"]["known"] == d["known"] and not page["result"]["running"], str(page)[:300])
        check("the page gets its script", script[0] == 200 and "says-who-panel" in script[1], script[0])
        first = page["result"]["page"]["issues"][0]
        _, page, _ = await self.ask(admin, {"type": "says_who/ignore", "keys": first["keys"], "ignore": True}, "says_who/page")
        await hass.async_block_till_done()
        listed = page["result"]["page"]["issues"]
        check("what is ignored goes to the end, and away from the numbers and the repairs", first["state"] == "fault" and listed[-1]["ignored"] and listed[-1]["title"] == first["title"] and numbers()[0] == str(broken - 1) and len(repairs()) < faults, (first["title"], [(q["title"], q["ignored"]) for q in listed], numbers(), len(repairs())))
        await hass.services.async_call("says_who", "run", blocking=True)
        check("and is still ignored the day after", set(first["keys"]) <= set(examiner.ignored) and numbers()[0] == str(broken - 1), (examiner.ignored, numbers()))
        await self.ask(admin, {"type": "says_who/ignore", "keys": first["keys"], "ignore": False})
        await hass.async_block_till_done()
        check("or comes back on request", not examiner.ignored and numbers()[0] == str(broken) and len(repairs()) == faults, (examiner.ignored, numbers()))
        refused, also, _ = await self.ask(await self.token("system-users"), "says_who/page", {"type": "says_who/ignore", "keys": first["keys"], "ignore": True})
        check("only administrators see it", not refused["success"] and not also["success"] and not examiner.ignored, str(refused)[:200])
        from custom_components.says_who.diagnostics import async_get_config_entry_diagnostics

        report = json.dumps(await async_get_config_entry_diagnostics(hass, entry))
        check("the file for problem reports has no names", len(report) > 2000 and not [e["name"] for e in home.entities if e["name"] in report or e["id"] in report], report[:300])
        options = await hass.config_entries.options.async_init(entry.entry_id)
        options = await hass.config_entries.options.async_configure(options["flow_id"], {"days": 30, "time": "04:10:00", "repairs": False})
        await hass.async_block_till_done()
        check("the settings change, and the repairs go away on request", entry.options["days"] == 30 and not [1 for domain, _ in ir.async_get(hass).issues if domain == "says_who"], options)
        check("after a restart the last diagnosis is still there", entry.runtime_data is not examiner and entry.runtime_data.diagnosis["seen"] == d["seen"])
        if STAY:
            return
        await hass.config_entries.async_remove(entry.entry_id)
        await hass.async_block_till_done()
        check("removed: no page, no diagnosis, no sensors", "says-who" not in hass.data["frontend_panels"] and not [name for name, path in kept.items() if path.exists()] and not [s for s in hass.states.async_all("sensor") if "says_who" in s.entity_id])


def main():
    from homeassistant import bootstrap
    from homeassistant.__main__ import main as home_assistant

    sys.path.insert(0, str(REPO / "test"))
    config = Path(tempfile.mkdtemp())
    url = os.environ.get("DB_URL")
    (config / "configuration.yaml").write_text(CONFIGURATION % (f", db_url: '{url}'" if url else "") + EXAMPLE)
    if STAY:  # nobody has to answer the questions of the first start
        (config / ".storage").mkdir()
        (config / ".storage/onboarding").write_text(json.dumps({"version": 4, "minor_version": 1, "key": "onboarding", "data": {"done": ["user", "core_config", "analytics", "integration"]}}))
    shutil.copytree(REPO / "custom_components", config / "custom_components", ignore=shutil.ignore_patterns("__pycache__"))
    sys.path.insert(0, str(config))
    sys.path.insert(1, str(config / "custom_components/says_who"))  # fake_house.py looks for "engine"
    setup = bootstrap.async_setup_hass
    passed = config / "passed"

    async def with_test(*x, **k):
        hass = await setup(*x, **k)
        complaints = Complaints()
        logging.getLogger().addHandler(complaints)

        async def go():
            from homeassistant.core import CoreState

            test = Test(hass)
            try:
                while hass.state is not CoreState.running:
                    await asyncio.sleep(0.2)
                await asyncio.wait_for(test.go(), 240)
            except Exception as error:  # noqa: BLE001
                traceback.print_exc()
                test.check("the test got to the end", False, repr(error))
            test.check("nothing to complain about", not complaints.heard, complaints.heard)
            if all(test.good):
                passed.write_text("yes")
            if STAY:
                print("TOKEN", json.dumps({"access_token": await test.token("system-admin")}), flush=True)
                await asyncio.sleep(1500)
            await hass.async_stop()

        asyncio.get_running_loop().create_task(go())
        return hass

    bootstrap.async_setup_hass = with_test
    sys.argv = ["hass", "-c", str(config), "--skip-pip"]
    home_assistant()
    print("\nall good" if passed.exists() else "\nsomething failed")
    sys.stdout.flush()
    os._exit(0 if passed.exists() else 1)


if __name__ == "__main__":
    main()
