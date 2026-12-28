"""Asks the engine for a diagnosis every night, keeps the last one and tells the home about it."""

import asyncio
from datetime import timedelta
import json
import logging
import os
from pathlib import Path
import sys
import time

from homeassistant.components.recorder import get_instance
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers import area_registry as ar, device_registry as dr, entity_registry as er, issue_registry as ir
from homeassistant.helpers.event import async_call_later, async_track_time_change
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util, slugify

from .const import DAYS, DEFAULTS, DOMAIN, KEPT, REPAIRS, TIME, UPDATED
from .engine import words
from .engine.diagnose import FORMAT
from .engine.export import NEVER

LOG = logging.getLogger(__name__)
LIMIT = 1800  # seconds: a small computer with a long history takes a few minutes
FIRST = 120  # seconds after the start, the very first time
FORGET = 7 * 86400  # seconds: what was ignored, solved, and comes back after a week is news
KNOWN = ("friendly_name", "device_class", "unit_of_measurement", "state_class", "entity_id", "current_position", "hvac_action", "current_temperature", "brightness")  # the attributes that the engine reads


class Examiner:
    """One for the home."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass, self.settings = hass, {**DEFAULTS, **entry.options}
        self.store, self.aside, self.learned = (Store(hass, 1, name) for name in KEPT)
        self.diagnosis: dict | None = None
        self.ignored: dict[str, float] = {}  # the keys of the findings that somebody does not want to hear about, and when each was last found
        self.running, self.error = False, None
        self._process: asyncio.subprocess.Process | None = None
        self._undo: list[CALLBACK_TYPE] = []

    async def start(self) -> None:
        """The last diagnosis comes back; if there is none, the first one starts by itself."""
        saved = await self.store.async_load()
        self.diagnosis = saved if saved and saved.get("format") == FORMAT else None  # an older version answered in another way: ask again
        self.ignored = await self.aside.async_load() or {}
        at = dt_util.parse_time(self.settings[TIME]) or dt_util.parse_time(DEFAULTS[TIME])
        self._undo.append(async_track_time_change(self.hass, self._night, hour=at.hour, minute=at.minute, second=at.second))
        if self.diagnosis is None:

            @callback
            def begin(hass: HomeAssistant) -> None:
                self._undo.append(async_call_later(hass, timedelta(seconds=FIRST), self._night))

            self._undo.append(async_at_started(self.hass, begin))
        else:
            await self._tell()

    async def stop(self) -> None:
        for undo in self._undo:
            undo()
        self._undo.clear()
        if self._process and self._process.returncode is None:
            self._process.kill()

    async def _night(self, _now) -> None:
        await self.run()

    def _registries(self) -> dict:
        """What the engine needs to know about entities, devices and areas: the same fields that Home Assistant keeps in its files."""
        entities, devices, areas = er.async_get(self.hass), dr.async_get(self.hass), ar.async_get(self.hass)
        every = [*devices.devices, *getattr(devices, "child_devices", ())]  # the devices themselves, or their ids in older versions
        return {
            "entities": [
                {"entity_id": e.entity_id, "device_id": e.device_id, "platform": e.platform, "area_id": e.area_id, "disabled_by": e.disabled_by, "entity_category": e.entity_category, "device_class": e.device_class,
                 "original_device_class": e.original_device_class}
                for e in entities.entities.values()
            ],
            "devices": [
                {"id": d.id, "name": d.name, "name_by_user": d.name_by_user, "area_id": d.area_id, "parent_device_id": parent, "via_device_id": None if parent else d.via_device_id, "entry_type": None if parent else d.entry_type}
                for d, parent in ((d, getattr(d, "parent_device_id", None)) for d in (devices.async_get(d) if isinstance(d, str) else d for d in every))
            ],
            "areas": [{"id": a.id, "name": a.name} for a in areas.async_list_areas()],
        }

    def _still(self) -> dict:
        """Who has not changed for days may no longer be in the database: only Home Assistant knows how it is."""
        return {
            s.entity_id: {"state": s.state, "at": s.last_updated.timestamp(), **{k: s.attributes[k] for k in KNOWN if isinstance(s.attributes.get(k), (str, int, float, list, tuple))}}
            for s in self.hass.states.async_all() if s.domain not in NEVER and time.time() - s.last_updated.timestamp() > 86400
        }

    async def run(self) -> None:
        """A process of its own, with the lowest priority: Home Assistant goes on as if nothing happened, and the memory comes back at the end."""
        if self.running:
            return
        self.running, self.error = True, None
        self.hass.bus.async_fire(UPDATED)
        try:
            recorder = get_instance(self.hass)
            await recorder.async_block_till_done()  # what happened until now is in the database
            energy = await self.hass.async_add_executor_job(self._energy)
            before = {"memory": await self.learned.async_load()}  # the evidence that the recorder has already forgotten, and what was wrong yesterday
            if self.diagnosis:
                before.update(end=self.diagnosis["end"], findings=[f for f in self.diagnosis["findings"] if f["state"] in ("fault", "warning")])
            question = {"database": recorder.engine.url.render_as_string(hide_password=False), "home": {**self._registries(), "energy": energy, "now": self._still()}, "days": self.settings[DAYS], "zone": self.hass.config.time_zone, "before": before}
            self._process = await asyncio.create_subprocess_exec(
                sys.executable, str(Path(__file__).parent), "--answer", stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, env=self._environment()
            )
            async with asyncio.timeout(LIMIT):
                out, wrong = await self._process.communicate(json.dumps(question).encode())
            if self._process.returncode:
                raise RuntimeError(wrong.decode(errors="replace").strip()[-1500:] or f"stopped with code {self._process.returncode}")
            answer = await self.hass.async_add_executor_job(json.loads, out)
            memory, self.diagnosis = answer.pop("memory"), answer  # the page has no use for the memory
            for finding in self.diagnosis["findings"]:
                if finding["state"] == "error":
                    LOG.warning("The check %s did not work in this home, the others did. Please report it: %s", finding["code"], finding["values"]["error"])
            await self.store.async_save(self.diagnosis)
            await self.learned.async_save(memory)
            now, here = time.time(), {finding.get("key") for finding in self.diagnosis["findings"]}
            await self._put_aside({k: now if k in here else t for k, t in self.ignored.items() if k in here or now - t < FORGET})
            await self._tell()
        except Exception as error:  # noqa: BLE001 - whatever happens, the home goes on
            if self._process and self._process.returncode is None:
                self._process.kill()
            self.error = str(error).strip().splitlines()[-1].removeprefix("ValueError: ") if str(error).strip() else type(error).__name__
            LOG.error("No diagnosis this time: %s", error)
        finally:
            self.running, self._process = False, None
            self.hass.bus.async_fire(UPDATED)

    async def ignore(self, keys: list[str], yes: bool) -> None:
        """Somebody does not want to hear about these findings any more, or changed their mind. A worse one has another key, and is heard."""
        await self._put_aside({**self.ignored, **dict.fromkeys(keys, time.time())} if yes else {k: t for k, t in self.ignored.items() if k not in keys})
        if self.diagnosis:
            await self._tell()
        self.hass.bus.async_fire(UPDATED)

    async def _put_aside(self, ignored: dict[str, float]) -> None:
        if ignored != self.ignored:
            self.ignored = ignored
            await self.aside.async_save(ignored)

    def _energy(self) -> dict:
        try:
            return json.loads(Path(self.hass.config.path(".storage", "energy")).read_text(encoding="utf-8"))["data"]
        except (OSError, KeyError, ValueError):
            return {}

    @staticmethod
    def _environment() -> dict:
        return {**os.environ, "PYTHONPATH": os.pathsep.join(p for p in sys.path if p), "PYTHONIOENCODING": "utf-8"}  # numpy may live among the packages of Home Assistant

    async def _tell(self) -> None:
        """What does not work goes among the repairs. What is solved, or ignored, goes away by itself. What is only worth a look stays in the page."""
        found = [f for q in words.issues(self.diagnosis, self.ignored) if not q["ignored"] for f in q["findings"] if f["state"] == "fault"] if self.settings[REPAIRS] else []
        said = await self.hass.async_add_executor_job(lambda: [(f, words.Speaker(self.diagnosis.get("zone")).finding(f)) for f in found])
        now = {}
        for finding, text in said:
            now[f"{finding['code']}_{slugify(finding['about'][0])}"] = text
        for domain, issue in list(ir.async_get(self.hass).issues):
            if domain == DOMAIN and issue not in now:
                ir.async_delete_issue(self.hass, DOMAIN, issue)
        for issue, text in now.items():
            ir.async_create_issue(
                self.hass, DOMAIN, issue, is_fixable=False, severity=ir.IssueSeverity.ERROR, translation_key="finding",
                translation_placeholders={"title": text["title"], "text": text["text"], "advice": text["do"]},
            )
