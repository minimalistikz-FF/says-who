"""Adding the integration: three settings, all with a good default."""

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers.selector import BooleanSelector, NumberSelector, NumberSelectorConfig, TimeSelector

from .const import DAYS, DEFAULTS, DOMAIN, REPAIRS, TIME


def _form(values: dict) -> vol.Schema:
    values = {**DEFAULTS, **values}
    return vol.Schema(
        {
            vol.Required(DAYS, default=values[DAYS]): vol.All(NumberSelector(NumberSelectorConfig(min=7, max=90, step=1, mode="box", unit_of_measurement="days")), vol.Coerce(int)),
            vol.Required(TIME, default=values[TIME]): TimeSelector(),
            vol.Required(REPAIRS, default=values[REPAIRS]): BooleanSelector(),
        }
    )


class SaysWhoConfigFlow(ConfigFlow, domain=DOMAIN):
    """One page and that is all."""

    VERSION = 1

    async def async_step_user(self, user_input: dict | None = None) -> ConfigFlowResult:
        """The only step."""
        if user_input is None:
            return self.async_show_form(step_id="user", data_schema=_form({}))
        return self.async_create_entry(title="Says Who", data={}, options=user_input)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """The same page, later."""
        return SaysWhoOptionsFlow(config_entry)


class SaysWhoOptionsFlow(OptionsFlow):
    """Change the settings."""

    def __init__(self, entry: ConfigEntry) -> None:
        self.entry = entry

    async def async_step_init(self, user_input: dict | None = None) -> ConfigFlowResult:
        """The only step."""
        if user_input is None:
            return self.async_show_form(step_id="init", data_schema=_form(dict(self.entry.options)))
        return self.async_create_entry(data=user_input)
