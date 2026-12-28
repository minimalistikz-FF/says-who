"""Draws the pictures of this repository next to this file:

    python docs/images/draw.py

The sheets of the README and two of its buttons come in a light and a dark version; the opening picture, the icon and the preview for links have the colour of the
project. All shapes and letters are original, by minimalistikz.
"""
from math import cos, pi, sin
from pathlib import Path

from letters import letters, width

THEMES = {
    "light": {"ink": "#141414", "paper": "#ffffff", "shade": "#dcdcd7", "faint": "#a9a9a3", "amber": "#f5a000", "red": "#dc3626", "mint": "#12a678"},
    "dark": {"ink": "#eef1f4", "paper": "#161b22", "shade": "#3b434d", "faint": "#69727d", "amber": "#ffb327", "red": "#ff6a5a", "mint": "#4fd6a8"},
}
POSTER = {"ink": "#000", "paper": "#fff", "shade": "#e4ddcb", "faint": "#000", "amber": "#ffb31a", "red": "#d92d20", "mint": "#4fd6a8"}
FIELD, BEAM = "#4fd6a8", "#fff3bf"
LINE = 4

STYLE = """
.ink{{fill:{ink}}}.paper{{fill:{paper};stroke:{ink}}}.shade{{fill:{shade};stroke:{ink}}}.tone{{fill:{shade};stroke:none}}
.line{{fill:none;stroke:{ink}}}.faint{{fill:none;stroke:{faint}}}.amber{{fill:{amber};stroke:{ink}}}.red{{fill:{red};stroke:{ink}}}.mint{{fill:none;stroke:{mint}}}.stop{{fill:none;stroke:{red}}}.dot{{fill:{mint};stroke:none}}
.beam{{fill:%s}}.white{{fill:none;stroke:#fff}}.warn{{fill:none;stroke:#000}}.nobody{{fill:none;stroke:{ink};stroke-dasharray:2 11}}
@media (prefers-reduced-motion:no-preference){{{motion}}}
""" % BEAM


def group(x, y, scale, body, turn=0):
    """Lines keep the same thickness at every scale."""
    rotate = f" rotate({turn})" if turn else ""
    return f'<g transform="translate({x} {y}){rotate} scale({scale})" stroke-width="{LINE / scale:.3f}">{body}</g>'


def part(name, body):
    return f'<g class="{name}">{body}</g>'


def balloon(x, y, w, h, side, at, tip, r=26, base=15):
    """A speech balloon: x, y is its top left corner; the tail leaves `side` (l, r, t, b) at the coordinate `at` and ends in `tip`."""
    a, b, tail = x + w, y + h, "L{:.0f} {:.0f}L".format(*tip)
    t = {q: "" for q in "trbl"}
    t[side] = {"t": f"H{at - base}{tail}{at + base} {y}", "r": f"V{at - base}{tail}{a} {at + base}", "b": f"H{at + base}{tail}{at - base} {b}", "l": f"V{at + base}{tail}{x} {at - base}"}[side]
    return (
        f'<path d="M{x + r} {y}{t["t"]}H{a - r}A{r} {r} 0 0 1 {a} {y + r}{t["r"]}V{b - r}A{r} {r} 0 0 1 {a - r} {b}{t["b"]}H{x + r}A{r} {r} 0 0 1 {x} {b - r}{t["l"]}V{y + r}A{r} {r} 0 0 1 {x + r} {y}Z" class="paper"/>'
    )


def says(lines, cx, y, size, side, tip, at=None, room=(30, 26), lead=1.62, r=26, base=15):
    """A balloon as large as its words, centred on cx."""
    w = max(width(q, size) for q in lines) + 2 * room[0]
    h = size * (1 + lead * (len(lines) - 1)) + 2 * room[1]
    x = round(cx - w / 2)
    at = at if at is not None else (cx if side in "tb" else y + h / 2)
    return balloon(x, y, round(w), round(h), side, round(at), tip, r, base) + "".join(letters(q, cx, y + room[1] + size * (1 + lead * i), size, "middle") for i, q in enumerate(lines))


