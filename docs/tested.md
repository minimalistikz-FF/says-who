# Tested, and not

- [The problem with testing a detector](#the-problem-with-testing-a-detector)
- [The last trial](#the-last-trial)
  - [200 healthy homes](#200-healthy-homes)
  - [380 homes with one hidden fault](#380-homes-with-one-hidden-fault)
  - [Ten homes in one](#ten-homes-in-one)
  - [Does it keep its promise?](#does-it-keep-its-promise)
  - [Repeat it](#repeat-it)
- [In the real Home Assistant](#in-the-real-home-assistant)
- [Not tested, or only a little](#not-tested-or-only-a-little)

## The problem with testing a detector

In a real home nobody knows the truth: if a detector finds nothing, is the home healthy or the detector blind? So most of the work here went into **homes where we know everything**, because we invented them.

[test/fake_house.py](../test/fake_house.py) builds a home from a number. People wake up, go to work, move from room to room and sleep. Lamps from 5 to 120 W, blinds, plugs, thermostats, a dishwasher, a television, a freezer, a water meter. A main meter that reads every 5, 10, 30 or 60 seconds; one home in five has three phases and no total, and some have no meter at all. Names in English, German, Dutch or French, and a quarter of them are just codes. Half of the consumption comes from things that Home Assistant knows nothing about. Devices stop answering for a while, and Home Assistant restarts. Then it hides a fault, and we know which one, where and when.

Says Who gets only the history, like in a real home.

## The last trial

27 December 2026. **The homes of this trial had never been used before**, and nothing in the detection was changed after seeing the results. Version 0.1.2 only changed how it knows when Home Assistant started: it went through the same 840 homes, and gave the same answers one by one.

### 200 healthy homes

32 devices each (median). Healthy does not mean that nothing changes. In a fifth of them a new noisy load arrives in the middle of the history; in a fifth somebody puts a much smaller bulb in a lamp; in a fifth they begin to dim one; a fifth has four thermostats and only one boiler. The last fifth stays as it is.

| | |
| --- | --- |
| False alarms | **0**, apart from the smaller bulbs |
| Lamps called broken because of their smaller bulb | 3 of 40 |
| Main meter recognised | 173 of 173 |
| Homes without a main meter where it made one up | 0 of 27 |
| Witnesses that the physics of the home rules out | 0 of the 3,033 that a meter or a light sensor gave, out of 40,934 pairs tried |
| Watts of each device, against the real ones | within 20% for 96% of 1,636 devices; 2% were off by more than twice |
| Devices with a witness (median) | 83% with a main meter, 84% with three phases and no total, 57% without a meter |
| Time for a diagnosis, on a PC | 3.2 seconds (median), 8.7 at most, with more of them running together |

The smaller bulb is not a mistake that can be fixed: a lamp of 10 W that becomes one of 3 leaves no trace on the meter, just like a dead one. That is why the page adds "if it has a much smaller bulb now, that is why".

### 380 homes with one hidden fault

In 47 of them there was nowhere to hide the fault, for example a broken blind in a home without blinds. In the other 333:

| Hidden fault | Hidden | Found | With a witness | Found among those |
| --- | --- | --- | --- | --- |
| A lamp dies | 20 | 13 | 14 | 13 |
| A lamp was already dead | 20 | 4 | 4 | **4** |
| A lamp works only every other time | 20 | 11 | 16 | 11 |
| The motor of a blind dies | 17 | 2 | 1 | **1** |
| The motor was already dead | 20 | 12 | 12 | **12** |
| A heating pump dies | 10 | 9 | 6 | **6** |
| A motion sensor goes blind | 18 | 17 | 18 | 17 |
| A motion sensor was always blind | 19 | 19 | 19 | **19** |
| A sensor of the air goes silent | 15 | 15 | 15 | **15** |
| A relay welds | 16 | 16 | 16 | **16** |
| A plug measures wrong | 14 | 14 | 14 | **14** |
| The estimated watts of a lamp are far off | 20 | 16 | 20 | 16 |
| The electric line is weak | 20 | 19 | 20 | 19 |
| A machine stops when the voltage falls | 9 | 9 | 9 | **9** |
| A lamp is filed under the wrong room | 15 | 15 | 15 | **15** |
| The freezer no longer starts | 20 | 20 | 20 | **20** |
| The freezer never stops | 20 | 20 | 20 | **20** |
| Water leaks | 20 | 20 | 20 | **20** |
| A device goes away | 20 | 20 | 20 | **20** |
| **All** | **333** | **271** | **279** | **267** |

- **Alarms about healthy devices: 0.**
- **The day** of the fault was right within half a day (median). For the lamps that work only every other time, within one day.
- **What it missed, with a witness: 12.** Five lamps that work every other time, which are the hardest. Four estimates, three of them where the meter reads only every 30 or 60 seconds. A lamp that was hardly used after it died, a weak line, and a motion sensor with nothing near it that people use often: for that one the page had promised four months.
- **Without a witness: 54.** Four were found in another way: three heating pumps, because the room did not get warmer, and a blind that always moves together with another one. 49 were shown as *nobody can tell* or *almost*. The last one, a heating pump, was **shown as working**, because over the whole history the room had got warmer 81 times out of 100.
- **What makes the machine stop:** right 7 times out of 9. The other two times it gave no cause. It never gave a wrong one.
- Witnesses that the physics rules out: 0 of 5,762, out of 79,317 pairs tried.

### Ten homes in one

Is a link real, or do two things only happen at the same hour? In one home nobody can swear on it. So we joined ten invented homes into one, like the flats of a building, six times: 330 devices each. **Whoever vouches for a device of another flat is wrong**, and there is no doubt about it.

| | |
| --- | --- |
| Pairs tried | 112,508, and nine out of ten were between different flats |
| Links kept | 1,497 |
| Links between different flats | **7**: four from the habits of people, three between sensors of the air, none from a meter or a light sensor |
| False alarms | **0** |

On paper it should be one link in a thousand, and here it is one in two hundred: people get up at the same hour in every flat. This is why a link that comes from habits needs a hundred times more evidence before it can raise an alarm.

### Does it keep its promise?

"If it broke today, you would know in 3 days." In 200 more homes something broke, and we compared the days promised before the fault with those it took. In 114 there was a witness and enough days left to judge:

| | Homes | Promised | It took |
| --- | --- | --- | --- |
| Lamps | 35 | 0.9 days | 1.2 days |
| Motion sensors | 46 | 2.0 days | 1.8 days |
| Heating pumps | 24 | 0.6 days | 0.5 days |
| Blinds | 9 | 3.5 days | 2.4 days |

All of them were noticed. Took divided by promised: 0.91 (median), 8 times out of 10 between 0.47 and 1.73.

### Repeat it

You need Python 3.9 or newer, with numpy. These are the same homes, and each line takes a minute or two on a PC:

```
python test/trial.py healthy --homes 100 --from 7000000        then 7000300
python test/trial.py faulty --homes 95 --from 7000000          then 7001000, 7002000 and 7003000
python test/trial.py strangers --homes 60 --from 7000000
python test/trial.py promise --homes 200 --from 7000000
```

Another number after `--from` gives homes that nobody has ever seen, us included. `python test/checks.py` takes a few seconds: one home with everything wrong that the trial does not hide, and its healthy twin, where every check must keep quiet.

## In the real Home Assistant

[test/integration.py](../test/integration.py) installs the integration in a real, throwaway Home Assistant, gives it two weeks of life of an invented home and uses it as you would: adds it, waits for the diagnosis, opens the page, changes the settings, removes it. It runs at every change of this repository:

| Home Assistant | Database |
| --- | --- |
| 2024.10 and the current version | SQLite |
| the current version | MariaDB |
| the current version | PostgreSQL |

It also checks that Home Assistant answers as usual while the diagnosis runs, that only administrators see the page, that the diagnostics hold no names, that a sensor taken out of the recorder is not called broken, and that the automation of [the guide](install.md#tell-me-when-something-breaks) sends one message, and only one.

## Not tested, or only a little

- **Real homes:** one so far. Invented homes are kinder than real ones, because whoever invents them knows what to expect. The first real Home Assistant proved it in two minutes: right after the restart, sensors that had been taken out of the recorder days before looked broken. No invented home did that. Now they do, at every change. [Tell us about yours](https://github.com/minimalistikz-FF/says-who/issues/new?template=what-it-found.yml), above all if it was wrong.
- **Small computers:** we have not timed it on a Raspberry Pi. It uses one processor, with the lowest priority, and gives up after half an hour.
- **Very large homes:** the work grows with the number of pairs, devices times instruments. An invented home with 329 devices, 17,213 pairs, takes 18 seconds on a PC.
- **Languages:** names do not matter to it. The messages of the machines do: it recognises words for "fault" in English, German, French, Dutch, Italian and Spanish. The page is in English.
