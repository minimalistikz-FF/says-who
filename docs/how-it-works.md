# How it works

The idea in one line: **a device cannot vouch for itself, so ask another one that would have noticed.**

This page explains how the other one is found, how it is asked, and when its answer is good enough to tell you that something is broken. Nothing here is specific to a brand, a room or a language. Everything is found in the history that Home Assistant has already recorded.

- [Facts and witnesses](#facts-and-witnesses)
- [Could it notice?](#could-it-notice)
- [Four ways to ask](#four-ways-to-ask)
- [Compared with chance](#compared-with-chance)
- [From hundreds of pairs to a few links](#from-hundreds-of-pairs-to-a-few-links)
- [When is it broken?](#when-is-it-broken)
- [Who is to blame?](#who-is-to-blame)
- [If it broke today, when would you know?](#if-it-broke-today-when-would-you-know)
- [Thirty days of memory](#thirty-days-of-memory)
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
| a lamp, a switch, a player, a door, used by hand | shows that somebody was in that room, so the motion sensor in there must have noticed |
| a door | opens after its lock |
| a thermometer | feels the same air as another one in the same room |

Some can never be witnesses. Entities that Home Assistant makes out of other entities (templates, groups, estimated watts, helpers) would only repeat what they were told. Two sensors that always give the same number are a copy, not a proof. And a device cannot testify for itself, even with another of its entities.

## Could it notice?

Numbers are not enough. Who starts the washing machine often walks down the hallway a moment before, every time. The motion sensor of the hallway "notices" the washing machine nine times out of ten, no test of chance will ever object, and yet it has never felt a wash. A habit is not a proof.

So before looking at the numbers, the engine asks whether the witness could notice **from where it is**:

| Witness | What it may speak for |
| --- | --- |
| the main meter | everything in the home |
| a light sensor | the lamps and the blinds of its own room |
| a motion sensor, a camera | nothing. It is the others that speak for it: who switches on the lamp of the same room proves that it is awake. That somebody stood in front of the switch does not prove that the lamp went on |
| a door | the lock of the same room |
| a thermometer | the other thermometers of the same room |
| the meter of a plug, or of one line | what surely hangs from it: it feels it at least 8 times out of 10, at every start and at every stop. If it is a plug, the device must be in the same room |

The rooms are those that you gave to your devices in Home Assistant. **A device without a room gets no witness that depends on the room**: the engine does not guess.

The main meter feels everything, but a habit can fool it too. The computer that somebody starts right after the lamp has the same number of starts, at the same hours. So its answer is not accepted

- if the step arrives **some seconds late**: a lamp draws its current at once, the computer comes later;
- if it is **missed too often** for the noise that there is: a lamp draws the same watts every time, and what is missed without a reason is something else that often comes along;
- if the witness moved **before** the command: then it gave the command itself, through an automation;
- if a load with a meter of its own usually changes **in the same moment**, and the two cannot be told apart.

## Four ways to ask

| | Question | Used for |
| --- | --- | --- |
| **step** | did your value jump when it began, and jump back when it ended? | lamps, plugs, heating, by a power or a light sensor |
| **level** | was your value different all the time it lasted, compared with just before and just after, when it was off? | short runs (a blind) and long programmes (a dishwasher) |
| **mirror** | did you make the same step, of the same size? | plugs that measure, by the meter of the home |
| **people** | did you see somebody within a minute? | motion sensors and cameras, when somebody uses a light, a switch, a plug, a lock or a door of their room |

Real data are dirty, so an event counts only if it is a fair question:

- If **another device moved within 45 seconds**, the event is skipped: the merit could be of the other one.
- If the device was switched off again **before the witness could look**, the event is skipped. A meter that reads every 10 seconds needs the lamp to stay on for 40.
- If a thermostat calls while **another one is already calling**, the event is skipped: the boiler may be the same, and it was already on.
- If the witness was **unavailable**, or it is a motion sensor that has been on for more than six hours, it cannot testify.
- If a motion sensor **switches the lamp on by itself**, through an automation, that lamp proves nothing about the sensor.
- What comes back **at the same minute every day** is a timer, and a scene that moves other rooms too may have been started from anywhere. They prove nothing about who was in the room. A lamp that is often switched together with other rooms proves nothing at all, not even when it is alone: somebody has a button for it elsewhere.
- Steps are medians of three readings before and three after, so one wild reading changes nothing.
- The loads that already have their own plug are subtracted from the main meter. In the silence that remains, smaller things can be heard. When the plug itself is judged, its own load is put back.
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

The correction of Benjamini and Hochberg solves this. It is set so that about one link in a thousand can be there by chance. And a link must also be **convincing**: the witness has to say yes at least halfway between chance and always. If by chance it would be 20 times out of 100, it takes 60. What is real but weaker is not shown as a proof: the page says *not sure yet*. In the [invented home of the demo](https://minimalistikz-ff.github.io/says-who/demo.html), out of 257 pairs 45 survive.

How do we know that they are true? In three ways:

- we join ten invented homes into one, like the flats of a building, and look for links between devices of different flats: [none of them can be true](tested.md#ten-homes-in-one);
- we compare each link of the invented homes with [the physics of that home](tested.md#200-healthy-homes);
- we take the recordings of **real homes**, published by two universities, and put beside each device a twin that lived the same hours in another month: [whoever swears to a twin is lying](tested.md#real-homes).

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

**An example that you can check with a calculator.** A lamp was noticed in 94 of its first 100 tries, then it breaks. After 4 tries without a trace the evidence is 10.2, and 11.6 are needed: silence. After the fifth it is 12.5, and that is enough.

Then there are three rules of common sense, because one bad evening is not a fault:

- at least six tries before and three after;
- of the same hour only three tries count: a lamp switched on and off ten times in a row is one story, not ten;
- the silence must last for more than a day, and show in three different hours.

## Who is to blame?

The witness says no. Is the device dead, or the witness? Six questions decide:

1. **Could the witness hear it today?** A new noisy load can make a meter deaf to a lamp of 8 W. The engine takes the noise that came after, adds the trace that the device used to leave, and counts how often it would still be noticed. If the answers could be those of a device that works, nobody is blamed.
2. **Does it still leave a trace, only smaller?** Then it is not broken, it is *weaker*: a bulb of a chandelier has gone out. It is only *good to know*. And if you began to dim that lamp, Home Assistant knows it, and the engine keeps quiet.
3. **Does it leave the whole trace, but only at times?** Then it *works only now and then*: a loose contact, a relay that sticks, commands that get lost.
4. **Did several devices lose the same witness within three days?** They have not all died in one evening: something changed at the witness, and there is one line about it.
5. **Do both of them go on as always with everybody else?** Then nothing is broken. Only this pair no longer matches, for example because one of the two was moved, and nobody is blamed.
6. **Who lost the most?** If the meter still feels everything else, the lamp is dead. If it feels nothing any more, the meter is.

If two are equally suspect, the page says that they no longer match, and that the data cannot say which one has changed.

Then comes the last question: **can somebody have wanted it?** A plug that no longer draws current may have nothing plugged into it. A camera may have been told to look away. So the engine says *not working* only when the data prove it and nobody can have wanted it. The rest is *worth a look*, and it is you who knows. [What the three words promise](checks.md)

**When the silent one is a motion sensor**, there is one more doubt: was there anybody to see? If everybody is on holiday it is right to see nobody, while a timer switches the lamps on, or the cat walks through another room. So it is accused only for the moments when the home was lived in as usual: others were touched, and others saw somebody, at least a quarter as much as on a normal day.

## If it broke today, when would you know?

This is the number that we could not find anywhere else. For each device there are:

- how often its witness notices it (*hit*), and how often it would by chance (*chance*);
- the formula above, which says **how many tries** are needed to be sure;
- **how often you use it**, from your own history.

| Who watches what | Tries that it takes |
| --- | --- |
| a light sensor in the room | 3 |
| the main meter, for a blind | 5 |
| the main meter, for a lamp over 30 W | 6 |
| the main meter, for the heating | 6 |
| the main meter, for a lamp from 10 to 30 W | 8 |
| the lamps and switches, for a motion sensor | 13 |
| the main meter, for a lamp under 10 W | 25 |

These are the medians of 60 invented homes. Then the tries become days. The lamp of the living room makes its tries in a day or two, the one in the attic in three months. The engine takes 400 moments of your history, imagines that the device breaks right there, and counts the days until the try that settles it. The page shows the median, and never less than a day.

And if nobody can testify, the answer is **never**. This is the most useful word of the page.

Does it keep its promises? [We broke things in 200 invented homes to find out](tested.md#does-it-keep-its-promise).

## Thirty days of memory

If you never touched its settings, the recorder of Home Assistant forgets after ten days. In ten days a blind moves twenty times, and the lamp of the guest room perhaps four: too few to know who its witness is. And there is a worse trap: ten days after a lamp has died, the history holds only a dead lamp. Nothing falls any more, so nothing seems wrong.

So every night, before it is forgotten, Says Who puts the evidence aside: for each pair, when the device did something and what its witness measured then. Thirty days, and at most 150 events for each pair. It is a small file in your Home Assistant, from ten to a hundred kB. With it

- a home with ten days of history is judged almost like one with thirty, after some weeks;
- who has been a witness for more than five nights does not have to prove it again;
- **an alarm lasts as long as the fault.** It goes away when a witness notices the device again as before. With a good witness two tries are enough. With a poor one they may be luck, and it takes more: it must be 300 times more likely that the device works again than that it is still broken.

What was found and today can no longer be judged stays on the page until there is good news, or until you ignore it.

## The main meter, without asking you

Nobody has to say which sensor measures the whole home:

1. Plugs that measure make steps. The main meter **repeats their steps**, watt for watt. The one that repeats the most plugs wins.
2. Without such plugs, it is the one that **hears more devices** switch on, in more than one room. The plug of the computer seems to hear the lamp of the study, because who sits there switches on both, but only the main meter hears the whole home.
3. If nobody hears anything, the one of the days before, then the sensor that you chose in the **Energy dashboard**. A meter that does not answer for some days is still the main meter: you are told that it is silent, not that you should buy one.
4. Only at the end, a name that sounds like it, in a few languages.

It also finds out by itself whether the meter counts backwards (only a big load, or two that agree, can prove it: otherwise it is as it was yesterday), how often it reads, and whether it **has three phases and no total**: then each phase vouches for its own part of the home. If a load seems to be felt by two phases, it is taken from neither.

## Which sensor is worth buying

For the devices that nobody sees, or that would take more than a week, the engine tries on paper:

- a light sensor in that room, that notices a lamp 95 times out of 100 and is wrong 5;
- a meter for the whole home, if there is none, with 80 and 15.

It puts them into the same formula, with the habits of your home. If you would know within a month, and at least twice as soon as today, it gives you the advice, with the days before and after. Otherwise it says nothing: a sensor that does not change the answer is money thrown away.

## What it reads, and what it never reads

It reads the states that the recorder has saved in the last 30 days, when Home Assistant started, the names of devices and areas, and which sensors you chose in the Energy dashboard. The database is opened read-only. What has not changed for longer than the recorder remembers is no longer in there, so it asks Home Assistant for its present state.

It writes three small files in the folder `.storage` of your Home Assistant: the last diagnosis, what you ignored, and the thirty days of memory. Removing the integration deletes them.

The starts matter because at each of them Home Assistant writes every state again. Who has written nothing since then was taken out of the recorder, or removed: it is not broken, and it is left alone. And a sensor whose last value was only written again has said nothing new: its silence began before.

It **never reads**: people, phones and trackers, zones, pictures, calendars, to-do lists, notifications, text fields, conversations, and the sensors of integrations that follow a phone from room to room. They are left out by the query itself, before the engine sees anything. Of a camera it reads only the sensors: motion, faults, connection. A sensor that you made yourself, a template for example, is read like all the others.

It does not use the network. Nothing leaves your home, there is no account, no cloud and no statistics on who uses it. What you attach to a problem report (the diagnostics) has numbers and codes, no names.

## Inside Home Assistant

The integration is small: it asks the question, keeps the answer, and shows it. The engine runs in **a process of its own**, with the lowest priority and on one processor. While it works, Home Assistant answers as usual, and when it ends all its memory goes back. If it fails, the home does not notice: there is a line in the log, and it tries again the next night.

It works with SQLite, MariaDB and PostgreSQL, whatever the recorder uses.

## The map of the code

About 3,500 lines of Python, with numpy as the only dependency.

| File | What it holds |
| --- | --- |
| [engine/export.py](../custom_components/says_who/engine/export.py) | what is read from the database, and what never is |
| [engine/house.py](../custom_components/says_who/engine/house.py) | the home in memory: who is who, what each entity said, when Home Assistant restarted |
| [engine/kinds.py](../custom_components/says_who/engine/kinds.py) | what a device is, from what it can do, and whether two are in the same room |
| [engine/links.py](../custom_components/says_who/engine/links.py) | facts, witnesses, chance, links, days to notice: the heart of it |
| [engine/memory.py](../custom_components/says_who/engine/memory.py) | what is put aside every night, for thirty days |
| [engine/checks.py](../custom_components/says_who/engine/checks.py) | the [26 checks](checks.md), one function each |
| [engine/diagnose.py](../custom_components/says_who/engine/diagnose.py) | runs the checks and gives each device its card, then the advice |
| [engine/life.py](../custom_components/says_who/engine/life.py) | the last seven days: the marks of every device, and the lines to those that noticed |
| [engine/stats.py](../custom_components/says_who/engine/stats.py) | the statistics, in a hundred lines |
| [engine/words.json](../custom_components/says_who/engine/words.json) | every sentence of the page, ready to be translated |
| [frontend/says-who.js](../custom_components/says_who/frontend/says-who.js) | the page |
| [test/](../test) | the invented homes, the real ones, the trial, and the test in the real Home Assistant |