def pendant(x, y, lit=True, floor=600):
    """Hangs from the top edge, and its light reaches the floor; y is the lower edge of the shade. A burnt bulb keeps its place, with a crack."""
    light = part("beam1", f'<path d="M{x - 60} {y}L{x - 60 - (floor - y) * .205:.0f} {floor}H{x + 60 + (floor - y) * .205:.0f}L{x + 60} {y}Z" class="beam"/>') if lit else ""
    glass = f'<path d="M{x - 27} {y}a27 27 0 0 0 54 0Z" class="{{}}"/>'
    glass = glass.format("shade") + (part("glow1", glass.format("amber")) if lit else f'<path d="M{x - 8} {y + 1}l9 9-7 7 8 9" class="line" stroke-width="3"/>')
    return light + glass + f'<path d="M{x} -10V{y - 62}" class="line"/><path d="M{x - 19} {y - 62}H{x + 19}L{x + 74} {y}H{x - 74}Z" class="paper"/>'


def dial(cx, cy, r, turn, name="needle"):
    """The dial of a meter, with its needle: 0 degrees points up."""
    marks = "".join(f'<path d="M{cx + r * .80 * sin(a):.1f} {cy - r * .80 * cos(a):.1f}L{cx + r * sin(a):.1f} {cy - r * cos(a):.1f}" class="line" stroke-width="3"/>' for a in (pi * q / 180 for q in range(-70, 71, 20)))
    edge = [f"{cx + r * sin(a):.1f} {cy - r * cos(a):.1f}" for a in (-70 * pi / 180, 70 * pi / 180)]
    needle = f'<g class="{name}" style="transform-origin:{cx}px {cy}px"><path d="M{cx} {cy}V{cy - r * .74:.1f}" class="stop" stroke-width="6"/></g>'
    return f'<path d="M{edge[0]}A{r} {r} 0 0 1 {edge[1]}" class="line"/>{marks}<g transform="rotate({turn} {cx} {cy})">{needle}</g><circle cx="{cx}" cy="{cy}" r="8" class="ink"/>'


def meter(x, y, turn=12, reading="14 W"):
    """The witness: an electricity meter, 190 by 236. x is the middle, y the top."""
    return (
        f'<rect x="{x - 95 + 7}" y="{y + 7}" width="190" height="236" rx="28" class="shade"/><rect x="{x - 95}" y="{y}" width="190" height="236" rx="28" class="paper"/>'
        + dial(x, y + 112, 74, turn)
        + f'<rect x="{x - 62}" y="{y + 150}" width="124" height="56" rx="10" class="shade"/>' + reading
    )


def verdict(x, y, good):
    """Confirmed or denied."""
    mark = f'<path d="M{x - 12} {y + 1}l8 9 16-19" fill="none" stroke="#fff" stroke-width="6"/>' if good else f'<path d="M{x - 9} {y - 9}l18 18m0-18l-18 18" fill="none" stroke="#fff" stroke-width="6"/>'
    return f'<circle cx="{x}" cy="{y}" r="25" class="{"ink" if good else "red"}"/>{mark}'


def eye(x, y, r):
    """An eye as wide as 2 r."""
    return f'<path d="M{x - r} {y}Q{x} {y - r * 1.12:.1f} {x + r} {y}Q{x} {y + r * 1.12:.1f} {x - r} {y}Z" class="paper"/><circle cx="{x}" cy="{y}" r="{r * .33:.1f}" class="ink"/>'


def hero():
    """Twelve seconds: two lamps say that they are on. A witness saw only one of them."""
    reading = part("before", letters("0 W", 600, 460, 27, "middle")) + part("after", letters("14 W", 600, 460, 27, "middle"))
    body = (
        pendant(160, 196) + pendant(1040, 196, False)
        + part("ask", letters("Says who?", 600, 158, 66, "middle"))
        + meter(600, 270, 12, reading)
        + part("say1", says(["I'm on."], 160, 292, 34, "t", (160, 244)))
        + part("saw1", says(["I saw", "14 watts."], 362, 390, 29, "r", (500, 454)) + verdict(268, 512, True))
        + part("say2", says(["I'm on."], 1040, 292, 34, "t", (1040, 244)))
        + part("saw2", says(["I saw", "nothing."], 842, 390, 29, "l", (706, 454)) + verdict(932, 512, False))
    )
    return "Two lamps say that they are on. The electricity meter saw 14 watts for the first and nothing for the second: that one is broken", body


