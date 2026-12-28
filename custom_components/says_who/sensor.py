"""Four numbers for dashboards and automations."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .engine import words
from .entity import SaysWhoEntity


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddEntitiesCallback) -> None:
    """What does not work, what is worth a look, what is confirmed, and when it was checked."""
    examiner = entry.runtime_data
    add([Found(examiner, "broken", "fault"), Found(examiner, "to_check", "warning"), Witnessed(examiner, "witnessed"), Asked(examiner, "last_diagnosis")])


class Found(SaysWhoEntity, SensorEntity):
    """How many devices have a problem of one kind, without those that somebody ignores: the numbers of the page."""

    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, examiner, key: str, state: str) -> None:
        super().__init__(examiner, key)
        self.state_of = state

    @property
    def _found(self) -> list | None:
        d = self.examiner.diagnosis
        return None if d is None else [q for q in words.issues(d, self.examiner.ignored) if q["state"] == self.state_of and not q["ignored"]]

    @property
    def native_value(self) -> int | None:
        return None if self._found is None else len(self._found)

    @property
    def extra_state_attributes(self) -> dict:
        return {"devices": sorted({name for q in self._found or [] for name in q["findings"][0]["names"][:3]})}


class Witnessed(SaysWhoEntity, SensorEntity):
    """How many devices somebody has seen working."""

    _attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self) -> int | None:
        d = self.examiner.diagnosis
        return d and d["seen"]

    @property
    def extra_state_attributes(self) -> dict:
        d = self.examiner.diagnosis or {}
        return {"devices": d.get("known"), "known_within_a_week": d.get("week")}


class Asked(SaysWhoEntity, SensorEntity):
    """When the last diagnosis was made."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    @property
    def native_value(self):
        d = self.examiner.diagnosis
        return dt_util.utc_from_timestamp(d["end"]) if d else None
