# How it works

The idea in one line: **a device cannot vouch for itself, so ask another one that would have noticed.**

This page explains how the other one is found, how it is asked, and when its answer is good enough to tell you that something is broken. Nothing here is specific to a brand, a room or a language. Everything is found in the history that Home Assistant has already recorded.

- [Facts and witnesses](#facts-and-witnesses)
- [Four ways to ask](#four-ways-to-ask)
- [Compared with chance](#compared-with-chance)
- [From hundreds of pairs to a few links](#from-hundreds-of-pairs-to-a-few-links)
- [When is it broken?](#when-is-it-broken)
- [Who is to blame?](#who-is-to-blame)
- [If it broke today, when would you know?](#if-it-broke-today-when-would-you-know)
- [The main meter, without asking you](#the-main-meter-without-asking-you)
- [Which sensor is worth buying](#which-sensor-is-worth-buying)
- [What it reads, and what it never reads](#what-it-reads-and-what-it-never-reads)
- [Inside Home Assistant](#inside-home-assistant)
- [The map of the code](#the-map-of-the-code)

## Facts and witnesses

A **fact** is anything that begins and ends in a home:

| Facts come from | For example |
| --- | --- |
| commands | lights, switches, covers, thermostats, fans, valves, sirens, humidifiers, water heaters, locks, robots, players |
| programmes | the text sensors of a machine: *washing*, *rinsing*, *drying*. Each word is a fact of its own |
| plugs that measure | each step of their power |
| people | motion, presence, doors and windows |

A **witness** is a different instrument, that should notice the fact:

| Witness | What it notices |
| --- | --- |
| a power sensor | feels everything that uses current: the meter of the whole home feels all of it, a plug only what is plugged into it |
| a light sensor | sees the lamps and the blinds of its room |
| a motion sensor | sees who used the device |
| a door | opens after its lock |
| a thermometer | feels the same air as another one |

Some can never be witnesses. Entities that Home Assistant makes out of other entities (templates, groups, estimated watts, helpers) would only repeat what they were told. Two sensors that always give the same number are a copy, not a proof. And a device cannot testify for itself, even with another of its entities.

## Four ways to ask

| | Question | Used for |
| --- | --- | --- |
| **step** | did your value jump when it began, and jump back when it ended? | lamps, plugs, heating, by a power or a light sensor |
| **level** | was your value different all the time it lasted? | short runs (a blind) and long programmes (a dishwasher) |
| **mirror** | did you make the same step, of the same size? | plugs that measure, by the meter of the home |
| **people** | did you see somebody within a minute? | commands, doors and plugs that start, by a motion sensor |

Real data are dirty, so an event counts only if it is a fair question:

- If **another device moved within 45 seconds**, the event is skipped: the merit could be of the other one.
- If the device was switched off again **before the witness could look**, the event is skipped. A meter that reads every 10 seconds needs the lamp to stay on for 40.
- If a thermostat calls while **another one is already calling**, the event is skipped: the boiler may be the same, and it was already on.
- If the witness was **unavailable**, or it is a motion sensor that has been on for more than six hours, it cannot testify.
- If a motion sensor **switches the lamp on by itself**, through an automation, it cannot be the witness of that lamp.
- Steps are medians of three readings before and three after, so one wild reading changes nothing.
- The loads that already have their own plug are subtracted from the main meter. In the silence that remains, smaller things can be heard.
- **Devices that always move together** (a scene, a group) are judged together. A light sensor that sees two lamps going on at the same time cannot tell which of them it saw, and the page says so: *Use it alone a few times, and this will count.*

## Compared with chance

A motion sensor in a busy kitchen has always just seen somebody. If it "sees" 90 out of 100 uses of a lamp, that means nothing if at any other moment it would also say yes 85 times out of 100.

So every witness is asked twice: at the moments of the fact, and at **moments taken at random**:

- at the **same hour of other days**, give or take ten minutes, because homes have habits;
- for the instruments, also **from 4 to 15 minutes before or after**, when the same people are at home and the same things are on.

This gives two numbers, and you find them everywhere on the page:

> *Feels 41 W when it works, **97** times out of 100. By chance it would be **4**.*

The answers are compared with a rank test (Mann-Whitney), or with a test of proportions where the answer is only yes or no. For the people there is one more rule: what they do within two hours counts as one thing, because ten lamps switched on in the same evening prove little more than one.

The thermometers have no beginning and no end. For them the question is whether they rise and fall together, hour by hour, once the rhythm of the day is taken away. And chance is the same two sensors, with one of them moved by a day or more.

The moments at random are always the same for the same pair. The answer does not change if you run it again, nor if you add a device on the other side of the home.

## From hundreds of pairs to a few links

A home with 50 devices has hundreds of pairs device-instrument. If you try 500 pairs and accept what happens by chance once in 100, you get five false friends.

The correction of Benjamini and Hochberg solves this. It is set so that about one link in a thousand can be there by chance. And a link must also be useful: the witness has to say yes at least 15 times out of 100 more often than by chance. In an invented home, out of 200 pairs about 40 survive.

How do we know that they are true? We join ten invented homes into one, like the flats of a building, and we look for links between devices of different flats. No such link can be true. There were 4 out of 1,425, and none of them raised an alarm: [the whole test](tested.md#ten-homes-in-one).

## When is it broken?

Each time that a device goes on, and each time that it goes off, the witness has a chance to notice. We call it a **try**, and its answer is a yes or a no. While the device works, the yeses come at their usual rate. When it breaks, they fall to the level of chance, and stay there.

For every possible day the engine asks: how much more likely are these answers if something changed on that day, than if nothing ever changed? With *h* yeses out of *n* tries, the likelihood is

```
L(h, n) = h · ln(h/n) + (n − h) · ln(1 − h/n)
```

and the evidence for a break between the first n₁ tries and the last n₂ is

```
evidence = L(h₁, n₁) + L(h₂, n₂) − L(h₁ + h₂, n₁ + n₂)
```

It says that something broke only when the evidence is greater than

```
ln(1000) + ln(n₁ + n₂)
```

A break must be **a thousand times more likely** than no break, and then there is a price to pay for having looked at every possible day. When the witness only watches the people, it must be a hundred thousand times: habits change by themselves.

**An example that you can check with a calculator.** A lamp was noticed in 94 of its first 100 tries, then it breaks. After 4 tries without a trace the evidence is 10.2, and 11.6 are needed: silence. After the fifth it is 12.5: *not working, since that day*.

At least six tries before and three after are needed, always.

## Who is to blame?

The witness says no. Is the device dead, or the witness? Six questions decide:

1. **Could the witness hear it today?** A new noisy load can make a meter deaf to a lamp of 8 W. The engine takes the noise that came after, adds the trace that the device used to leave, and counts how often it would still be noticed. If the answers could be those of a device that works, nobody is blamed.
2. **Does it still leave a trace, only smaller?** Then it is not broken, it is *weaker*: a bulb of a chandelier has gone out. It is only *good to know*. And if you began to dim that lamp, Home Assistant knows it, and the engine keeps quiet.
3. **Does it leave the whole trace, but only at times?** Then it *works only now and then*: a loose contact, a relay that sticks, commands that get lost.
4. **Did several devices lose the same witness within two days?** They have not all died in one evening: something changed at the witness, and there is one line about it.
5. **Do both of them go on as always with everybody else?** Then nothing is broken. Only this pair no longer matches, for example because one of the two was moved, and nobody is blamed.
6. **Who lost the most?** If the meter still feels everything else, the lamp is dead. If it feels nothing any more, the meter is.

If two are equally suspect, the page says that they no longer match, and that the data cannot say which one has changed.

Then comes the last question: **can somebody have wanted it?** A plug that no longer draws current may have nothing plugged into it. A camera may have been told to look away. So the engine says *not working* only when the data prove it and nobody can have wanted it. The rest is *worth a look*, and it is you who knows. [What the three words promise](checks.md)

## If it broke today, when would you know?

This is the number that we could not find anywhere else. For each device there are:

- how often its witness notices it (*hit*), and how often it would by chance (*chance*);
- the formula above, which says **how many tries** are needed to be sure;
- **how often you use it**, from your own history.

| Who watches what | Tries that it takes |
| --- | --- |
| a light sensor in the room | 4 |
| the main meter, for a blind | 4 |
| the main meter, for a lamp over 30 W | 5 |
| the main meter, for the heating | 5 |
| the main meter, for a lamp from 10 to 30 W | 7 |
| the lamps and switches, for a motion sensor | 9 |
| the main meter, for a lamp under 10 W | 18 |

Then the tries become days. The lamp of the living room makes its 5 tries in a day, the one in the attic in two months. The engine takes 400 moments of your history, imagines that the device breaks right there, and counts the days until the try that settles it. The page shows the median.

And if nobody can testify, the answer is **never**. This is the most useful word of the page.

Does it keep its promises? [We broke things in 200 invented homes to find out](tested.md#does-it-keep-its-promise).

## The main meter, without asking you

Nobody has to say which sensor measures the whole home:

1. Plugs that measure make steps. The main meter **repeats their steps**, watt for watt. The one that repeats the most plugs wins.
2. Without such plugs, it is the one that **hears more devices** switch on.
3. If nobody hears anything, the sensor that you chose in the **Energy dashboard**.
4. Only at the end, a name that sounds like it, in a few languages.

It also finds out by itself whether the meter counts backwards, how often it reads, and whether it **has three phases and no total**: then each phase vouches for its own part of the home.

## Which sensor is worth buying

For the devices that nobody sees, or that would take more than a week, the engine tries on paper:

- a light sensor in that room, that notices a lamp 95 times out of 100 and is wrong 5;
- a meter for the whole home, if there is none, with 80 and 15.

It puts them into the same formula, with the habits of your home. If you would know within a month, and at least twice as soon as today, it gives you the advice, with the days before and after. Otherwise it says nothing: a sensor that does not change the answer is money thrown away.

## What it reads, and what it never reads

It reads the states that the recorder has saved in the last 30 days, when Home Assistant started, the names of devices and areas, and which sensors you chose in the Energy dashboard. The database is opened read-only.

The starts matter because at each of them Home Assistant writes every state again. Who has written nothing since then was taken out of the recorder, or removed: it is not broken, and it is left alone. And a sensor whose last value was only written again has said nothing new: its silence began before.

It **never reads**: people, phones and trackers, zones, pictures, calendars, to-do lists, notifications, text fields, conversations, and the sensors of integrations that follow a phone from room to room. They are left out by the query itself, before the engine sees anything. Of a camera it reads only the sensors: motion, faults, connection. A sensor that you made yourself, a template for example, is read like all the others.

It does not use the network. Nothing leaves your home, there is no account, no cloud and no statistics on who uses it. What you attach to a problem report (the diagnostics) has numbers and codes, no names.

## Inside Home Assistant

The integration is small: it asks the question, keeps the answer, and shows it. The engine runs in **a process of its own**, with the lowest priority and on one processor. While it works, Home Assistant answers as usual, and when it ends all its memory goes back. If it fails, the home does not notice: there is a line in the log, and it tries again the next night.

It works with SQLite, MariaDB and PostgreSQL, whatever the recorder uses.

## The map of the code

About 2,900 lines of Python, with numpy as the only dependency.

| File | What it holds |
| --- | --- |
| [engine/export.py](../custom_components/says_who/engine/export.py) | what is read from the database, and what never is |
| [engine/house.py](../custom_components/says_who/engine/house.py) | the home in memory: who is who, what each entity said, when Home Assistant restarted |
| [engine/links.py](../custom_components/says_who/engine/links.py) | facts, witnesses, chance, links, days to notice: the heart of it |
| [engine/checks.py](../custom_components/says_who/engine/checks.py) | the [26 checks](checks.md), one function each |
| [engine/diagnose.py](../custom_components/says_who/engine/diagnose.py) | runs the checks and gives each device its card, then the advice |
| [engine/life.py](../custom_components/says_who/engine/life.py) | the last seven days: the marks of every device, and the lines to those that noticed |
| [engine/stats.py](../custom_components/says_who/engine/stats.py) | the statistics, in a hundred lines |
| [engine/words.json](../custom_components/says_who/engine/words.json) | every sentence of the page, ready to be translated |
| [frontend/says-who.js](../custom_components/says_who/frontend/says-who.js) | the page |
| [test/](../test) | the invented homes, the trial, and the test in the real Home Assistant |