# Percent of the twelve seconds: 6 the first lamp, 14 who says so, 22 the meter, 42 the second lamp, 50 who says so, 58 the meter, 94 again from the start.
STORY = """
.beam1,.glow1,.say1,.say2,.saw1,.saw2,.ask,.needle,.before,.after{animation:12s infinite both}
.beam1{animation-name:beam1}@keyframes beam1{0%,6%{opacity:0}7%,95%{opacity:1}98%,100%{opacity:0}}
.glow1{animation-name:beam1}
.say1{transform-box:fill-box;transform-origin:50% 0;animation-name:say1}@keyframes say1{0%,8%{opacity:0;transform:scale(.6)}10%,95%{opacity:1;transform:none}98%,100%{opacity:0;transform:none}}
.saw1{transform-box:fill-box;transform-origin:100% 40%;animation-name:saw1}@keyframes saw1{0%,25%{opacity:0;transform:scale(.6)}27%,95%{opacity:1;transform:none}98%,100%{opacity:0;transform:none}}
.say2{transform-box:fill-box;transform-origin:50% 0;animation-name:say2}@keyframes say2{0%,43%{opacity:0;transform:scale(.6)}45%,95%{opacity:1;transform:none}98%,100%{opacity:0;transform:none}}
.saw2{transform-box:fill-box;transform-origin:0 40%;animation-name:saw2}@keyframes saw2{0%,60%{opacity:0;transform:scale(.6)}62%,95%{opacity:1;transform:none}98%,100%{opacity:0;transform:none}}
.ask{transform-box:fill-box;transform-origin:center;animation-name:ask}@keyframes ask{0%,15%{opacity:0;transform:scale(.8)}17%{opacity:1;transform:scale(1.08)}19%,49%{opacity:1;transform:none}52%{transform:scale(1.12)}55%,95%{opacity:1;transform:none}98%,100%{opacity:0;transform:none}}
.needle{animation-name:needle;animation-timing-function:ease-out}@keyframes needle{0%,6%{transform:rotate(-78deg)}8%{transform:rotate(10deg)}9.500%{transform:rotate(-4deg)}11%,95%{transform:none}99%,100%{transform:rotate(-78deg)}}
.before{animation-name:before}@keyframes before{0%,7%{opacity:1}8%,96%{opacity:0}97%,100%{opacity:1}}
.after{animation-name:after}@keyframes after{0%,7%{opacity:0}8%,96%{opacity:1}97%,100%{opacity:0}}
"""


def panels(drawings):
    """Numbered steps, two by two, with a line of words each."""
    rows = len(drawings) // 2
    out = [f'<path d="{"".join(f"M600 {360 * i + 24}V{360 * i + 336}" for i in range(rows))}{"".join(f"M24 {360 * i}H576M624 {360 * i}H1176" for i in range(1, rows))}" class="faint" stroke-width="3"/>']
    for i, (drawing, words) in enumerate(drawings):
        out.append(f'<g transform="translate({600 * (i % 2)} {360 * (i // 2)})">{letters(str(i + 1), 30, 68, 40)}{letters(words, 78, 62, 28)}{drawing}</g>')
    return "".join(out)


