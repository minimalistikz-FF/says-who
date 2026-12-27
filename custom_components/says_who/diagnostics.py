"""What to attach to a problem report: numbers and codes, never the name of a room, a device or an entity."""

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .engine import __version__


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ConfigEntry) -> dict:
    """The last diagnosis without names."""
    d = entry.runtime_data.diagnosis or {}
    return {
        "version": __version__,
        "settings": dict(entry.options),
        "error": bool(entry.runtime_data.error),
        **{k: d.get(k) for k in ("days", "entities", "states", "left_out", "every", "tried", "links", "seen", "known", "week")},
        "meter": bool(d.get("meter")),
        "findings": [{"code": f["code"], "state": f["state"], "kind": f["kind"], "numbers": {k: v for k, v in f["values"].items() if isinstance(v, (int, float))}, **({"error": f["values"]["error"]} if f["state"] == "error" else {})} for f in d.get("findings", [])],
        "devices": [{"kind": v["kind"], "state": v["state"], "days": v["days"], "used": v["used"], "witnesses": [{k: w[k] for k in ("role", "how", "n", "hit", "chance", "value")} for w in v["witnesses"][:3]]} for v in d.get("devices", {}).values()],
    }
