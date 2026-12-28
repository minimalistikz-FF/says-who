"""What a device is, from what it can do, and where it is. Both decide what it can swear to: who is in another room has seen nothing, whatever the numbers say."""
import numpy as np

EYES = {"motion", "occupancy", "presence", "moving", "sound", "vibration"}
PEOPLE = {"motion", "occupancy", "presence"}  # these see who is there: a sound or a vibration may come from anything
DOORS = {"door", "window", "opening", "garage_door"}
AIR = {"temperature", "humidity", "illuminance", "carbon_dioxide", "pm25", "pm10", "pressure", "atmospheric_pressure", "volatile_organic_compounds", "volatile_organic_compounds_parts"}
KINDS = (("cover", {"cover"}), ("climate", {"climate", "water_heater", "humidifier"}), ("lock", {"lock"}), ("robot", {"vacuum", "lawn_mower"}), ("eye", {"camera"}))
MACHINES = {"light", "switch", "cover", "climate", "appliance", "robot", "screen", "lock"}  # they do something with the current that they take, so what they say can be checked


def kind(h, entities):
    """What a device is, from what it can do. None = nothing to prove (networks, bridges, remotes, services)."""
    e = [h.entities[x] for x in entities]
    domains = {d for x in e for d in x.get("domains") or [x["id"].split(".")[0]]}
    main = [x for x in e if not x.get("category")]
    mine = {x["id"].split(".")[0] for x in main}
    classes, every = {x.get("class") for x in main}, {x.get("class") for x in e}
    if "device_tracker" in domains or every & {"data_rate", "data_size"} or any(x.get("via") == e[0]["device"] for x in h.entities.values()) or "permit_join" in str(entities):
        return None  # routers and bridges: if they fall, everybody notices
    for k, d in KINDS:
        if domains & d and (k == "eye" or mine & d):
            return k
    # the entity that has the name of the device says what it is: a fridge has a light, but it is not called like the light
    head = {x["id"].split(".")[0] for x in main if x["name"] in (x.get("device_name"), x["id"]) or x["name"].lower() == h.name(x["id"]).lower()}
    if "light" in head or mine == {"light"}:
        return "light"
    if "media_player" in mine:
        used = any(np.sum(np.isin(h.periods(x["id"])[2], ("off", "standby"))) >= 3 for x in main if x["id"].startswith("media_player."))
        return "screen" if used else None
    if classes & (EYES | DOORS) and not mine & {"switch", "select", "light"}:
        return "eye"
    if head & {"switch", "fan", "valve", "siren"}:
        return "switch"
    if ("enum" in every or "select" in mine) and mine & {"switch", "select", "number", "binary_sensor"}:
        return "appliance"
    if mine & {"switch", "fan", "valve", "siren", "light"}:
        return "light" if "light" in mine else None if "connectivity" in classes else "switch"  # a modem has a switch too, and nobody commands it
    if classes & {"power", "energy", "voltage", "current", "water", "gas"}:
        return "meter"
    if classes & AIR:
        return "lux" if classes & AIR == {"illuminance"} else "air"
    return None


def kind_of(h, eid):
    """The kind of the device behind an entity."""
    k = h.entities[eid].get("device")
    if k not in h.kinds:
        h.kinds[k] = kind(h, [e for e, d in h.entities.items() if d.get("device") == k and len(h.history(e)[0])]) if k else None
    return h.kinds[k]


def same_room(h, *entities):
    """Are they in the same room? Only if somebody said so in Home Assistant: a home does not tell where its things are."""
    rooms = {h.entities[e].get("area") for e in entities}
    return len(rooms) == 1 and bool(rooms.pop())