def small_lamp(x, y, size, lit):
    """A bulb, centre of the glass at x, y."""
    rays = "".join(f'<path d="M{66 * sin(a):.0f} {-10 - 66 * cos(a):.0f}L{82 * sin(a):.0f} {-10 - 82 * cos(a):.0f}" class="line"/>' for a in (pi * q / 180 for q in (-100, -60, -20, 20, 60, 100))) if lit else ""
    return group(x, y, size, f'<path d="M-19 41C-19 24 -44 16 -44 -10A44 44 0 0 1 44 -10C44 16 19 24 19 41Z" class="{"amber" if lit else "paper"}"/><rect x="-21" y="41" width="42" height="26" rx="4" class="shade"/><path d="M-21 50H21M-21 59H21" class="line"/>' + rays)


def trace(x, y, steps, noise, height=46, long=440):
    """The line of a meter: `steps` are (from, to) along it, `noise` some other loads."""
    points, level = [(0, 0)], 0
    for at, up in sorted([(a, height) for a, _ in steps] + [(b, -height) for _, b in steps] + noise):
        points += [(at, level), (at, level + up)]
        level += up
    points.append((long, level))
    return f'<path d="M' + "L".join(f"{x + a} {y - b}" for a, b in points) + '" class="line"/>'


def crossed(x, y, size):
    return small_lamp(x, y, size, False) + f'<path d="M{x - 38 * size:.0f} {y - 52 * size:.0f}L{x + 38 * size:.0f} {y + 52 * size:.0f}" class="stop" stroke-width="{7 if size > .5 else 5}"/>'


def sheet():
    """How it works, in six steps."""
    uses = [(30, 85), (140, 170), (215, 290), (355, 400)]
    one = small_lamp(140, 200, 1.1, True) + says(["I'm on."], 372, 136, 36, "l", (226, 184)) + letters("19:04", 372, 296, 28, "middle")
    # two rooms: the main meter feels the lamp, the light sensor sees it, and the motion sensor behind the wall cannot know
    could = (
        '<path d="M352 196V96H70V288H352V276M352 96H530V288H352" class="line"/>' + small_lamp(209, 152, .56, True)
        + "".join(disc(x, y, what, "", "", 30) + letters(name, x, y + 53, 16, "middle") for x, y, what, name in ((134, 212, "meter", "main meter"), (284, 212, "sun", "light sensor"), (442, 170, "eye", "motion sensor")))
        + '<path d="M184 174L160 191M234 174L258 191" class="mint" stroke-width="5" stroke-dasharray="2 10"/><path d="M266 146H326" class="stop" stroke-width="5" stroke-dasharray="2 10"/>'
        + verdict(352, 146, False) + letters("Not the sensor in the next room", 80, 324, 24)
    )
    two = "".join(small_lamp(80 + a, 122, .3, True) + f'<path d="M{80 + a} 152V186" class="mint" stroke-width="5" stroke-dasharray="2 10"/>' for a, _ in uses) + trace(80, 270, uses, [(110, 12), (190, -9), (320, 14)]) + letters("The meter did: 4 times out of 4", 80, 324, 24)
    three = "".join(f'<circle cx="{80 + a}" cy="124" r="9" class="faint" stroke-width="4"/><path d="M{80 + a} 144V186" class="faint" stroke-width="4" stroke-dasharray="2 10"/>' for a, _ in uses) + trace(80, 262, [(170, 210)], [(60, 9), (120, -6), (330, 12)], 30) + letters("Same hour, other days: 0 out of 4", 80, 324, 24)
    steps = [(80 + a, 266 - 20 * i) for i, (a, _) in enumerate(uses)]
    stairs = "M80 286" + "".join(f"H{x}V{y}" for x, y in steps) + "H520"
    four = (
        "".join(crossed(x, 122, .36) + f'<path d="M{x} 156V186" class="stop" stroke-width="5" stroke-dasharray="2 10"/>' for x, _ in steps)
        + f'<path d="M80 216H520" class="stop" stroke-width="4" stroke-dasharray="2 11"/><path d="{stairs}" class="line"/><circle cx="{steps[-1][0]}" cy="206" r="9" class="red"/>'
        + letters("1000 to 1", 200, 205, 19, "middle") + letters("It breaks today: you know in 3 days", 80, 324, 24)
    )
    broke = small_lamp(118, 172, .86, False) + '<path d="M105 142l13 17-10 12 12 14" class="line" stroke-width="3"/>' + says(["I'm on."], 262, 88, 26, "l", (170, 142), room=(26, 20)) + group(486, 150, .54, meter(0, 0, -66, ""))
    broke += says(["Not since", "Tuesday, 19:04."], 304, 184, 20, "r", (430, 222), room=(22, 18), r=20, base=10)
    broke += letters("It tells you, and since when", 80, 324, 24)
    words = ("A device says something", "Who could notice?", "Did it notice?", "Or was it chance?", "When would you know?", "And then it breaks")
    return ("A lamp says it is on. The main meter could feel it and the light sensor of its room could see it; a motion sensor in the next room could not. The meter did notice it four times out of four; at the "
            "same hour of other days, never. So if it breaks, after four missed uses the odds are 1000 to 1, and you know it, and since when"), panels(list(zip((one, could, two, three, four, broke), words)))


