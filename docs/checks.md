# The 26 checks

**Not only lights.** Says Who asks twenty-six different questions about your home: motors, heating, plugs, fridges, water, sensors, locks, batteries, the electric line, the solar battery, the network, and Home Assistant itself.

You do not choose them. Each check looks for the sensors that it needs, and if they are not there it says nothing. What it finds goes under one of three words, and each word is a promise:

| | It promises | You see it |
| --- | --- | --- |
| **Not working** | It does not work. The data prove it, and nobody can have wanted it | red, first on the page, and among the repairs of Home Assistant |
| **Worth a look** | The data prove that something changed or is odd, but there may be a good reason that they cannot see | amber, on the page |
| **Good to know** | It can wait | at the bottom of the page |

When in doubt, the lower one. An alarm that turns out to be nothing costs the trust in all the others. And if there is a good reason, press *Ignore*: it comes back only if it gets worse, or if it was solved and happens again after a week.

**Ask every sentence how it knows.** Each line of the page names who noticed, and when. A witness is accepted only if it could physically notice: the meter of the whole home feels everything, but a light sensor, a motion sensor or a door speaks only for the room it is in. [Who can be a witness](how-it-works.md#could-it-notice)

**An alarm stays until there is good news.** Home Assistant forgets after ten days, and a lamp that died two weeks ago is still dead. So Says Who keeps the evidence for thirty days, and what it found stays on the page until something notices the device again, or until you ignore it. After a repair, use the device a few times and press *Check now*.

| [Does it really work?](#does-it-really-work) | [Current, water and energy](#current-water-and-energy) | [Is it still there?](#is-it-still-there) | [Can you believe it?](#can-you-believe-it) | [Is somebody looking after it?](#is-somebody-looking-after-it) |
| --- | --- | --- | --- | --- |
| [Broken in silence](#broken-in-silence) | [Meters that lie](#meters-that-lie) | [Went away](#went-away) | [Blind](#blind) | [Low battery](#low-battery) |
| [Never worked](#never-worked) | [Weak electric line](#weak-electric-line) | [Went silent](#went-silent) | [Two answers](#two-answers) | [Forgotten alarm](#forgotten-alarm) |
| [Weaker](#weaker) | [Voltage out of range](#voltage-out-of-range) | [Does not answer](#does-not-answer) | [Thermometers that disagree](#thermometers-that-disagree) | [Automations always off](#automations-always-off) |
| [Wrong room](#wrong-room) | [Water that never stops](#water-that-never-stops) | [Drops off](#drops-off) | [Counters that jump](#counters-that-jump) | [Old backup](#old-backup) |
| [No longer starts, or never stops](#no-longer-starts-or-never-stops) | [Tired solar battery](#tired-solar-battery) | | [Faults, and what comes before](#faults-and-what-comes-before) | |
| [Heating with no effect](#heating-with-no-effect) | [Welded relay](#welded-relay) | | | |
| [Slower motor](#slower-motor) | | | | |

At the end: [write your own](#write-your-own).

---

## Does it really work?

### Broken in silence

*Something that used to work, and stopped, while it still says that all is well.* This is the heart of Says Who.

> **Living room light says it is on, but Main meter no longer feels it.** Until 11 Dec, 19:40, Main meter felt it switch on 94 times out of 100. Since then 4 out of 100, over 25 uses: no more than by chance.

Or, when it still works at times:

> **Hallway light works only now and then.** Until 9 Dec, 07:12, Main meter noticed it 97 times out of 100. Since then 46 out of 100, over 41 uses: far fewer, and still more than by chance.

- **For** lights, blinds and shutters, heating, plugs, fans, valves, appliances, televisions, locks, motion sensors: everything that has a witness.
- **Needs** at least one witness: a meter, a light sensor in the same room, or, for a motion sensor, something that people use in the same room.
- **Speaks when** the witness stops noticing, and this is a thousand times more likely with a fault than without. [Here is the formula](how-it-works.md#when-is-it-broken). It takes at least six tries before and three after, in three different hours and over more than a day. Each time it goes on is a try, and so is each time it goes off, but of the same hour only three count. For a device that works now and then it takes a few dozen.
- ***Not working*** only when it is sure who broke, and nobody can have wanted it:
  - **a blind** whose motor no longer draws power;
  - **a lamp** that surely draws less than 3 W, or that is both dark for the light sensor and without current for the meter;
  - **a motion sensor** that has noticed nobody at all since a certain moment, while people kept using its room.
- *Worth a look* for all the rest: there may be nothing plugged into that plug any more, the heating may be off for the summer, a camera may have been told to look away.
- **Finds the culprit.** If several devices lose the same witness within three days they have not all broken together, and there is one line about the witness:

> **Main meter no longer notices 6 devices.** Until 14 Dec, 18:05 it noticed Kitchen blind, Study fan heater, Bathroom light, Television… when they worked, 88 times out of 100. Since then 7. They have probably not all broken on the same day: something changed at Main meter.

- **Leaves alone** a device covered by a new noise, a lamp that you began to dim, and two devices that no longer match while both still do their job.
- **Cannot tell** a dead lamp from one that got a much smaller bulb, when the only witness is the meter.

**The motion sensors have rules of their own**, because the witness is not a measure, it is you:

> **Study motion no longer notices people.** The last time was 12 Dec, 21:20. Since then somebody was in the same room 31 times, says Study light, and it noticed nobody. Before, it noticed 96 times out of 100.

- What counts is a light, a switch, a player, a lock or a door **of the same room**, used by hand. What comes back at the same minute every day is a timer, and a scene that moves other rooms too may have been started from anywhere: they prove nothing.
- It only speaks when the home is lived in as usual. During a holiday the lamps that go on by themselves to keep thieves away, or a cat that walks through one room, accuse nobody.
- Habits change: guests leave, a nursery becomes a study. So a sensor that still notices somebody now and then is never *not working*. If it notices less than a tenth of what it did, it is *worth a look*.

### Never worked

*It was already broken when the history began.* There is no before to compare with, so the others of its kind testify.

> **Bedroom blind may not be working.** In 41 uses it never left more than 3 W. The others like it leave at least 148 W.

- **For** blinds and shutters, with the main meter: *worth a look*. For lamps, with a light sensor in their room: only *good to know*, because a lamp can be small, or stand behind the television.
- **Needs** at least one other that works: a blind of the same integration, a lamp of the same room.
- **Speaks when** in at least 10 tries it left less than 15% of what the weakest of the others leaves (35% if there are more than one), on every meter of the home.
- **Leaves alone** the blinds with a battery of their own. It cannot know if a blind hangs from a line that the meter does not measure.

### Weaker

*It still works, but it leaves a smaller trace.* One bulb of three has gone out, or a part of a machine no longer starts.

> **Dining lamp draws less than before.** Since 4 Dec, 20:15: 21 W, instead of 33.

- *Good to know*, and it keeps quiet if you dimmed the lamp.

### Wrong room

*Filed in one room, but its light shows up in another.*

> **Bathroom light 1 seems to be in another room.** Home Assistant has it in Bathroom, but the light sensor in there never sees it. The one in Guest room does: 359 lx, 100 times out of 100.

- **Needs** a light sensor in both rooms, and the one of its own room must see at least another lamp. *Worth a look*, because the two rooms may be one open space.
- It matters more than it seems: voice assistants and automations that work by area use the wrong lamp.

### No longer starts, or never stops

*For the machines that live by themselves: fridges, freezers, pumps, dehumidifiers.* When nothing happens there is no witness to ask, so their own rhythm testifies.

> **Freezer has not started for 16 hours.** Before, day and night, it never went more than 2 hours without starting.

> **Pond pump never stops.** It has been running for 3 days without a break. Before, it never ran for more than 2 hours.

- **Needs** the plug of the machine to measure its power.
- It recognises these machines by itself: at least 40 starts of the same size over 5 days, and never more than 6 hours of rest. What people switch on rests at night, and is left alone.
- **Speaks when** it has not started for more than 6 hours and three times its longest rest: *not working*. Or when it has been running for more than a day and three times its longest run: *worth a look*.
- If the plug was switched off, it says so. What starts more often on some days than on others, like a dehumidifier or a heat pump, follows the weather and may simply have nothing to do: it is only *good to know*.
- The hours in which the plug did not answer are not counted: nobody knows what happened in there.

### Heating with no effect

*The thermostat calls, and the room does not get warmer.* Or cooler, if it cools.

> **Study thermostat calls, but the room does not follow.** The room followed only 25 times out of 100, over 12 calls, not even in the four hours after.

- **Needs** only the thermostat, with its temperature.
- **Speaks when** there were at least 8 calls longer than an hour and a half, and in less than 40 out of 100 the room got warmer, during the call or in the four hours after it: a warm floor takes its time. *Worth a look*.
- To say that it works it asks for more than a coin would give: the room must follow at least 75 times out of 100.

### Slower motor

*The same full run takes longer and longer.* A belt that wears out, or a guide that scrapes, shows in the seconds.

> **Kitchen shutter is getting slower.** The last full runs took 31% longer than before. It used to take 24 seconds.

- **Needs** blinds, shutters or garage doors that say when they are opening and closing, and their position.
- **Speaks when** the last four full runs in one direction took over 20% longer than the others. Half runs are not counted. *Worth a look*.

---

## Current, water and energy

### Meters that lie

*Every step of a plug must show up, equal, on the main meter.* If the plug says 100 W and the meter feels 181, one of them is wrong, and the plug is the usual one.

> **Study fan heater does not measure right.** When it says 100 W, Main meter feels 181 W. Compared 104 times.

- **For** plugs and relays that measure, and also for **estimated watts**: the ones that you typed in the settings of a lamp.
- **Needs** the meter of the whole home.
- **Speaks when** at least 12 clean steps, taken while the meter was still and nothing else moved, agree on the same wrong ratio, more than 20 or 25% off. A plug that measures wrong is wrong by the same amount every time. If there is no such amount the cause is another, and it keeps quiet. *Worth a look*. An estimate that is off is only *good to know*: nothing is broken, and it may be right while a hood goes on with that lamp.
- **If no other plug agrees with the meter**, nobody can say which of the two is wrong, and it says so: *Study fan heater and Main meter do not measure the same.*
- **If the plugs are all wrong by the same amount** they agree with each other, and the odd one is the meter. Then there is one line about it:

> **Main meter does not match your plugs.** When Study fan heater, Bathroom aquarium, Freezer say 100 W, it feels 50 W. They agree with each other, so the odd one is probably the meter.

### Weak electric line

*How much does the voltage give way when the home draws current?* The answer is a resistance, and a loose terminal makes it grow. Loose terminals get hot.

> **The voltage drops when you use a lot of power.** With 6 kW in use it falls by 21 V. The line up to Workshop voltmeter has 0.81 Ω, against the 0.47 Ω taken as reference for homes.

- **Needs** a voltage sensor and a meter. Many plugs measure the voltage.
- **Speaks when** the whole interval of the estimate is above the reference impedance of IEC TR 60725 (0.4 + j0.25 Ω at 230 V). *Worth a look*.
- **Leaves alone** the voltage of solar panels, batteries and car chargers, and does not count what the appliance next to the voltmeter draws by itself: that would measure its own cable.
- It is a reason to call an electrician, not a diagnosis. A long line in the countryside can be weak from birth.

### Voltage out of range

> **The voltage is often out of range.** 7.1% of the 10 minute averages were out of the 207 to 253 V range. The European standard allows 5%. The extremes were 187 and 233 V.

- **Needs** a voltage sensor on the mains, from 100 to 230 V: it finds out by itself.
- **Speaks when** more than 5% of the 10 minute averages are more than 10% away (EN 50160). A dip of a moment is no alarm. *Worth a look*.

### Water that never stops

*Where only people use water, every day has hours without any. A toilet that leaks never sleeps.*

> **Water is always flowing.** Water meter has not rested for two hours in a row for 9 days, not even at night. At least 240 L a day flow by themselves.

- **Needs** a water meter with a counter.
- **Speaks when** for three days in a row there was never a pause of two hours. *Worth a look*.
- With a meter that counts every 10 litres, it hears leaks from about 5 litres an hour.

### Tired solar battery

*What goes in must come out again.*

> **The battery gives back only 64%.** 11.8 kWh to fill it, 7.5 kWh back.

- **Needs** the home battery in the Energy dashboard, with its charge level.
- **Speaks when** it gives back less than 70%, over at least three charges and three discharges. *Worth a look*.

### Welded relay

*The plug is off, and the current still flows.* From that moment it can no longer cut anything.

> **Workshop plug is off, but power still flows.** 58 W go through after it was switched off: its relay is probably welded.

- **Needs** a plug or relay that measures.
- **Speaks when** it used to cut the power, and in the last three times that it was off it still measured more than 5 W. *Not working*.
- **Leaves alone** the plugs that write nothing more once they are off, so that their last watts stay there, and the switch of a machine (a boost, a mode) that never cut its power.

---

## Is it still there?

### Went away

*Everything it measures is unavailable, and it had never been away for so long.*

> **Workshop climate has not answered for 5 days.** The last word came on 16 Dec, 14:03. It had never been away for so long.

- **Speaks when** it has been away for more than a day and three times its longest absence.
- ***Not working*** for what your home counts on: heating, blinds, locks, valves, and the sensors of motion, doors, alarms and air. Lamps, plugs, players and an air conditioner that was already off are *worth a look*: somebody may have switched them off at the wall.
- **Devices that left within the same 10 minutes are one line**, not ten: *look at what they share: a hub, an integration, a power strip.*

### Went silent

*It is still there, but it has stopped speaking.* The nastiest one: Home Assistant keeps showing the last value, and everything looks fine.

> **Greenhouse air has gone quiet.** No news for 14 hours. It used to speak at least every 2 hours.

- **For** temperature, humidity, CO₂, pressure and dust.
- **Speaks when** there is no news for more than 12 hours and three times its usual silence: *worth a look*, and *not working* when the silence is twice as long as that. Or when it still answers, always with the same values, for more than two days and four times the usual: *worth a look*.
- **Sensors that went quiet in the same moment are one line**, because what broke is what they share.
- **Is not fooled by a restart.** Home Assistant writes the last value again every time that it starts. Until the sensor confirms it, it is no news.
- **Leaves alone** what is silent for days by nature, like an oven or the thermometer of the roast. A sensor that was silent last week and came back is *good to know*.

### Does not answer

*In the list for all these days, and never available.*

> **Shed plug does not answer.** Not once in 21 days.

- *Worth a look*, and if there are more than two they are one line, not twenty.
- Old televisions and speakers are *good to know*, and so are the single measures without a value, of a device that otherwise works.

### Drops off

> **Attic speaker keeps losing its connection.** 126 times, about 6 a day. It always comes back within minutes.

- **Needs** a connectivity sensor.
- **Speaks** over 3 times a day, on average. *Worth a look*.
- **Leaves alone** phones, that sleep and leave home, and devices that people switch off.

---

## Can you believe it?

### Blind

*A motion sensor that always answers, and in all these days has noticed nobody.* Its battery is full and it is online, so nothing else in Home Assistant would tell you.

> **Kitchen motion is online, but notices nobody.** It has answered for 21 days, and in all this time it has noticed nobody. In the same room Kitchen light was used 64 times.

- **For** motion and presence sensors, and cameras that report motion.
- **Speaks** after 7 days: *worth a look* if somebody used a light, a switch or a door of the same room at least ten times, at different hours. Otherwise its room may simply be empty, and it is only *good to know*.
- If its tamper alarm is on too, it is *not working*: go and look.
- Also the opposite: a motion sensor that has been on for over a day without a break. *Worth a look*.

### Two answers

*Two entities of the same device speak of the same door, until one of them stops.*

> **Back door: two sensors no longer agree about one door.** Until 15 Dec, 20:50 they opened and closed together. Since then “Door” has opened 24 times, and “Back door” has always been closed.

- **Speaks when** they used to open and close together, and for more than a day only one of them has moved. *Worth a look*.
- **Leaves alone** two doors of the same device, like those of a fridge with its freezer. Only who followed the other one for a while has shown that it speaks of the same door.

### Thermometers that disagree

*Same room, same air, more than 3 °C apart all the time.*

> **Study air and Study window sensor do not agree.** Same room, their readings rise and fall together, and yet they are 3.4 °C apart.

- *Worth a look*, and only if the two rise and fall together: then they measure the same air. A fridge, a floor or an aquarium in the same room follow a way of their own, and are left alone.
- The thermometer of a thermostat may sit on a radiator, so it can only agree: it never raises this alarm.

### Counters that jump

*An energy counter that falls to zero and comes back.* The statistics count that energy twice, and your Energy dashboard shows a day with 4,000 kWh.

> **Boiler energy: the energy counter jumps.** It fell to zero and came back 2 times: the statistics may count that energy twice.

- *Worth a look* if the Energy dashboard uses it, *good to know* otherwise.

### Faults, and what comes before

*Machines write their faults in a text sensor, and nobody reads it.* Says Who reads it, counts the faults, and then does something more: it looks for **what is different in the home 45 seconds before each one**.

> **Well pump reported 23 faults in 21 days.** Undervoltage fault (23). 35 minutes in all, the last one on 21 Dec, 18:52. Just before “Undervoltage fault”, Workshop voltmeter was 225 V instead of the usual 229.

- **For** inverters, heat pumps, robots, washing machines, pumps: everything with a sensor that sometimes says *fault*, *error*, *alarm*, *blocked*. It knows these words in English, German, French, Dutch, Italian and Spanish.
- **Needs** at least 3 faults. For a cause, at least 6 of the same kind on 5 different days.
- It compares each measure of the home with the same hour of other days. If the faults come only at certain hours, it says which ones.
- It finds what comes **before**. It can be the cause, or something that shares the same cause.
- *Worth a look*, or *good to know* if the last one is more than 10 days old. “No error”, the events of a camera and the title of a song are not faults.

---

## Is somebody looking after it?

### Low battery

> **Attic remote: battery at 8%.** It will soon go quiet.

- *Worth a look* from 10% down, *good to know* from 20%. What is charged again and again (phones, robots, cars) is left alone.

### Forgotten alarm

*Smoke, gas, water, tamper, “problem”: an alarm that has been on for more than two days.* Either it is true and nobody saw it, or the sensor is stuck.

> **Cellar leak sensor: alarm on for 5 days.** “Moisture” is still on, and nobody turned it off.

- *Worth a look*. For smoke, gas and carbon monoxide it is *not working*: true or stuck, somebody must go and see.
- **Leaves alone** what often stays on for days, like a sensor in moist soil.

### Automations always off

*Off for the whole history.* Often it was switched off “just for today”. *Good to know*.

### Old backup

> **No backup for 7 days.** There used to be one every day.

- **Speaks when** the last good one is more than three days old, and more than two and a half times your usual rhythm. *Worth a look*.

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

That is all. The page, the sensors and the command line find it by themselves, and so do the repairs if you say `"fault"` instead of `"warning"`. [The three words](#the-26-checks) say when.

What `x` offers:

| You write | You get |
| --- | --- |
| `x.home.find(domain, class, unit)` | the entities of a kind |
| `x.home.periods(e)` | start, end and state of every stretch with the same state |
| `x.home.numbers(e)`, `x.home.at(e, times)` | the values of a sensor, and what it was at certain moments |
| `x.home.siblings(e)`, `x.home.who(e)` | the other entities of the same device, and the device itself |
| `x.meter`, `x.links` | the main meter, and who can testify for whom |

What a good check does:

- It **finds** its sensors by class and unit, never by name.
- It keeps quiet when it is not sure, and asks itself who may have wanted it so. An alarm that is wrong once is not believed twice.
- It has a line in [test/checks.py](../test/checks.py): a home where it must speak, and one where it must not. That second home is full of things that only seem wrong: add yours.

[Open an issue](https://github.com/minimalistikz-FF/says-who/issues) before you start, if you want to talk about it.
