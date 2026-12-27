"""Four numbers for dashboards and automations."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .entity import SaysWhoEntity


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddEntitiesCallback) -> None:
    """Broken, to check, with a witness, and when it was asked."""
    examiner = entry.runtime_data
    add([Found(examiner, "broken", "fault"), Found(examiner, "to_check", "warning"), Witnessed(examiner, "witnessed"), Asked(examiner, "last_diagnosis")])


class Found(SaysWhoEntity, SensorEntity):
    """How many findings of one kind, and about what."""

    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, examiner, key: str, state: str) -> None:
        super().__init__(examiner, key)
        self.state_of = state

    @property
    def _found(self) -> list | None:
        d = self.examiner.diagnosis
        return None if d is None else [f for f in d["findings"] if f["state"] == self.state_of]

    @property
    def native_value(self) -> int | None:
        return None if self._found is None else len(self._found)

    @property
    def extra_state_attributes(self) -> dict:
        return {"devices": sorted({name for f in self._found or [] for name in f["names"][:3]})}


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