# Line art in a box of 48, the same as in the page of the integration (frontend/says-who.js).
ICONS = {
    "light": "M17.500 32c0-6-6.500-8-6.500-16a13 13 0 0 1 26 0c0 8-6.500 10-6.500 16zM18 37.500h12M20.500 43h7",
    "cover": "M10.500 6.500h27a2 2 0 0 1 2 2v31a2 2 0 0 1-2 2h-27a2 2 0 0 1-2-2v-31a2 2 0 0 1 2-2zM8.500 13h31M8.500 19h31M8.500 25h31M24 25v16",
    "climate": "M10 11v27M17 11v27M24 11v27M31 11v27M38 11v27M6 17h36M6 32h36",
    "lock": "M15 22v-6a9 9 0 0 1 18 0v6M14 22h20a4 4 0 0 1 4 4v12a4 4 0 0 1-4 4H14a4 4 0 0 1-4-4V26a4 4 0 0 1 4-4zM24 30v4",
    "eye": "M4 24c6-9 13-13 20-13s14 4 20 13c-6 9-13 13-20 13S10 33 4 24zM18 24a6 6 0 1 0 12 0a6 6 0 1 0-12 0",
    "plug": "M17 5v10M31 5v10M11 15h26v8a13 13 0 0 1-26 0zM24 36v8",
    "meter": "M6 35a18 18 0 1 1 36 0zM24 34l8-13M13 30h.1M17 21h.1M35 30h.1",
    "air": "M19.500 28V10a4.500 4.500 0 0 1 9 0v18a9 9 0 1 1-9 0zM24 18v17",
    "fridge": "M15 4h18a3 3 0 0 1 3 3v34a3 3 0 0 1-3 3H15a3 3 0 0 1-3-3V7a3 3 0 0 1 3-3zM12 19h24M18 10v4M18 25v8",
    "door": "M13 5h22a2 2 0 0 1 2 2v36H11V7a2 2 0 0 1 2-2zM30 25h.1M5 43h38",
    "oven": "M11 6h26a3 3 0 0 1 3 3v30a3 3 0 0 1-3 3H11a3 3 0 0 1-3-3V9a3 3 0 0 1 3-3zM15 20h18v14H15zM15 13h.1M21 13h.1M33 13h-5",
    "volts": "M27 5L12 27h11l-3 16 16-23H25z",
    "page": "M8 8h32a2 2 0 0 1 2 2v28a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V10a2 2 0 0 1 2-2zM17 8v32M24 17h11M24 24h11M24 31h6",
    "wrench": "M41 14a11 11 0 0 1-15 12L13.500 39.500a3.500 3.500 0 0 1-5-5L22 21A11 11 0 0 1 34 7l-6 6.500 1.500 5 5 1.500z",
    "bolt": "M10 24a14 14 0 1 0 28 0a14 14 0 1 0-28 0M24 16v8l6 4M24 5V10M24 38v5M5 24h5M38 24h5",
    "sun": "M16 24a8 8 0 1 0 16 0a8 8 0 1 0-16 0M24 5v5M24 38v5M5 24h5M38 24h5M10.500 10.500l3.500 3.500M34 34l3.500 3.500M37.500 10.500L34 14M14 34l-3.500 3.500",
    "smoke": "M7 24a17 17 0 1 0 34 0a17 17 0 1 0-34 0M19 24a5 5 0 1 0 10 0a5 5 0 1 0-10 0M14 18a12 12 0 0 1 20 0M14 30a12 12 0 0 0 20 0",
}
MARKS = {"ok": "M-6 0l4 5 8-10", "warn": "M0-7V1M0 7h.1", "fault": "M-5-5l10 10m0-10l-10 10"}


