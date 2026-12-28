"""Says Who: every device needs a witness. This file connects the engine (engine/, which knows nothing of Home Assistant) to the home."""

from pathlib import Path

import voluptuous as vol

from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import config_validation as cv, issue_registry as ir
from homeassistant.helpers.storage import Store
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN, FILES, PANEL
from .engine import __version__, words
from .examiner import Examiner

PLATFORMS = [Platform.BUTTON, Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


def _examiner(hass: HomeAssistant) -> Examiner | None:
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    return entries[0].runtime_data if entries else None


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """The files of the page, the service and what the page asks for: once for each start."""
    await hass.http.async_register_static_paths([StaticPathConfig(FILES, str(Path(__file__).parent / "frontend"), False)])
    websocket_api.async_register_command(hass, page)
    websocket_api.async_register_command(hass, ignore)

    async def run(call: ServiceCall) -> None:
        if examiner := _examiner(hass):
            await examiner.run()

    hass.services.async_register(DOMAIN, "run", run)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """The page in the sidebar, the sensors, the appointment for the night."""
    examiner = entry.runtime_data = Examiner(hass, entry)
    await examiner.start()
    await panel_custom.async_register_panel(
        hass, PANEL, "says-who-panel", sidebar_title="Says Who", sidebar_icon="mdi:account-voice", module_url=f"{FILES}/says-who.js?v={__version__}", config={"files": FILES, "version": __version__}, require_admin=True
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_changed))
    return True


async def _changed(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Leaves no page and no appointment behind."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    await entry.runtime_data.stop()
    frontend.async_remove_panel(hass, PANEL)
    return True


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Forgets everything it knew and takes its warnings away."""
    for name in (DOMAIN, f"{DOMAIN}.ignored"):
        await Store(hass, 1, name).async_remove()
    for domain, issue in list(ir.async_get(hass).issues):
        if domain == DOMAIN:
            ir.async_delete_issue(hass, DOMAIN, issue)


@websocket_api.websocket_command({vol.Required("type"): "says_who/page"})
@websocket_api.require_admin
@websocket_api.async_response
async def page(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Everything the page shows."""
    examiner = _examiner(hass)
    diagnosis, ignored = (examiner.diagnosis, set(examiner.ignored)) if examiner else (None, ())

    def prepare():
        return {"ui": words.Speaker().w["ui"], "page": words.page(diagnosis, ignored) if diagnosis else None}

    answer = await hass.async_add_executor_job(prepare)
    connection.send_result(msg["id"], {**answer, "running": bool(examiner and examiner.running), "error": examiner and examiner.error})


@websocket_api.websocket_command({vol.Required("type"): "says_who/ignore", vol.Required("keys"): [str], vol.Required("ignore"): bool})
@websocket_api.require_admin
@websocket_api.async_response
async def ignore(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """The button "Ignore" of a finding, and its undo."""
    if examiner := _examiner(hass):
        await examiner.ignore(msg["keys"], msg["ignore"])
    connection.send_result(msg["id"])
