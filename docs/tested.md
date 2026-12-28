# Tested, and not

- [The problem with testing a detector](#the-problem-with-testing-a-detector)
- [The last trial](#the-last-trial)
  - [200 healthy homes](#200-healthy-homes)
  - [380 homes with one hidden fault](#380-homes-with-one-hidden-fault)
  - [With ten days of history](#with-ten-days-of-history)
  - [Ten homes in one](#ten-homes-in-one)
  - [Does it keep its promise?](#does-it-keep-its-promise)
  - [Repeat it](#repeat-it)
- [A home where everything is odd, and right](#a-home-where-everything-is-odd-and-right)
- [In the real Home Assistant](#in-the-real-home-assistant)
- [Not tested, or only a little](#not-tested-or-only-a-little)

## The problem with testing a detector

In a real home nobody knows the truth: if a detector finds nothing, is the home healthy or the detector blind? So most of the work here went into **homes where we know everything**, because we invented them.

[test/fake_house.py](../test/fake_house.py) builds a home from a number. People wake up, go to work, move from room to room and sleep. Lamps from 5 to 120 W, blinds, plugs, thermostats, a dishwasher, a television, a freezer, a water meter. A main meter that reads every 5, 10, 30 or 60 seconds; one home in five has three phases and no total, and some have no meter at all. Names in English, German, Dutch or French, and a quarter of them are just codes. Half of the consumption comes from things that Home Assistant knows nothing about. Devices stop answering for a while, and Home Assistant restarts. Then it hides a fault, and we know which one, where and when.

Says Who gets only the history, like in a real home.

## The last trial

28 December 2026, version 0.2.0. **The homes of this trial had never been used before**, and nothing in the detection was changed after seeing the results. A found fault is one that the page calls *not working* or *worth a look*; what is only *good to know* does not count.

### 200 healthy homes

31 devices each (median), with 14 to 28 days of history. Healthy does not mean that nothing changes. In a fifth of them a new noisy load arrives in the middle of the history; in a fifth somebody puts a much smaller bulb in a lamp; in a fifth they begin to dim one; a fifth has four thermostats and only one boiler. The last fifth stays as it is.

| In 200 healthy homes | Result |
| --- | --- |
| False alarms | **0** |
| Main meter recognised | 157 of 157 |
| Homes without a main meter where it made one up | 0 of 43 |
| Witnesses that the physics of the home rules out | 0 of the 2,798 that a meter or a light sensor gave, out of 39,005 pairs tried |
| Watts of each device, against the real ones | within 20% for 95% of 1,485 devices; 2% were off by more than twice |
| Devices with a witness (median) | 81% with a main meter, 83% with three phases and no total, 56% without a meter |
| Time for a diagnosis, on a PC | 3.4 seconds (median), 10.8 at most, with more of them running together |

None of the 40 lamps with a smaller bulb was called broken this time. But do not count on it: in the trial of the day before, in other homes, it happened to 3 of them. A lamp of 10 W that becomes one of 3 leaves no trace on the meter, just like a dead one. That is why the page adds "if you fitted a much smaller bulb, ignore this".

### 380 homes with one hidden fault

In 53 of them there was nowhere to hide the fault, for example a broken blind in a home without blinds. In the other 327:

| Hidden fault | Hidden | Found | With a witness | Found among those |
| --- | --- | --- | --- | --- |
| A lamp dies | 20 | 15 | 15 | **15** |
| A lamp was already dead | 20 | 3 | 3 | **3** |
| A lamp works only every other time | 20 | 7 | 16 | 7 |
| The motor of a blind dies | 12 | 4 | 5 | 4 |
| The motor was already dead | 20 | 14 | 14 | **14** |
| A heating pump dies | 7 | 4 | 4 | **4** |
| A motion sensor goes blind | 20 | 19 | 19 | **19** |
| A motion sensor was always blind | 20 | 20 | 20 | **20** |
| A sensor of the air goes silent | 16 | 16 | 16 | **16** |
| A relay welds | 15 | 15 | 15 | **15** |
| A plug measures wrong | 13 | 13 | 13 | **13** |
| The estimated watts of a lamp are far off | 19 | 16 | 19 | 16 |
| The electric line is weak | 20 | 20 | 20 | **20** |
| A machine stops when the voltage falls | 9 | 8 | 9 | 8 |
| A lamp is filed under the wrong room | 16 | 15 | 16 | 15 |
| The freezer no longer starts | 20 | 20 | 20 | **20** |
| The freezer never stops | 20 | 20 | 20 | **20** |
| Water leaks | 20 | 20 | 20 | **20** |
| A device goes away | 20 | 20 | 20 | **20** |
| **All** | **327** | **269** | **284** | **269** |

- **Alarms about healthy devices: 0.**
- **The day** of the fault was right within eight hours (median). For the lamps that work only every other time, within a day.
- **What it missed, with a witness: 15.** Nine lamps that work every other time, which are the hardest: somebody does see them working, every other time. Three estimates. A blind that was one movement short of the proof. A lamp in the wrong room that was hardly used. And a machine whose last fault was more than ten days old: the page had it, with the right cause, but only as *good to know*.
- **Without a witness: 43.** None of them was found, and **none was shown as confirmed**: for 35 the page said that nothing can tell, for 8 that they always move together with others.
- **What makes the machine stop:** right 8 times out of 9. The other time it gave no cause. It never gave a wrong one.
- Witnesses that the physics rules out: 1 of 5,566, out of 73,210 pairs tried.

### With ten days of history

Home Assistant keeps ten days if you never touched its recorder. So we did it again, with ten days for each home: 100 healthy ones, and 190 with a hidden fault.

| With ten days | Result |
| --- | --- |
| False alarms in the healthy homes | **0** |
| Alarms about healthy devices in the others | **0** |
| Faults found, among those that somebody could see | 124 of 136 |
| Devices with a witness (median) | 75% with a main meter, 74% with three phases and no total, 58% without a meter |

A shorter history does not make it say wrong things. It makes it say fewer: what you use once a week has not been used often enough.

### Ten homes in one

Is a link real, or do two things only happen at the same hour? In one home nobody can swear on it. So we joined ten invented homes into one, like the flats of a building, six times: 307 devices each (median). **Whoever vouches for a device of another flat is wrong**, and there is no doubt about it.

| Ten homes in one, six times | Result |
| --- | --- |
| Pairs tried | 94,274, and nine out of ten were between different flats |
| Links kept | 1,425 |
| Links between different flats | **4**: two from the habits of people, two between sensors of the air, none from a meter or a light sensor |
| False alarms | **0** |

On paper it should be one link in a thousand, and here it is one in 350: people get up at the same hour in every flat. This is why a link that comes from habits needs a hundred times more evidence before it can raise an alarm.

### Does it keep its promise?

"If it broke today, you would know in 3 days." In 200 more homes something broke, and we compared the days promised before the fault with those it took. In 119 there was a witness and enough days left to judge:

| | Homes | Promised | It took |
| --- | --- | --- | --- |
| Lamps | 36 | 1.0 days | 1.0 days |
| Motion sensors | 44 | 2.0 days | 2.0 days |
| Heating pumps | 25 | 0.8 days | 0.8 days |
| Blinds | 14 | 2.6 days | 2.5 days |

All but one were noticed: a lamp with a promise of 9 days was still a secret after 13. Took divided by promised: 0.90 (median), 8 times out of 10 between 0.45 and 1.52.

### Repeat it

You need Python 3.9 or newer, with numpy. These are the same homes, and each line takes a minute or two on a PC:

```
python test/trial.py healthy --homes 100 --from 9000000              then 9000300
python test/trial.py faulty --homes 95 --from 9000000                then 9001000, 9002000 and 9003000
python test/trial.py healthy --homes 100 --days 10 --from 9100000
python test/trial.py faulty --homes 95 --days 10 --from 9100000      then 9101000
python test/trial.py strangers --homes 60 --from 9000000
python test/trial.py promise --homes 200 --from 9000000
```

Another number after `--from` gives homes that nobody has ever seen, us included.

## A home where everything is odd, and right

The healthy homes of the trial are regular, and real ones are not. Real homes are full of things that look broken to a computer and make perfect sense to who lives there. So there is one more home, in [test/checks.py](../test/checks.py), with everything that we could think of:

- an aquarium that is always warmer than its room, and a wine cooler that is always colder
- an oven that has nothing to say for days, because nobody cooks
- solar panels at 380 V, a battery bank at 52 V and a car charger at 0 V
- a washing machine that reports `no_error`, a camera whose last event is `Motion alarm`, and a radio that plays *Stuck with you*
- soil that stays wet for four days after the rain, and a boiler that has been warm for a week
- a phone at 10% every night
- a ventilation with a switch that was never meant to stop it

**Version 0.1.2 raised 12 alarms in that home. Version 0.2.0 raises none.** Its twin has the same things, and everything wrong that the trial does not hide: there all the alarms must come. `python test/checks.py` looks at both in a quarter of a minute, at every change.

## In the real Home Assistant

[test/integration.py](../test/integration.py) installs the integration in a real, throwaway Home Assistant, gives it two weeks of life of an invented home and uses it as you would: adds it, waits for the diagnosis, opens the page, ignores something and thinks again, changes the settings, removes it. It runs at every change of this repository:

| Home Assistant | Database |
| --- | --- |
| 2024.10 and the current version | SQLite |
| the current version | MariaDB |
| the current version | PostgreSQL |

It also checks that Home Assistant answers as usual while the diagnosis runs, that the sensors say the same numbers as the page, that only what does not work is among the repairs, that what you ignore is still ignored the day after, that only administrators see the page, that the diagnostics hold no names, that a sensor taken out of the recorder is not called broken, and that the automation of [the guide](install.md#tell-me-when-something-breaks) sends one message, and only one.

## Not tested, or only a little

- **Real homes:** one so far. Invented homes are kinder than real ones, because whoever invents them knows what to expect, and the first real home taught us more than hundreds of them. Right after a restart, sensors that had been taken out of the recorder looked broken. And some alarms were true but useless, or said too much for the evidence they had. That is why 0.2.0 has two words, and says *not working* only when nobody can have wanted it. [Tell us about yours](https://github.com/minimalistikz-FF/says-who/issues/new?template=what-it-found.yml), above all if it was wrong.
- **Small computers:** we have not timed it on a Raspberry Pi. It uses one processor, with the lowest priority, and gives up after half an hour.
- **Very large homes:** the work grows with the number of pairs, devices times instruments. An invented home with 322 devices, 15,165 pairs, takes less than half a minute on a PC.
- **Languages:** names do not matter to it. The messages of the machines do: it recognises words for "fault" in English, German, French, Dutch, Italian and Spanish. The page is in English.