def disc(x, y, what, name, state="", r=41):
    """A device: its icon in a circle, its name below and, if it is the one who is questioned, how it went."""
    shape = {"fault": "red", "warn": "amber", "nobody": "nobody"}.get(state, "paper")
    line = {"fault": "white", "warn": "warn"}.get(state, "line")
    out = f'<circle cx="{x}" cy="{y}" r="{r}" class="{shape}"/>'
    out += f'<g transform="translate({x - 24} {y - 24})"><path d="{ICONS[what]}" class="{line}" stroke-width="3.2"/></g>' if what else letters("?", x, y + 17, 34, "middle")
    if state in MARKS:
        out += f'<circle cx="{x + 31}" cy="{y + 29}" r="15" fill="#fff" stroke="#000" stroke-width="3"/><g transform="translate({x + 31} {y + 29})"><path d="{MARKS[state]}" class="warn" stroke-width="3.6"/></g>'
    return out + (letters(name, x, y + r + 27, 14, "middle") if name else "")


def talk(first, second, state):
    """A device says something, and its witness answers. In a box of 560 by 232."""
    (what, name, words), (other, its_name, answer) = first, second
    w = lambda lines: max(width(q, 22) for q in lines) + 48  # noqa: E731
    left, right = 118 + w([words]) / 2, 442 - w(answer) / 2
    high = 22 * (1 + 1.5 * (len(answer) - 1)) + 42
    reply = says(answer, right, round(150 - high / 2), 22, "r", (464, 154), 150, (24, 21), 1.5, 20, 10)
    if state == "nobody":
        reply = reply.replace('class="paper"', 'class="nobody"', 1)
    return disc(52, 52, what, name, state if state != "nobody" else "") + says([words], left, 18, 22, "l", (96, 56), 50, (24, 21), 1.5, 20, 10) + reply + disc(508, 150, other, its_name, "nobody" if state == "nobody" else "")


def cast():
    """Not only lights: eight devices, and who can tell."""
    talks = [
        (("cover", "Blind", "I'm closing."), ("meter", "Main meter", ["I felt its motor, 140 watts."]), "ok"),
        (("climate", "Heating", "I'm heating."), ("air", "Thermometer", ["The room got warmer."]), "ok"),
        (("fridge", "Freezer", "I'm on."), ("plug", "Its plug", ["It has not started", "for 13 hours."]), "fault"),
        (("eye", "Motion sensor", "I see nobody."), ("light", "Light", ["Somebody here", "switched me on."]), "fault"),
        (("plug", "Smart plug", "That was 100 watts."), ("meter", "Main meter", ["I felt 181."]), "warn"),
        (("oven", "Oven", "I'm on."), ("volts", "Voltmeter", ["And I fell by 12 volts."]), "warn"),
        (("lock", "Lock", "I'm open."), ("door", "Door", ["Then I opened."]), "ok"),
        (("smoke", "Smoke alarm", "I'm fine."), (None, "Nobody", ["Says who?"]), "nobody"),
    ]
    alt = " ".join(f"{a[1]}: {a[2]} {b[1]}: {' '.join(b[2])}" for a, b, _ in talks)
    return "Eight devices and who can tell. " + alt.replace("Nobody: Says who?", "Says who? Nobody can tell."), "".join(f'<g transform="translate({20 + 600 * (i % 2)} {14 + 250 * (i // 2)})">{talk(*q)}</g>' for i, q in enumerate(talks))


