# Install and use

- [Install](#install)
- [The first day](#the-first-day)
- [Settings](#settings)
- [Keep more history](#keep-more-history)
- [Get more witnesses](#get-more-witnesses)
- [Tell me when something breaks](#tell-me-when-something-breaks)
- [From the command line](#from-the-command-line)
- [When something goes wrong](#when-something-goes-wrong)
- [Update and remove](#update-and-remove)

## Install

You need Home Assistant 2024.10 or newer, with its recorder on (it is, unless you switched it off).

**With HACS.** [Open this repository in your Home Assistant](https://my.home-assistant.io/redirect/hacs_repository/?owner=minimalistikz-FF&repository=says-who&category=integration), download it and restart. If the link does not work for you:

- Home Assistant 2026.11 or newer, where HACS is called Marketplace: *Settings → Marketplace → Add from link*, paste `https://github.com/minimalistikz-FF/says-who`.
- Before: *HACS → the three dots → Custom repositories*, paste the same address and choose *Integration*.

**By hand.** Copy the folder [custom_components/says_who](../custom_components/says_who) of this repository into the `custom_components` folder next to your `configuration.yaml`, and restart.

**Then add it:** [Add Says Who](https://my.home-assistant.io/redirect/config_flow_start/?domain=says_who), or *Settings → Devices & services → Add integration → Says Who*.

## The first day

The first diagnosis starts by itself two minutes after you add the integration. After that there is one every night. The page is called **Says Who**, in the sidebar, and only administrators see it.

Expect three kinds of surprises:

1. **Something that has been broken for weeks.** Go and look.
2. **Something wrong in Home Assistant, not in the home:** a lamp in the wrong room, a plug that needs calibration, a device that you threw away a year ago.
3. **Many devices that nobody can vouch for.** It is normal, most homes are like that. Look at *What one more sensor would change*, and at [how to get more witnesses](#get-more-witnesses).

## Settings

*Settings → Devices & services → Says Who → Configure.*

| | | |
| --- | --- | --- |
| **History to read** | 30 days | from 7 to 90. It cannot go back further than your recorder does |
| **Every night at** | 03:40 | when the home sleeps |
| **Show what it finds among the repairs** | yes | the page and the sensors work also without |

What it adds to Home Assistant:

| | |
| --- | --- |
| `sensor.says_who_broken` | how many findings are faults. The attribute `devices` has their names |
| `sensor.says_who_to_check` | how many deserve a look, with the same attribute |
| `sensor.says_who_with_a_witness` | how many devices somebody has seen working. Attributes: `devices` (all of them) and `known_within_a_week` |
| `sensor.says_who_last_diagnosis` | when |
| the button *Ask now*, or the action `says_who.run` | a new diagnosis without waiting for the night |

## Keep more history

Home Assistant forgets after 10 days, unless you tell it otherwise. With 10 days Says Who works, but it needs to see each device work enough times: in 10 days a blind moves 20 times, a dishwasher maybe 6. With 30 days it finds more links, and it is more precise about the day when something broke.

In `configuration.yaml`:

```yaml
recorder:
  purge_keep_days: 30
```

The database grows by about the same proportion. If you leave entities out of the recorder, Says Who does not see them: keep at least the lights, the covers, the plugs, the motion sensors and the power of the whole home.

## Get more witnesses

In order of how much they usually change:

1. **A meter for the whole home** that reports often. Every 5 or 10 seconds it feels lamps of a few watts, every 60 seconds only the big loads. If your meter has a setting for how often it reports, or for the smallest change that it reports, that is the best thing you can do for free.
2. **Rooms.** Put each device in its area. Without areas Says Who cannot tell you that a lamp is in the wrong room, nor where a light sensor is worth it.
3. **A light sensor** in the rooms with small lamps. Choose one that reports by itself when the light changes. Many motion sensors measure light only when they see somebody: they are poor witnesses for a lamp.
4. **Move things one at a time, now and then.** Two lamps that always go on together are one lamp for whoever watches from outside. A few uses alone are enough to tell them apart.

## Tell me when something breaks

What it finds is already among the repairs. If you also want a message on your phone, change `notify.notify` to your own and copy this:

```yaml
automation:
  - alias: Tell me what broke
    triggers:
      - trigger: state
        entity_id: sensor.says_who_broken
        not_from: ["unknown", "unavailable"]
        not_to: ["unknown", "unavailable"]
    conditions: "{{ trigger.to_state.state | int > trigger.from_state.state | int }}"
    actions:
      - action: notify.notify
        data:
          title: Something broke
          message: "{{ state_attr('sensor.says_who_broken', 'devices') | join(', ') }}"
```

## From the command line

The engine knows nothing of Home Assistant, and works alone with Python 3.9 or newer and numpy. It writes the same page in a file, `says-who.html`.

```
git clone https://github.com/minimalistikz-FF/says-who
cd says-who
python says_who.py --demo             an invented home; --demo 7 is another one
python says_who.py /config            yours: the folder with configuration.yaml
```

If Home Assistant runs on another computer, take the data first and read them where you like. This works with the default database, SQLite:

```
ssh server 'docker exec -i homeassistant python3 - /config' < custom_components/says_who/engine/export.py > home.says
python says_who.py home.says
```

`home.says` holds the names and the history of your devices. Keep it for yourself.

| | |
| --- | --- |
| `--days 30` | how much history to read |
| `--out says-who.html` | where to write the page |
| `--json file.json` | everything it found, with the numbers |

## When something goes wrong

**"No diagnosis this time" in the log.** The rest of the line says why. The next night it tries again, and nothing else in Home Assistant is affected.

**It says nothing about a device.** Look for it in the table *Every device*. If it is not there, Home Assistant does not record it, or it is something with nothing to prove: a router, a remote, a phone. What you take out of the recorder leaves the table too: it is not broken, it is only no longer written down.

**A sensor is ignored.** It needs the right device class: `power` in W or kW, `illuminance` in lx, `motion` or `occupancy`, `temperature`, `voltage`, `water`. You can set the class of a sensor from its settings, or with *Customize*.

**It is wrong.** This is the most useful thing you can tell us. [Open an issue](https://github.com/minimalistikz-FF/says-who/issues/new?template=what-it-found.yml) and attach the diagnostics (*Settings → Devices & services → Says Who → the three dots → Download diagnostics*): they hold numbers and codes, no names of rooms, devices or entities.

**A picture for a post.** At the end of the page, *Save a picture without names* makes one with only the numbers.

## Update and remove

Update it like any other integration of HACS. The settings and the last diagnosis stay.

To remove it: *Settings → Devices & services → Says Who → Delete*, then remove it from HACS. The page, the sensors, the repairs and the saved diagnosis go away with it. Your database has never been touched.
