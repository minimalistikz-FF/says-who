# Tested, and not

- [The problem with testing a detector](#the-problem-with-testing-a-detector)
- [What the first real home taught us](#what-the-first-real-home-taught-us)
- [Real homes](#real-homes)
  - [As they are](#as-they-are)
  - [Broken in secret](#broken-in-secret)
  - [Who swears to a stranger?](#who-swears-to-a-stranger)
- [Invented homes](#invented-homes)
  - [200 healthy homes](#200-healthy-homes)
  - [380 homes with one hidden fault](#380-homes-with-one-hidden-fault)
  - [With ten days of history](#with-ten-days-of-history)
  - [Night after night](#night-after-night)
  - [Ten homes in one](#ten-homes-in-one)
  - [Does it keep its promise?](#does-it-keep-its-promise)
- [A home where everything is odd, and right](#a-home-where-everything-is-odd-and-right)
- [In the real Home Assistant](#in-the-real-home-assistant)
- [Repeat it](#repeat-it)
- [Not tested, or only a little](#not-tested-or-only-a-little)

## The problem with testing a detector

In a real home nobody knows the truth: if a detector finds nothing, is the home healthy or the detector blind? So we do it in two ways, and each one covers what the other cannot:

- **real homes**, whose recordings two universities have published. Life in there is as messy as it is, and nobody can have made it easy for us. We read every alarm against the raw data, and then we break things in the recording, in secret;
- **invented homes**, where we know everything, because we made them.

All the numbers of this page are from version 0.2.0, 28 December 2026.

**The invented homes of these trials had never been used before**, and nothing in the detection was changed after seeing their results. It took us three attempts to be able to write this sentence. Each time that a trial, on invented or real homes, showed an alarm that was wrong, we corrected the engine, put a test for that error in [test/checks.py](../test/checks.py), threw those homes away and started again with new ones. These are the errors that we found on the last day:

- a lamp that worked was called *not working*, because a small plug had convinced the engine that a meter counted backwards;
- a plug was doubted, because its own load had been subtracted from the meter;
- two motion sensors were doubted, because the guests had left and their lamps were switched off from afar;
- a heater that goes on every few minutes was compared with a moment earlier, when it was already on;
- a microwave that had only defrosted for some days was said to be felt "no more than by chance", and it was not true.

**The real homes, instead, we know by now**: there are only so many of them. [Below](#as-they-are) you find also how it went the first time.

## What the first real home taught us

Version 0.1 had passed every trial in the invented homes. Then it went to live in a real one, and said that a motion sensor had noticed an appliance nine times out of ten. In another room.

The number was right, and the sentence was nonsense. Who starts the appliance walks past that sensor a moment before, every time. Our invented people had no such habits, so the trial could not see it. Now they have them, and in 100 healthy homes of that kind **version 0.1.2 gives 3,536 of its 6,357 links to witnesses that could not have noticed**, and raises 52 false alarms.

Three things changed:

- **a witness must be able to notice from where it is**, before anybody looks at the numbers: [the rules](how-it-works.md#could-it-notice);
- **the invented people have habits now**: they walk the same way to the same machine, and switch on the computer right after the lamp;
- **we went to look for real homes**, many of them.

## Real homes

| | Where | What was recorded |
| --- | --- | --- |
| **REFIT** | 20 homes in the United Kingdom, almost two years | the main meter, and nine appliances with a meter each, every 8 seconds |
| **CASAS** | 80 homes in the United States, from two weeks to four years | motion sensors, doors, light and temperature |

Says Who sees them as Home Assistant would have kept them if nobody had touched its settings: ten days of history, one diagnosis every night, and its own memory of the nights before. Of an appliance it is told only when it is on, like a switch that does not measure.

These homes taught us a lot: people who cook use three things at once, solar panels turn a meter upside down, and a main meter that is silent for a week is still the main meter.

### As they are

Nobody wrote down what broke in those homes. So we took every alarm and read the raw data next to it.

| | Homes | Nights | Alarms | Alarms that the raw data deny | Nights with an alarm on the page |
| --- | --- | --- | --- | --- | --- |
| REFIT | 20 | 6,590 | 49 | **2** | 2.7% |
| CASAS | 80 | 2,682 | 36 | **0** | 10.1% |

Together they are more than 25 years of nights. This is what the alarms were:

- **In REFIT the main meter itself was the problem 46 times out of 49.** 37 times it had not answered for a day or more. 9 times it was frozen, always in the same two homes: it kept repeating the same number, for minutes or for hours, while a kettle was drawing 1,600 W. Then Says Who says *Main meter no longer notices 4 devices*, but at times it says it of a single device, and there the culprit is not the one that it names.
- **Once it was the plug**, of a computer: it had begun to report powers like 512 and 2,048 W, that the main meter never felt.
- **Twice it was wrong.** A dishwasher was *working only now and then* for one night, and a tumble dryer *no longer felt* for ten. Both worked. In both cases the plug and the main meter had written the same start some time apart.
- **In CASAS they were sensors**: motion sensors that stopped, or that stayed on for days, and thermometers that went quiet. The nights with an alarm are many because a sensor that died stays on the page until somebody replaces it, or presses *Ignore*. Here nobody could.

None of the 49 alarms of REFIT was called *not working*, and 5 of the 36 of CASAS were: three motion sensors that had stopped seeing anybody, and two thermometers that had stopped speaking.

**We know these months by now, and the engine was corrected on them**, so read this table as what it does in homes that it has already met. The fair test was the first look at the last third of the REFIT months, when we believed that the engine was finished: 21 alarms in 2,114 nights, and 3 were wrong. One of the three was the heater that you find at the top of this page. The other two are those above.

### Broken in secret

In the same recordings we broke one thing at a time, and repaired it two weeks later. In REFIT the switch of an appliance goes on and off at the hours of another month, so the main meter cannot have noticed it. In CASAS a motion sensor keeps answering, and notices nobody any more. Only what had a witness on the night before can be broken in this trial. And it counts only if somebody could know: we left out 6 appliances that nobody used in those two weeks, and 8 in two homes where the whole recording, main meter included, had stopped for all that time. There Says Who said nothing at all.

| | Appliances (REFIT) | Motion sensors (CASAS) |
| --- | --- | --- |
| Broken | 152 | 80 |
| Found within the two weeks | **128** | **76** |
| Time to know (median) | 2.9 days | 1.9 days |
| Nine out of ten within | 9.2 days | 4.9 days |
| The day it broke was wrong by (median) | 0.7 days | 0.2 days |
| Then on the page, until it was repaired | 96% of the nights | 100% of the nights |
| After the repair, gone in (median) | 1.9 days | 0.9 days |
| Still there ten days after the repair | 4 | 1 |

What is used often is found: 113 of the 126 appliances that were used ten times or more. Of the other 26 it found 15. In a real kitchen many things go on together, and an event that could belong to something else is not counted. With fewer than three that count it does not judge.

**We corrected this trial on the day it was published.** Before, it took the watts of the appliance out of the main meter, and it said 112 of 167. When we looked at the misses one by one, we saw that this made the meter drop some seconds before each use, which never happens in a home, and the engine was right not to trust it. Now the meter is left as it was recorded. The engine is the same. No appliance was called *not working*: a plug that draws nothing may simply have nothing plugged into it, so they are all *worth a look*. Of the 76 sensors, 45 were called *not working*.

### Who swears to a stranger?

Beside each sensor we put a twin: the recording of the same one, or of one like it, from another month. It has the right habits, at the right hours, on the right days of the week. But it never lived in those days, so **nobody can have noticed it**, and whoever vouches for it is wrong.

| | Twins | Vouched for, on any night |
| --- | --- | --- |
| REFIT | 981 | **2** |
| CASAS | 42 | **0** |

## Invented homes

[test/fake_house.py](../test/fake_house.py) builds a home from a number. People wake up, go to work, walk from room to room, always the same way to the same machine, and sleep. Lamps from 5 to 120 W, blinds, plugs, thermostats, a dishwasher, a television, a freezer, a water meter. A main meter that reads every 5, 10, 30 or 60 seconds; one home in five has three phases and no total, and some have no meter at all. Names in English, German, Dutch or French, and a quarter of them are just codes. Half of the consumption comes from things that Home Assistant knows nothing about. Devices stop answering for a while, and Home Assistant restarts. Then it hides a fault, and we know which one, where and when.

Says Who gets only the history, like in a real home.

### 200 healthy homes

35 devices each (median), with 14 to 28 days of history. Healthy does not mean that nothing changes. In a fifth of them a new noisy load arrives in the middle of the history; in a fifth somebody puts a much smaller bulb in a lamp; in a fifth they begin to dim one; a fifth has four thermostats and only one boiler. The last fifth stays as it is.

| In 200 healthy homes | Result |
| --- | --- |
| False alarms | **0** |
| Main meter recognised | 161 of 161 |
| Homes without a main meter where it made one up | 0 of 39 |
| Witnesses that the physics of the home rules out | 0 of 4,786, out of 31,230 pairs tried |
| Watts of each device, against the real ones | within 20% for 94% of 1,829 devices; 1% were off by more than twice |
| Devices with a witness (median) | 69% with a main meter, 72% with three phases and no total, 42% without a meter |
| Time for a diagnosis, on a PC | 7.6 seconds (median), with many of them running together |

The fifth with the smaller bulb is the most difficult: it draws a third of what the old one did, and in the noise of a home that is not far from a dead lamp. In none of those 40 homes did it raise an alarm.

### 380 homes with one hidden fault

In 47 of them there was nowhere to hide the fault, for example a broken blind in a home without blinds. In the other 333:

| Hidden fault | Hidden | With a witness | Found among those | *Not working* | Only *good to know* |
| --- | --- | --- | --- | --- | --- |
| A lamp dies | 20 | 15 | **12** | 7 |  |
| A lamp was already dead | 20 | 4 | **4** | 0 | 4 |
| A lamp works only at times | 20 | 16 | **3** | 0 |  |
| A blind stops moving | 11 | 7 | **6** | 6 |  |
| A blind never moved | 20 | 12 | **11** | 0 |  |
| The heating stops drawing current | 10 | 8 | **8** | 0 |  |
| A motion sensor goes blind | 19 | 18 | **17** | 17 |  |
| A motion sensor was already blind | 20 | 20 | **20** | 0 |  |
| A thermometer repeats the same value | 19 | 19 | **19** | 19 |  |
| A relay welds | 13 | 13 | **12** | 12 |  |
| A plug measures wrong | 14 | 14 | **14** | 0 |  |
| A weak electric line | 20 | 20 | **20** | 0 |  |
| A machine that stops when something else starts | 11 | 11 | **11** | 0 |  |
| A lamp in the wrong room | 16 | 16 | **16** | 0 |  |
| Estimated watts far off | 20 | 20 | **14** | 0 | 14 |
| A freezer stops | 20 | 20 | **20** | 20 |  |
| A freezer never stops | 20 | 20 | **20** | 0 |  |
| A water leak | 20 | 20 | **20** | 0 |  |
| A device goes away | 20 | 20 | **20** | 11 |  |
| **All** | **333** | **293** | **267** | **92** | **18** |

What it missed, and what it got wrong:

- **A lamp that works only at times** is the hardest: 3 out of 16. The meter still feels it half of the times, and to be sure takes more uses than two weeks give.
- **Estimated watts that are far off** are shown only as *good to know*, and 6 out of 20 not at all: something else may always go on with that lamp, and then nobody can say whose watts they are.
- **40 faults had no witness**: lamps and blinds that draw too little for the noise of their home, or are used too seldom, or live in a home without a meter. For those the page says *Nothing can tell*, and not one of them was shown as confirmed.
- **Alarms about healthy devices: 0** in all 380 homes.
- **One link out of 9,344 was wrong**: a kitchen lamp was given to the wrong one of three phases.
- The day on which it broke is wrong by a fifth of a day (median).

### With ten days of history

Home Assistant keeps ten days if you never touched its recorder. This is the first night with such a home, before there is any memory: 100 healthy ones, and 190 with a hidden fault.

| With ten days | Result |
| --- | --- |
| False alarms in the healthy homes | **0** |
| Alarms about healthy devices in the others | **0** |
| Faults found, among those that somebody could see | 107 of 130 |
| Devices with a witness (median) | 63% with a main meter |

A shorter history does not make it say wrong things. It makes it say fewer: what you use once a week has not been used often enough. The memory of the next weeks repairs that.

### Night after night

One diagnosis can be lucky. So we looked at 60 healthy homes every night for a month, again with ten days of history and what was remembered. That is 1,800 nights, more than 4 years of a home.

| | Result |
| --- | --- |
| False alarms | **1** |
| Nights with a false alarm on the page | 0.3% |

The false alarm was a *worth a look*, about a motion sensor that noticed nobody any more. It was right to notice nobody: the guests of that room had left, while a plug in there went on being switched. It stayed on the page for five nights.

And in 49 other homes something broke, and was repaired two weeks later:

| What broke | With a witness | Found | Time to know (median) | On the page until repaired | Gone after the repair (median) |
| --- | --- | --- | --- | --- | --- |
| A lamp dies | 12 | **12** | 2.3 days | 100% of the nights | 1.2 days |
| A motion sensor goes blind | 8 | **8** | 2.4 days | 100% of the nights | 1.1 days |
| A blind stops moving | 5 | **5** | 3.2 days | 100% of the nights | 2.1 days |
| The heating stops drawing current | 7 | **7** | 1.8 days | 99% of the nights | 1.2 days |
| A thermometer repeats the same value | 10 | **10** | 0.9 days | 100% of the nights | 0.7 days |

### Ten homes in one

Is a link real, or do two things only happen at the same hour? In one home nobody can swear on it. So we joined ten invented homes into one, like the flats of a building, six times: 358 devices each (median). **Whoever vouches for a device of another flat is wrong**, and there is no doubt about it.

| Ten homes in one, six times | Result |
| --- | --- |
| Pairs tried | 51,866 |
| Links kept | 860 |
| Links between different flats | **0** |
| False alarms | **0** |

### Does it keep its promise?

"If it broke today, you would know in 3 days." In 200 more homes something broke, and we compared the days promised before the fault with those it took. In 107 there was a witness and enough days left to judge:

| | Homes | Promised | It took |
| --- | --- | --- | --- |
| A lamp dies | 36 | 1.3 days | 1.8 days |
| A motion sensor goes blind | 42 | 3.0 days | 2.2 days |
| The heating stops drawing current | 18 | 1.0 days | 1.1 days |
| A blind stops moving | 11 | 3.4 days | 2.6 days |

Home by home, it took 0.87 times what was promised (median), and 8 times out of 10 between 0.46 and 1.88 times. In 2 homes of the 107 it had not noticed by the end of the history, 12 and 15 days after the fault.

## A home where everything is odd, and right

Real homes are full of things that look broken to a computer and make perfect sense to who lives there. So there is one more home, in [test/checks.py](../test/checks.py), with everything that we could think of:

- an aquarium that is always warmer than its room, and a wine cooler that is always colder
- an oven that has nothing to say for days, because nobody cooks
- two doors of the same fridge, that open when they like
- solar panels at 380 V, a battery bank at 52 V and a car charger at 0 V
- a washing machine that reports `no_error`, a camera whose last event is `Motion alarm`, and a radio that plays *Stuck with you*
- soil that stays wet for four days after the rain, and a boiler that has been warm for a week
- a phone at 10% every night
- a ventilation with a switch that was never meant to stop it

**Version 0.1.2 raises 17 alarms in that home. Version 0.2.0 raises none.** Its twin has the same things, and everything wrong that the trial does not hide: there all the alarms must come. `python test/checks.py` looks at both in about a minute, at every change.

## In the real Home Assistant

[test/integration.py](../test/integration.py) installs the integration in a real, throwaway Home Assistant, gives it two weeks of life of an invented home and uses it as you would: adds it, waits for the diagnosis, opens the page, ignores something and thinks again, changes the settings, removes it. It runs at every change of this repository:

| Home Assistant | Database |
| --- | --- |
| 2024.10 and the current version | SQLite |
| the current version | MariaDB |
| the current version | PostgreSQL |

It also checks that Home Assistant answers as usual while the diagnosis runs, that the sensors say the same numbers as the page, that only what does not work is among the repairs, that what you ignore is still ignored the day after, that only administrators see the page, that the diagnostics hold no names, that a sensor taken out of the recorder is not called broken, and that the automation of [the guide](install.md#tell-me-when-something-breaks) sends one message, and only one.

## Repeat it

You need Python 3.9 or newer, with numpy. The invented homes are the same for everybody:

```
python test/trial.py healthy --homes 100 --from 14000000              then 14000300
python test/trial.py faulty --homes 95 --from 14000000                then 14001000, 14002000 and 14003000
python test/trial.py healthy --homes 100 --days 10 --from 14100000
python test/trial.py faulty --homes 95 --days 10 --from 14100000      then 14101000
python test/trial.py nights --homes 60 --from 14000000                about half an hour
python test/trial.py strangers --homes 60 --from 14000000
python test/trial.py promise --homes 200 --from 14000000
```

Another number after `--from` gives homes that nobody has ever seen, us included.

The real homes are not in this repository, because they are not ours. Download [REFIT](https://doi.org/10.5281/zenodo.5063428) and [CASAS](https://doi.org/10.5281/zenodo.15708568), and:

```
python test/real_homes.py refit <folder> --from 0                     then 65 and 120. casas: 0, 120 and 175
python test/real_homes.py refit <folder> broken --from 65             then casas, --from 0
python test/real_homes.py casas <folder> twins --from 0
```

Both are published under the [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) licence, and we are grateful to who recorded them, and to who let them in:

- D. Murray, L. Stankovic, V. Stankovic, *An electrical load measurements dataset of United Kingdom households from a two-year longitudinal study*, Scientific Data 4:160122, 2017. [Article](https://doi.org/10.1038/sdata.2016.122), [data](https://doi.org/10.15129/9ab14b0e-19ac-4279-938f-27f643078cec)
- D. J. Cook, A. S. Crandall, B. L. Thomas, N. C. Krishnan, *CASAS: A Smart Home in a Box*, IEEE Computer 46(7):62-69, 2013. [Article](https://doi.org/10.1109/MC.2012.328), [data](https://doi.org/10.5281/zenodo.15708568)

## Not tested, or only a little

- **Real Home Assistant homes: one so far.** The recordings of the two universities have real people and real meters, but not the hundred brands, names and oddities of a Home Assistant that somebody has built for years. [Tell us about yours](https://github.com/minimalistikz-FF/says-who/issues/new?template=what-it-found.yml), above all if it was wrong.
- **Lamps in real homes:** those recordings have appliances and motion sensors, and no lamp that says when it is on. For the lamps we have only the invented homes, and that one real home.
- **Small computers:** we have not timed it on a Raspberry Pi. It uses one processor, with the lowest priority, and gives up after half an hour.
- **Very large homes:** the work grows with the number of pairs, devices times instruments. An invented building with 358 devices takes 113 seconds on a PC.
- **Languages:** names do not matter to it. The messages of the machines do: it recognises words for "fault" in English, German, French, Dutch, Italian and Spanish. The page is in English.