# Percent of the ten seconds: at 25 the witnesses speak, at 94 again from the start. Without motion there is only the end.
UNSEEN = """
.calm{animation:calm 10s infinite}.late{animation:late 10s infinite}
@keyframes calm{0%,22%{opacity:1}26%,94%{opacity:0}100%{opacity:1}}@keyframes late{0%,22%{opacity:0}26%,94%{opacity:1}100%{opacity:0}}
"""


def unseen():
    """The opening: everything looks normal, until somebody else speaks."""
    freezer = ("fridge", "Freezer", "I'm on."), ("plug", "Its plug", ["Not started", "for 13 hours."])
    eye = ("eye", "Motion sensor", "I see nobody."), ("light", "Light", ["Somebody here", "switched me on."])
    calm, late = letters("Everything looks normal.", 600, 150, 58, "middle"), letters("Says who?", 600, 150, 58, "middle")
    for i, (a, b) in enumerate((freezer, eye)):
        left = 118 + (width(a[2], 22) + 48) / 2
        quiet = disc(52, 52, a[0], a[1]) + says([a[2]], left, 18, 22, "l", (96, 56), 50, (24, 21), 1.5, 20, 10)
        place = lambda body: f'<g transform="translate({22 + 598 * i} 240)">{body}</g>'  # noqa: B023, E731
        calm, late = calm + place(quiet), late + place(talk(a, b, "fault"))
    return ("Everything looks normal. A freezer says: I'm on. A motion sensor says: I see nobody. Says who? The plug of the freezer: not started for 13 hours. The light of the room: somebody here switched me on.",
            part("calm", calm) + part("late", late))


def arrow(points):
    """From the first point to the last, with a tip that looks where it goes: always to the right."""
    x, y = points[-1]
    return f'<path d="M{"L".join(f"{a} {b}" for a, b in points)}" class="line"/><path d="M{x - 13} {y - 11}L{x} {y}L{x - 13} {y + 11}" class="line"/>'


def fits():
    """Where it lives: it reads the history, and answers in three places of Home Assistant."""
    middle = 196
    devices = "".join(disc(x, y, what, "") for x, y, what in ((62, 144, "light"), (166, 144, "climate"), (62, 248, "eye"), (166, 248, "plug")))
    x, w, top, low, deep = 392, 88, 108, 284, 24
    side = f"A{w} {deep} 0 0 "
    history = (
        f'<path d="M{x - w} {top}V{low}{side}0 {x + w} {low}V{top}" class="paper"/><ellipse cx="{x}" cy="{top}" rx="{w}" ry="{deep}" class="shade"/>'
        + "".join(f'<path d="M{x - w} {y}{side}0 {x + w} {y}" class="line"/>' for y in (top + 59, top + 118))
    )
    places = (("page", ["A page in", "the sidebar"], 66), ("wrench", ["The repairs"], middle), ("bolt", ["Sensors for", "automations"], 326))
    icon = field(64, 64, 14) + mark().replace('class="paper"', 'fill="#fff" stroke="#000"').replace('class="ink"', 'fill="#000"')  # the same in both themes
    out = "".join(disc(980, y, what, "") + "".join(letters(q, 1038, y + 8 + (i - (len(words) - 1) / 2) * 27, 20) for i, q in enumerate(words)) for what, words, y in places)
    name = lambda x, *words: "".join(letters(q, x, 348 + 27 * i, 20, "middle") for i, q in enumerate(words))  # noqa: E731
    body = (
        devices + name(114, "Your devices") + arrow([(224, middle), (288, middle)]) + history + name(x, "The history that", "Home Assistant keeps")
        + arrow([(496, middle), (642, middle)]) + letters("every night", 566, middle - 20, 18, "middle") + letters("read only", 566, middle + 34, 18, "middle")
        + group(752 - 32 * 2.75, middle - 32 * 2.75, 2.75, icon) + name(752, "Says Who", "in its own process")
        + arrow([(856, middle), (890, middle), (890, 66), (924, 66)]) + arrow([(856, middle), (924, middle)]) + arrow([(890, middle), (890, 326), (924, 326)]) + out
    )
    return "Your devices are in the history that Home Assistant keeps. Every night Says Who reads it, in its own process, and answers in three places: a page in the sidebar, the repairs, and sensors for your automations", body


