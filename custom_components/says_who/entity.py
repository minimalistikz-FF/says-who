"""What the entities have in common."""

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN, UPDATED
from .examiner import Examiner


class SaysWhoEntity(Entity):
    """Changes when there is a new diagnosis."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, examiner: Examiner, key: str) -> None:
        self.examiner = examiner
        self._attr_translation_key = key
        self._attr_unique_id = f"{DOMAIN}_{key}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, DOMAIN)}, name="Says Who", entry_type=DeviceEntryType.SERVICE)

    async def async_added_to_hass(self) -> None:
        """Listen for news."""

        @callback
        def news(_event) -> None:
            self.async_write_ha_state()

        self.async_on_remove(self.hass.bus.async_listen(UPDATED, news))
