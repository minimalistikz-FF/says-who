# The 26 checks

**Not only lights.** Says Who asks twenty-six different questions about your home: motors, heating, plugs, fridges, water, sensors, locks, batteries, the electric line, the solar battery, the network, and Home Assistant itself.

You do not choose them. Each check looks for the sensors that it needs, and if they are not there it says nothing. What it finds has one of three weights:

| | On the page | In Home Assistant |
| --- | --- | --- |
| **broken** | red, first | an error among the repairs |
| **to check** | amber | a warning among the repairs |
| **smaller things** | a line at the bottom | nowhere else |

| [Does it really work?](#does-it-really-work) | [Current, water and energy](#current-water-and-energy) | [Is it still there?](#is-it-still-there) | [Can you believe it?](#can-you-believe-it) | [Is somebody looking after it?](#is-somebody-looking-after-it) |
| --- | --- | --- | --- | --- |
| [Broken today](#broken-today) | [Meters that lie](#meters-that-lie) | [Went away](#went-away) | [Blind](#blind) | [Low battery](#low-battery) |
| [Never worked](#never-worked) | [Weak electric line](#weak-electric-line) | [Went silent](#went-silent) | [Two answers](#two-answers) | [Forgotten alarm](#forgotten-alarm) |
| [Weaker](#weaker) | [Voltage out of range](#voltage-out-of-range) | [Never answered](#never-answered) | [Thermometers that disagree](#thermometers-that-disagree) | [Automations always off](#automations-always-off) |
| [Wrong room](#wrong-room) | [Water that never stops](#water-that-never-stops) | [Drops off](#drops-off) | [Counters that jump](#counters-that-jump) | [Old backup](#old-backup) |
| [No longer starts, or never stops](#no-longer-starts-or-never-stops) | [Tired solar battery](#tired-solar-battery) | | [Faults, and what comes before](#faults-and-what-comes-before) | |
| [Heating with no effect](#heating-with-no-effect) | [Welded relay](#welded-relay) | | | |
| [Slower motor](#slower-motor) | | | | |

At the end: [write your own](#write-your-own).

---

## Does it really work?

### Broken today

*Something that used to work, and stopped.* This is the heart of Says Who.

> **Living room light says it works. Living room brightness disagrees.** Until 11 Dec it was noticed 94 times out of 100. Since then 4 out of 100, over 25 tries: what you would see by chance.

Or, when it still works at times:

> **Hallway light works only now and then.** Until 9 Dec Main meter noticed it 97 times out of 100. Since then 46 out of 100, over 41 tries: much less than before, and still more than by chance.

- **For** lights, blinds and shutters, heating, plugs, fans, valves, appliances, televisions, locks, motion sensors: everything that has a witness.
- **Needs** at least one witness: a meter, a light sensor, a motion sensor, a door.
- **Speaks when** the witness stops noticing, and this is a thousand times more likely with a fault than without. [Here is the formula](how-it-works.md#when-is-it-broken). It takes at least six tries before and three after (each time it goes on is a try, and so is each time it goes off). For a device that works now and then it takes a few dozen.
- **Keeps quiet when** new noise covers the device, or you began to dim that lamp.
- **Cannot tell** a dead lamp from one that got a much smaller bulb, when the only witness is the meter.

### Never worked

*It was already broken when the history began.* There is no before to compare with, so the others of its kind testify.

> **Bedroom blind leaves no trace.** In 41 tries it never left more than 3 W. The others of its kind leave at least 148 W.

- **For** blinds, shutters and heating, with the main meter. For lamps, with a light sensor in their room.
- **Needs** at least one other device of the same kind that works (two for the heating, because pumps can be very different).
- **Speaks when** in at least 10 tries it left less than 15% of what the weakest of the others leaves (35% if there are more than one), on every meter of the home.
- **Cannot tell** if it is battery powered, or on a line that the meter does not measure.

### Weaker

*It still works, but it leaves a smaller trace.* One bulb of three has gone out, or a part of a machine no longer starts.

> **Dining lamp draws less than before.** Since 4 Dec it leaves 21 W instead of 33.

- It is a smaller thing, not an alarm, and it keeps quiet if you dimmed the lamp.

### Wrong room

*Filed in one room, but its light shows up in another.*

> **Bathroom light 1 is not where Home Assistant thinks.** It is filed under Bathroom, but its light shows up in Guest room: 359 lx, 100 times out of 100.

- **Needs** a light sensor in both rooms.
- It matters more than it seems: voice assistants and automations that work by area use the wrong lamp.

### No longer starts, or never stops

*For the machines that live by themselves: fridges, freezers, pumps, dehumidifiers.* When nothing happens there is no witness to ask, so their own rhythm testifies.

> **Freezer no longer starts.** It has not started for 16 hours. Before, day and night, it never rested for more than 2 hours.

> **Pond pump never stops.** It has been running for 3 days without a break. Before, it never ran for more than 2 hours.

- **Needs** the plug of the machine to measure its power.
- It recognises these machines by themselves: at least 40 starts of the same size over 5 days, and never more than 6 hours of rest. What people switch on rests at night, and is left alone.
- **Speaks when** it has not started for more than 6 hours and three times its longest rest, or it has been running for more than a day and three times its longest run.
- If somebody switched the plug off, it says so.

### Heating with no effect

*The thermostat calls, and the room does not get warmer.* Or cooler, if it cools.

> **Study thermostat calls, and the room does not answer.** In 12 calls the room moved the right way only 25 times out of 100.

- **Needs** only the thermostat, with its temperature.
- **Speaks when** in at least 5 calls longer than an hour and a half the temperature moved the right way less than 75 times out of 100.

### Slower motor

*The same full run takes longer and longer.* A belt that wears out, or a guide that scrapes, shows in the seconds.

> **Kitchen shutter is getting slower.** The last full runs took 31% longer than before, over 44 runs. It used to take 24 seconds.

- **Needs** blinds, shutters or garage doors that say when they are opening and closing, and their position.
- **Speaks when** the last four full runs in one direction took over 20% longer than the others. Half runs are not counted.

---

## Current, water and energy

### Meters that lie

*Every step of a plug must show up, equal, on the main meter.* If the plug says 100 W and the meter sees 181, one of them is wrong, and the plug is the usual one.

> **Study fan heater does not measure right.** When it says 100 W, Main meter sees 181 W. Compared on 104 steps.

- **For** plugs and relays that measure, and also for **estimated watts**: the ones that you typed in the settings of a lamp.
- **Needs** the meter of the whole home.
- **Speaks when** most of at least 12 clean steps agree on the same wrong ratio, more than 20 or 25% off.

### Weak electric line

*How much does the voltage give way when the home draws current?* The answer is a resistance, and a loose terminal makes it grow. Loose terminals get hot.

> **The electric line gives way under load.** With 6 kW in use the voltage falls by 21 V: 0.81 Ω, against the 0.47 Ω taken as reference for homes.

- **Needs** a voltage sensor and a meter. Many plugs measure the voltage.
- **Speaks when** the whole interval of the estimate is above the reference impedance of IEC TR 60725 (0.4 + j0.25 Ω at 230 V).
- It is a reason to call an electrician, not a diagnosis. A long line in the countryside can be weak from birth.

### Voltage out of range

> **The voltage goes out of range.** It went from 189 to 236 V, and below 207 V on 3 days. The 10 minute averages were out 0.4% of the time; the European standard allows 5%.

- **Needs** a voltage sensor. At 230 or 120 V: it finds out by itself.
- **Broken** when more than 5% of the 10 minute averages are more than 10% away (EN 50160), **to check** when even a moment went under 86% or over 110%.

### Water that never stops

*Where only people use water, every day has hours without any. A toilet that leaks never sleeps.*

> **The water never stops.** Water meter has not rested for two hours in a row for 9 days, not even at night: at least 240 L a day flow by themselves.

- **Needs** a water meter with a counter.
- **Speaks when** for three days in a row there was never a pause of two hours.
- With a meter that counts every 10 litres, it hears leaks from about 5 litres an hour.

### Tired solar battery

*What goes in must come out again.*

> **The battery gives back only 74%.** 11.8 kWh to fill it, 8.7 kWh back.

- **Needs** the home battery in the Energy dashboard, with its charge level.
- **Speaks when** it gives back less than 80%, over at least three charges and three discharges.

### Welded relay

*The plug is off, and the current still flows.* From that moment it can no longer cut anything.

> **Workshop plug is off, and the current still flows.** 58 W go through after it was switched off: its relay may be welded.

- **Needs** a plug or relay that measures.
- **Speaks when** in the last three times that it was off there were still more than 5 W.

---

## Is it still there?

### Went away

*Everything it measures is unavailable, and it had never been away for so long.*

> **Workshop climate stopped answering.** No news for 5 days: the last came on 16 Dec, 14:03. It had never been away for so long.

- **Speaks when** it has been away for more than a day and three times its longest absence.
- **Devices that left within the same 10 minutes are one line**, not ten: *look at what they share: a hub, an integration, a power strip.*
- Televisions and players, that people switch off at the wall, are only *to check*.

### Went silent

*It is still there, but it has stopped speaking.* The nastiest one: Home Assistant keeps showing the last value, and everything looks fine.

> **Greenhouse air keeps repeating the same value.** Nothing has changed for 5 days, although it still answers.

- **For** temperature, humidity, CO₂, pressure and dust.
- **Speaks when** there is no news for more than 6 hours and three times its usual silence, or the same values for more than two days and four times the usual.
- It also remembers the past: a sensor that was silent for a day last week is *to check*.

### Never answered

*In the list since the beginning, and never available.*

> **Shed plug has never answered.** Not once in 21 days.

- Old televisions and speakers are gathered in one smaller line, and so are the single measures that never came from a device that otherwise works.

### Drops off

> **Attic speaker keeps dropping off the network.** 126 times, 6 a day.

- **Needs** a connectivity sensor.
- **Speaks** over 3 times a day, on average.

---

## Can you believe it?

### Blind

*A motion sensor that always answers, and has never seen anybody.* Its battery is full and it is online, so nothing else in Home Assistant would tell you.

> **Kitchen motion is online and has seen nobody.** In 21 days it always answered, and never noticed anything.

- **For** motion, presence, sound and vibration sensors, and cameras that report motion.
- **Speaks** after 7 days. If its tamper alarm is on too, it is *broken*: go and look.
- Also the opposite: a motion sensor that has been on for over a day without a break.

### Two answers

*Two entities of the same device say opposite things about the same door.*

> **Back door gives two answers about one door.** Two of its entities disagree 48% of the time.

### Thermometers that disagree

*Same room, more than 2 °C apart, all the time.*

> **Study air and Study window sensor do not agree.** Same room, and 3.4 °C apart all the time.

- The thermometer of a thermostat may sit on a radiator, so it can only agree: it never raises this alarm.

### Counters that jump

*An energy counter that falls to zero and comes back.* The statistics count that energy twice, and your Energy dashboard shows a day with 4,000 kWh.

> **Boiler energy: the energy counter jumps.** 2 times it fell to zero and came back: the statistics may count that energy twice.

- *To check* if the Energy dashboard uses it, a smaller thing otherwise.

### Faults, and what comes before

*Machines write their faults in a text sensor, and nobody reads it.* Says Who reads it, counts the faults, and then does something more: it looks for **what is different in the home 45 seconds before each one**.

> **Well pump reported 23 faults, and one has a cause.** Undervoltage fault (23). Just before "Undervoltage fault", Workshop voltmeter was 225 V instead of the usual 229.

- **For** inverters, heat pumps, robots, washing machines, pumps: everything with a sensor that sometimes says *fault*, *error*, *alarm*, *blocked*. It knows these words in English, German, French, Dutch, Italian and Spanish.
- **Needs** at least 3 faults. For a cause, at least 6 of the same kind on 5 different days.
- It compares each measure of the home with the same hour of other days. If the faults come only at certain hours, it says which ones.
- It finds what comes **before**. It can be the cause, or something that shares the same cause.

---

## Is somebody looking after it?

### Low battery

*Under 20% to check, under 10% broken.* So that it does not end up among the silent ones.

### Forgotten alarm

*Smoke, gas, water, tamper, "problem": an alarm that has been on for more than two days.* Either it is true and nobody saw it, or the sensor is stuck.

> **Leak sensor: an alarm nobody turned off.** It has been on for 5 days.

### Automations always off

*Off for the whole history.* Often it was switched off "just for today".

### Old backup

*The last good backup is more than three days old.*

---

## Write your own

A check is a function that looks at the home and yields what it finds. This one is complete, and it works: our tests run it from this page.

```python
@check("open_door")
def open_door(x):
    """A door that has been open since yesterday."""
    h = x.home
    for e in h.find("binary_sensor", ("door", "window", "garage_door")):
        start, end, state = h.periods(e)
        if state[-1] == "on" and h.end - start[-1] > DAY:
            yield finding("warning", [e], days=(h.end - start[-1]) / DAY)
```

It goes into [engine/checks.py](../custom_components/says_who/engine/checks.py). Its sentences go into [engine/words.json](../custom_components/says_who/engine/words.json), under `finding`:

```json
"open_door": {
  "title": "{name} was left open",
  "text": "It has been open for {days}.",
  "do": "If the heating is on, you are heating the garden."
}
```

That is all. The page, the repairs, the sensors and the command line find it by themselves.

What `x` offers:

| | |
| --- | --- |
| `x.home.find(domain, class, unit)` | the entities of a kind |
| `x.home.periods(e)` | start, end and state of every stretch with the same state |
| `x.home.numbers(e)`, `x.home.at(e, times)` | the values of a sensor, and what it was at certain moments |
| `x.home.siblings(e)`, `x.home.who(e)` | the other entities of the same device, and the device itself |
| `x.meter`, `x.links` | the main meter, and who can testify for whom |

What a good check does:

- It **finds** its sensors by class and unit, never by name.
- It keeps quiet when it is not sure. An alarm that is wrong once is not believed twice.
- It has a line in [test/checks.py](../test/checks.py): a home where it must speak, and one where it must not.

[Open an issue](https://github.com/minimalistikz-FF/says-who/issues) before you start, if you want to talk about it.