def social():
    """The preview for links, 1280 by 640. It is turned into social.png with a browser."""
    return (
        letters("Every device", 76, 190, 92) + letters("needs", 76, 318, 92) + letters("a witness.", 76, 446, 92)
        + letters("Says Who, for Home Assistant", 78, 560, 30)
        + pendant(1130, 196, False, 640) + says(["I'm on."], 1130, 292, 32, "t", (1130, 244))
        + meter(800, 330, -66, letters("0 W", 800, 520, 27, "middle"))
        + says(["I saw", "nothing."], 1050, 428, 30, "l", (906, 494))
    )


def field(w, h, corner):
    return f'<rect width="{w}" height="{h}" rx="{corner}" fill="{FIELD}"/>'


def mark():
    """The icon, 64 by 64: somebody who saw, and says so."""
    return balloon(9, 11, 46, 34, "b", 27, (17, 56), 11, 5) + eye(32, 28, 16)


def signature(w, h, site=False):
    """In the corner, as in every comic. With the site below it on the pictures that travel alone, away from this page."""
    name = letters("minimalistikz", w - 34, h - (46 if site else 24), 19, "end")
    return f'<g opacity=".75">{name}{letters("www.zornetta.com", w - 34, h - 24, 15, "end") if site else ""}</g>'


def save(name, w, h, title, style, body):
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img"><title>{title}</title>{f"<style>{style}</style>" if style else ""}'
        f'<g stroke-width="{LINE}" stroke-linecap="round" stroke-linejoin="round">{body}</g></svg>\n'
    )
    Path(__file__).with_name(name).write_bytes(svg.encode())


title, body = hero()
save("hero.svg", 1200, 600, title, ".before{opacity:0}" + STYLE.format(**POSTER, motion=STORY), field(1200, 600, 28) + body + signature(1200, 600, site=True))
title, body = unseen()
save("unseen.svg", 1200, 600, title, ".calm{opacity:0}" + STYLE.format(**POSTER, motion=UNSEEN), field(1200, 600, 28) + body + signature(1200, 600, site=True))
title, body = sheet()
for theme, colours in THEMES.items():
    save(f"how-{theme}.svg", 1200, 1112, title, STYLE.format(**colours, motion=""), body + signature(1200, 1112))
title, body = cast()
for theme, colours in THEMES.items():
    save(f"who-{theme}.svg", 1200, 1044, title, STYLE.format(**colours, motion=""), body + signature(1200, 1044))
title, body = fits()
for theme, colours in THEMES.items():
    save(f"fits-{theme}.svg", 1200, 424, title, STYLE.format(**colours, motion=""), body + signature(1200, 424))
save("icon.svg", 64, 64, "Says Who", STYLE.format(**POSTER, motion=""), field(64, 64, 14) + mark())
save("social.svg", 1280, 640, "Every device needs a witness", STYLE.format(**POSTER, motion=""), field(1280, 640, 0) + social() + signature(1280, 640, site=True))

# The buttons of the README: the main one has the colour of the project, the others follow the theme of the page.
for name, label in (("install", "Install it"), ("break", "Break a bulb"), ("home", "See a whole home")):
    wide = round(width(label, 15.5) + 52)
    for theme in ("",) if name == "install" else ("-light", "-dark"):
        ink = THEMES[theme[1:]]["ink"] if theme else "#000"
        shape = f'<rect x="1.5" y="1.5" width="{wide - 3}" height="49" rx="24.5" fill="{"none" if theme else FIELD}" stroke="{ink if theme else FIELD}" stroke-width="3"/>'
        save(f"button-{name}{theme}.svg", wide, 52, label, "", shape + letters(label, wide / 2, 33, 15.5, "middle", ink))
