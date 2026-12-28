<h1 align="center">Every device<br>needs a witness.</h1>

<p align="center">
  Your freezer says it's on. Your heating says it's heating. Your motion sensor says nobody came.<br>
  <b>Says who?</b>
</p>

<p align="center">
  <a href="https://minimalistikz-ff.github.io/says-who/demo.html"><img src="docs/images/unseen.svg" width="880" alt="Everything looks normal. A freezer says: I'm on. A motion sensor says: I see nobody. Says who? The plug of the freezer: not started for 13 hours. The light of the room: somebody here switched me on."></a>
</p>

<p align="center">
  <a href="#install-it-in-three-steps"><img src="docs/images/button-install.svg" height="46" alt="Install it"></a>&nbsp;
  <a href="https://minimalistikz-ff.github.io/says-who/demo.html"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/button-home-dark.svg"><img src="docs/images/button-home-light.svg" height="46" alt="See a whole home"></picture></a>&nbsp;
  <a href="https://minimalistikz-ff.github.io/says-who/"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/button-break-dark.svg"><img src="docs/images/button-break-light.svg" height="46" alt="Break a bulb"></picture></a>
</p>

<p align="center">
  If it finds a liar in your home, a ⭐ helps others find theirs.<br>
  <sub>Made by <a href="https://www.zornetta.com">www.zornetta.com</a></sub>
</p>

A dead bulb you see by yourself. **Says Who** is an integration for Home Assistant that looks for what you do **not** see: the faults that make no noise, while every card on the dashboard looks normal.

| What the dashboard says | What may be going on |
| --- | --- |
| The freezer is on | It has not started for hours, or it never stops |
| The motion sensor sees nobody | It is online, and blind: people use that room every day |
| The plug is off | Its relay is welded, and the current still flows |
| The thermostat is heating | The room does not get any warmer |
| The blind is closed | It takes longer than it used to, or its motor never moved |
| The oven is on | The voltage falls too much: a weak line, or a loose terminal |
| The water meter goes up | It never rests, not even at night |

Every night, with the sensors you already have, it learns by itself who notices what: the thermometer that feels the heating, the plug that feels the freezer, the meter that feels them all. When something changes, it tells you what and since when. It cannot see the future. It shows the signs, while there is still time to have a look.

No configuration, no cloud, no new hardware. [What each check needs](#not-only-lights)

## Why

Home Assistant shows what a device says about itself. There are good tools for devices that **do not answer**: unavailable, silent, low battery. But the worst failures answer perfectly. You find them by chance, on the day you need them: the food that thawed, the alarm that did not see, the water bill.

So we turned the question around. Not "does it answer?", but **"who else saw it?"**

And before anything breaks, it tells you **how many days would pass before you noticed**, and which sensor would make them fewer.

## What you see

A page in the sidebar. The first line says whether something is not working, and below it there is what to do. Beside it, the last week of your home: a line for each device, and a mark for everything it did. **Green if another device noticed.**

<p align="center">
  <a href="https://minimalistikz-ff.github.io/says-who/demo.html">
    <picture>
      <source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: dark)" srcset="docs/images/page-dark.png">
      <source media="(prefers-reduced-motion: reduce)" srcset="docs/images/page-light.png">
      <source media="(prefers-color-scheme: dark)" srcset="docs/images/page-dark.gif">
      <img src="docs/images/page-light.gif" width="880" alt="2 devices are not working, 4 more things are worth a look. Beside them, the last 7 days of the home, one line for each device. The pointer stops on the light of the bathroom: lines join it to the main meter and to the light sensor of the same room, that noticed it. For the light of the bedroom nothing could tell. Then it opens the evidence about the living room light: noticed every time until 11 December, and almost never since.">
    </picture>
  </a>
</p>

Click a device and hear its witnesses. And get an answer to the question nobody asks: **if it broke today, when would you know?**

<p align="center">
  <a href="https://minimalistikz-ff.github.io/says-who/demo.html">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/images/device-dark.png">
      <img src="docs/images/device-light.png" width="690" alt="Attic light. Confirmed by the main meter, that feels 7.8 W when it works, 79 times out of 100. By chance it would be 14. If it broke in silence today, you would know in 3 months.">
    </picture>
  </a>
</p>

Three months are too many? The page also says what one more sensor would change, before you buy it: with a light sensor in the attic, it would be 11 days.

Two labels say how sure it is:

