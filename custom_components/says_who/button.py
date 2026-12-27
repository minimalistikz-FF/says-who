"""A button to ask right now."""

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import SaysWhoEntity


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddEntitiesCallback) -> None:
    """Only one."""
    add([Run(entry.runtime_data, "run")])


class Run(SaysWhoEntity, ButtonEntity):
    """The same as the service says_who.run."""

    async def async_press(self) -> None:
        """Ask."""
        await self.examiner.run()