| It says | It means |
| --- | --- |
| **Not working** | The data prove it, and nobody can have wanted it. Only these go among the repairs of Home Assistant |
| **Worth a look** | Something changed, or is odd, and maybe you know why. Then press *Ignore*, and you do not hear about it any more |

This is an invented home. [Open it and touch it](https://minimalistikz-ff.github.io/says-who/demo.html)

## Not only lights

Whatever a device says, something else in the home may have noticed.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/who-dark.svg">
    <img src="docs/images/who-light.svg" width="880" alt="Eight devices and who can tell. Blind: I'm closing. Main meter: I felt its motor, 140 watts. Heating: I'm heating. Thermometer: The room got warmer. Freezer: I'm on. Its plug: It has not started for 13 hours. Motion sensor: I see nobody. Light: Somebody here switched me on. Smart plug: That was 100 watts. Main meter: I felt 181. Oven: I'm on. Voltmeter: And I fell by 12 volts. Lock: I'm open. Door: Then I opened. Smoke alarm: I'm fine. Says who? Nobody can tell.">
  </picture>
</p>

Everything it checks, 26 questions every night. Each one starts by itself if your home has what it needs:

| | It finds | It needs |
| --- | --- | --- |
| **Devices** | It says it works, but its witness no longer notices it, or only now and then | a power meter, or a light sensor in the room |
| | It never left a trace, while the others of its kind do | the main meter, or a light sensor in the room |
| | It leaves less than before: one bulb out of three is gone | the main meter or a light sensor |
| | A lamp is filed under one room and lights up another | light sensors in both |
| | A blind takes longer than it used to | a blind that knows its position |
| | A plug is off and the current still flows: welded relay | a plug that measures |
| | The thermostat calls and the room does not answer | a thermostat that says when it heats or cools |
| **What should happen by itself** | The freezer or the pump that no longer starts, or never stops | a plug that measures |
| | A device that stopped answering, or several in the same moment | nothing |
| | Water that never stops, not even at night | a water meter |
| **Sensors** | A motion sensor that is online and blind, or stuck on | lamps, switches or doors that people use in the same room |
| | A sensor that went silent, or repeats the same value for days | nothing |
| | Two thermometers in one room that do not agree | rooms |
| | Two sensors of one door that no longer agree | nothing |
| | A smoke, gas, water or tamper alarm that has been on for days | nothing |
| **Electricity** | A plug that measures wrong, an estimate that is far off | the main meter |
| | An electric line that gives way under load, as with a loose terminal | a voltage sensor and a power meter |
| | A voltage out of range | a voltage sensor |
| | A home battery that gives back too little | the Energy dashboard |
| | An energy counter that jumps and spoils the statistics | nothing |
| **Machines** | The faults a machine reports, and **what happens in the home just before** | a machine that says how it is |
| **Radio and system** | A device that never answered, a measure that never came | nothing |
| | A connection that keeps dropping | a connectivity sensor |
| | A battery that is almost empty | nothing |
| | An automation that somebody left off | nothing |
| | A backup that is too old | the backups of Home Assistant |

[Every check in detail: when it speaks, when it keeps quiet, how to write yours](docs/checks.md)

## Why it is different

- **It asks for evidence.** It does not trust what a device says about itself. It looks for somebody independent who noticed.
- **It asks "how could you know?"** Who starts the washing machine often walks down the hallway first, and the motion sensor in there seems to notice every wash. That is a habit, not a proof. So the main meter speaks for the whole home, a light sensor and a motion sensor only for their own room, and a plug only for what is plugged into it.
- **It knows what chance looks like.** A meter goes up all day long. So each answer is compared with the same hour of other days: "Feels 14 W when it works, 97 times out of 100. By chance it would be 6."
- **It says when you would know.** Every device gets its number of days, from how often you use it and how well its witness sees it. We checked the promise: in 107 invented homes where something broke, it took 0.87 times what was promised (median).
- **It finds the culprit.** If the meter still feels everything else, the lamp is broken. If it feels nothing any more, it is the meter.
- **It admits what it cannot know.** "Nobody can tell" is an answer, and it comes with the sensor that would change it.
- **It remembers longer than Home Assistant.** The recorder forgets after ten days, and with it the time when a lamp still worked. Says Who keeps the evidence for thirty, in a small file, so an alarm stays until the device works again, and then goes away by itself.
- **It does not cry wolf.** We ran it on more than 25 years of nights from 100 real homes, whose recordings two universities have published, and read every alarm against the raw data: 83 out of 85 had a real reason. When it is not sure, it says *worth a look* and not *not working*.
- **It stays at home, and only reads.** No cloud, no account, no command ever sent to a device.

## How it works

The simplest example is a lamp. It says that it is on, and the electricity meter knows better:

<p align="center">
  <a href="https://minimalistikz-ff.github.io/says-who/"><img src="docs/images/hero.svg" width="690" alt="Two lamps say that they are on. The electricity meter saw 14 watts for the first and nothing for the second: that one is broken."></a>
</p>

It is the same for everything else:

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/how-dark.svg">
    <img src="docs/images/how-light.svg" width="880" alt="1, a device says something: a lamp says I'm on at 19:04. 2, who could notice? The main meter and the light sensor of the room. Not the motion sensor in the next room. 3, did it notice? The meter did, 4 times out of 4. 4, or was it chance? At the same hour of other days, 0 out of 4. 5, when would you know? If it breaks today, after four missed uses the odds are 1000 to 1: you know in 3 days. 6, and then it breaks: the lamp still says I'm on, and the meter answers, not since Tuesday, 19:04.">
  </picture>
</p>

1. **A fact** is anything that begins and ends: a light that is on, a motor that runs, a washing programme, an open door.
2. **A witness** is a different instrument that could notice it from where it is: the main meter for the whole home, a light sensor for the lamps of its own room. The sensor in the next room is never asked.
3. **Did it notice?** For every pair it looks at what the witness did in those moments, and only in those when nothing else moved in the home.
4. **Or was it chance?** It looks at the same witness at the same hour of other days, and a few minutes before and after. Out of hundreds of pairs, only the links that chance cannot explain are kept.
5. **From a link comes the time to notice.** If the device breaks, each use that nobody notices is a piece of evidence. When the pieces make it 1000 to 1, you know.
6. **When a link breaks, you hear about it:** what stopped, who used to notice it, and since when.

No thresholds in watts, no names, no list of brands: [the whole story, with the formulas](docs/how-it-works.md)

## How it fits into Home Assistant

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/fits-dark.svg">
    <img src="docs/images/fits-light.svg" width="880" alt="Your devices are in the history that Home Assistant keeps. Every night Says Who reads it, in its own process, and answers in three places: a page in the sidebar, the repairs, and sensors for your automations.">
  </picture>
</p>

- **It is a normal integration.** You add it from *Settings → Devices & services*. Three settings, all with a good default: how much history, at what time, and whether to use the repairs.
- **It reads the recorder**: SQLite, MariaDB or PostgreSQL. The database is opened to read, never to write.
- **It works at night**, in a separate process with the lowest priority. The invented home above, with 21 days of history, takes a few seconds on a PC. Home Assistant does not notice.
- **What does not work goes among the repairs**, and disappears when it is solved. What is only worth a look stays on the page.
- **For your automations** there are `sensor.says_who_not_working`, `sensor.says_who_worth_a_look`, `sensor.says_who_confirmed`, `sensor.says_who_last_check`, the button *Check now* and the action `says_who.run`. [An example to copy](docs/install.md#tell-me-when-something-breaks)
- **It never reads** people, phones, positions, camera pictures, calendars or notifications. And it never commands anything.

## It adapts to your home by itself

You do not tell it which devices you have, which meter is the main one, or who should watch whom. It finds out from the data, whatever the names and the language.

| If you have | It asks | Who can answer |
| --- | --- | --- |
| Lights, switches, plugs, fans, valves, sirens, TVs, humidifiers, water heaters | Did it really start? | the main meter, a meter on that line, a light sensor in the room |
| Blinds, curtains, garage doors, gates | Did the motor run? | the main meter, its own running time |
| Thermostats, air conditioners | Did something start? Did the room change? | the main meter, the temperature |
| Washing machine, dishwasher, heat pump, car charger: anything that says what it is doing | Is it really doing it? | the main meter, and what the home was like before a fault |
| Fridge, freezer, pump on a plug that measures | Is it still alive? | its own rhythm |
| Motion, presence, vibration and sound sensors | Do they still notice? | the lights, plugs and doors that people use in the same room |
| Locks | Did it open? | the door that opens afterwards |
| Thermometers, humidity, CO₂, air quality | Do they still measure? | the other sensors of the air, and their own silence |
| Meters and plugs that measure | Do they measure right? | each other |
| A water meter | Does the water ever rest? | the night |
| Smoke, gas and leak alarms | Would they go off? | **nobody**: battery, silence and connection are checked, the rest only their test button can tell |

**What it needs from you:** at least a week of history, and Home Assistant keeps ten days by itself. And **your devices filed under their rooms**: a light sensor and a motion sensor speak only for their own room, so without a room they cannot speak at all. That is all.

**What helps most:** a meter for the whole home that reports every few seconds. It is the witness that sees more devices than any other. Then a light sensor in the rooms where the lamps are small.

**What it cannot do:**

- See what nobody sees. A 2 W lamp in a room without a light sensor stays "nobody can tell". And a motion sensor cannot help: that somebody stood in front of the switch does not prove that the lamp went on.
- Tell you at once. It needs some uses, so hours or days. **It is not a smoke, gas or leak alarm.**
- Judge what you never use, or two devices that you always switch together: it says so.
- Guess the type of a sensor that Home Assistant does not know. A power sensor without its device class is ignored.
- Vouch for robot vacuums, cameras and routers. It checks their batteries, faults and connections, if they have sensors for them.

## Install it in three steps

You need Home Assistant 2024.10 or newer.

**1. Add this repository.** [Open it in your Home Assistant](https://my.home-assistant.io/redirect/hacs_repository/?owner=minimalistikz-FF&repository=says-who&category=integration) and download it. Or by hand: in HACS, *Custom repositories*, paste `https://github.com/minimalistikz-FF/says-who` and choose *Integration*. Since Home Assistant 2026.11 HACS is called Marketplace and it is *Settings → Marketplace → Add from link*.

**2. Restart Home Assistant.**

**3. Add the integration.** [Add Says Who](https://my.home-assistant.io/redirect/config_flow_start/?domain=says_who), or *Settings → Devices & services → Add integration → Says Who*. Leave the three settings as they are.

After a few minutes the first diagnosis is in the sidebar. [Without HACS, settings, automations, removing it](docs/install.md)

**Only want to look?** It also works without installing anything, on a copy of your database or on an invented home:

```
git clone https://github.com/minimalistikz-FF/says-who
cd says-who
python says_who.py --demo
```

It needs Python 3.9 or newer, with numpy.

## Tested, and not

[![Tests](https://github.com/minimalistikz-FF/says-who/actions/workflows/tests.yml/badge.svg)](https://github.com/minimalistikz-FF/says-who/actions/workflows/tests.yml)
[![Release](https://img.shields.io/github/v/release/minimalistikz-FF/says-who)](https://github.com/minimalistikz-FF/says-who/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

A detector can be tested in two ways, and we did both. In **homes that we invented**, with people, noise, holes in the data and restarts, we hid 19 kinds of faults and knew the truth. In **100 real homes**, recorded by two universities, nobody could make it easy for us.

| In invented homes, never used before | Result |
| --- | --- |
| False alarms in 200 healthy homes | **0** |
| Alarms about healthy devices in 380 homes with one fault | **0** |
| False alarms in 60 healthy homes, looked at every night for a month | 1 in 1,800 nights |
| Faults found, among those that somebody could see | **267 of 293** |
| Faults that nobody could see | 40, and none of them was shown as confirmed |
| With only the 10 days that Home Assistant keeps | **0** false alarms in 100 healthy homes, 107 of 130 faults found |
| Links between flats, with ten homes joined into one | **0** of 860 |
| Days it took to know, against the days promised | **0.87 times** (median; 8 out of 10 between 0.46 and 1.88) |

| In recordings of real homes | Result |
| --- | --- |
| Alarms with a real reason, in more than 25 years of nights | 83 of 85 |
| Appliances that we broke in secret | **128 of 152** found, in 3 days (median) |
| Motion sensors that we blinded in secret | **76 of 80** found, in 2 days (median) |

The engine was corrected on these real homes, so they are not new to it: [how it went the first time](docs/tested.md#as-they-are).

And one home is full of things that look broken and are right, from an aquarium that is always warm to an oven that nobody uses. Version 0.1.2 raised 17 alarms there. This one raises none.

✅ Installed and used by a test in the real Home Assistant, 2024.10 and 2026.12, with SQLite, MariaDB and PostgreSQL.<br>
🧪 In real Home Assistant homes: only one so far. **[Tell us about yours](https://github.com/minimalistikz-FF/says-who/issues/new?template=what-it-found.yml), also if it was wrong.**<br>
❔ On a Raspberry Pi: not tried yet. It should take minutes, not seconds.

[All the numbers, what it missed, and how to repeat the trial](docs/tested.md)

## What comes next

- **The whisper.** A test you can ask for: the light changes its brightness by a little, following a code, and the sensor recognises the code among everything else. It would tell in a minute what now takes days, also for a lamp that nobody uses.
- **Slow changes.** The evidence of thirty days is already kept. A small summary of each link, kept for years, would show what fades: a lamp, a motor that gets tired, a sensor that drifts.
- **New witnesses.** Water and gas meters for taps, boilers and washing machines; microphones and vibration sensors for motors.
- **The things you never use.** A valve, a siren, a pump for the rain: a monthly exercise, with a witness, only if you allow it.
- **A map drawn by itself.** Which lamps, sensors and doors are close to each other is already in the links.
- **Your checks.** A check is one Python function and a few sentences. [Write one](docs/checks.md#write-your-own)

An idea, or a fault that it should have found? [Open an issue](https://github.com/minimalistikz-FF/says-who/issues).

## Read more

| Page | What is in it |
| --- | --- |
| [How it works](docs/how-it-works.md) | facts, witnesses, chance, evidence, and the formulas |
| [Every check](docs/checks.md) | the 26 questions one by one, and how to write yours |
| [Install and use](docs/install.md) | settings, more history, automations, command line, removing it |
| [Tested, and not](docs/tested.md) | the invented homes and the real ones, the results, what it missed |

## New here, and found by others

**New, as far as we know:** giving every device of a home its independent witness, found by itself in the data that is already there; saying how many days would pass before you knew that it broke; and saying which sensor would change that number. On 27 December 2026 we looked for anyone who had done it before: among the 6,680 integrations listed by HACS, among the 2,185 GitHub repositories that came out of 60 searches, and on the web, forum and research papers included. We did not find it. Do you know of someone? [Tell us](https://github.com/minimalistikz-FF/says-who/issues), and we will link them here.

**Found by others.** That sensors which usually agree can reveal the one that is wrong is a known idea in research, and these works are worth reading:

- [DICE](https://doi.org/10.1109/DSN.2018.00068) (Choi and others, 2018) finds faulty devices in a smart home from the combinations of sensors that never happen
- [Peeves](https://www.cs.ox.ac.uk/publications/publication13642-abstract.html) (Birnbach, Eberz, Martinovic, 2019) verifies the events of a smart home from the physical traces they leave on other sensors, against attackers
- [HAWatcher](https://www.usenix.org/conference/usenixsecurity21/presentation/fu-chenglong) (Fu, Zeng, Du, 2021) learns how devices of a home go together and raises an alarm when they do not
- [Tureis](https://arxiv.org/abs/2603.10038) (Borhani, Andalibi, Asgari, 2026) finds the faulty sensor of a home with a neural network trained on the relations between them
- [Quiver](https://arxiv.org/abs/1601.07260) (Koh and others, 2016) moves the controls of a building on purpose to understand its sensors: a cousin of our whisper

**For Home Assistant** other projects look at the same home from other sides, and may suit you better or work well next to this one: [PowerSpy](https://github.com/arfoll/powerspy) divides the consumption of the home among its devices, and learns from the meter how much each light draws; [Device Sentinel](https://github.com/TheThinkingHome/device_sentinel), [Homeray](https://github.com/DarkBeccio/homeray-integration), [Vigil](https://github.com/bakerkj/ha-vigil) and [Device Doctor](https://github.com/Stevenpolak/device_doctor) watch for devices that are unavailable, frozen, or low on battery or signal; [Action Control](https://github.com/cddu33/ha-action_control) checks the state of a device after a command, and tries again.

**An idea by Federico Zornetta, first published here on 27 December 2026.** Software Heritage keeps [a permanent copy of that first version](https://archive.softwareheritage.org/swh:1:rev:f3d393f1700347a925c2728079a5f561500f6c90;origin=https://github.com/minimalistikz-FF/says-who;visit=swh:1:snp:e0d3029243814436fb93ca7c1268219af3ead464), taken the same day. If you build on it, [cite it](CITATION.cff). The code, the texts and the drawings were made for this project.

[MIT license](LICENSE). Not affiliated with or endorsed by Home Assistant or the Open Home Foundation. It is not a safety device: use it next to your alarms, never instead of them, and at your own risk.
