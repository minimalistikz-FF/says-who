"""Turns a diagnosis into sentences and into the data of the page. The sentences are in words.json, the numbers come from here."""
import json
import re
from pathlib import Path

from . import __version__
from .diagnose import plain
from .house import local, set_zone


ONE = re.compile(r"(?<![\d.,])1 (day|time|use|step|fault|minute|call|run|device|thing)s\b")  # "1 days" is not English
LASTING = {"seen", "sees", "feels", "opens"}  # these would notice, sooner or later, that a device stopped
UNIT = re.compile(r"(?<=\d) (?=(?:k?W|kWh|V|A|Ω|lx|lux|°C|°F|%|L|m³)\b|Ω|°|%)")  # a number and its unit stay on the same line


class Speaker:
    """Knows how to say numbers, times and names."""

    def __init__(self, zone=None):
        if zone:
            set_zone(zone)
        self.w = json.loads(Path(__file__).with_name("words.json").read_text(encoding="utf-8"))

    def number(self, x, digits=None):
        if isinstance(x, str) or x is None:
            return x or ""
        x = float(x)
        if digits is None:
            digits = 0 if abs(x) >= 20 or abs(x - round(x)) < 0.05 else 1 if abs(x) >= 1 else 2
            s = ("%.*f" % (digits, x)).rstrip("0").rstrip(".") if digits else "%.0f" % x
        else:
            s = "%.*f" % (digits, x)
        return "0" if float(s) == 0 else s

    def span(self, days):
        s = self.w["span"]
        if days is None or days > 365 * 3:
            return s["never"]
        if days < 1:
            return s["hours"].format(n=max(2, round(days * 24)))
        for name, unit, until in (("days", 1, 21), ("weeks", 7, 70), ("months", 30.4, 1e9)):
            if days < until:
                return s["day"] if name == "days" and round(days) == 1 else s[name].format(n=round(days / unit))

    def date(self, t):
        d = local(t)
        return self.w["date"].format(day=d.day, month=self.w["months"][d.month - 1], time="%02d:%02d" % (d.hour, d.minute))

    def clock(self, h):
        return "%d:%02d" % (int(h) % 24, int(h % 1 * 60))

    def finding(self, r):
        """What is wrong, how we know, and what to do."""
        v, table = r["values"], self.w["finding"]
        kind = r["kind"]
        if r["code"] == "broken_link" and not kind:
            what = r["about"][0].split(".")[0]
            kind = "motor" if what == "cover" else "calls" if what == "climate" else "dark" if v["lux"] else "power" if what in ("light", "switch", "fan") else None
        key = "%s.%s" % (r["code"], kind) if "%s.%s" % (r["code"], kind) in table else r["code"]
        t = table[key]
        say = {k: self.number(x) for k, x in v.items() if isinstance(x, (int, float, str)) and not isinstance(x, bool)}
        say.update(name=(r["names"] or [""])[0], by=(r["by_names"] or [self.w["nobody_name"]])[0], all=", ".join(r["names"][:6]), unit=v.get("unit") or "", area=r["area"] or "", real=v.get("real") or "")
        for k in ("days", "when", "last", "hours", "usual"):
            if isinstance(v.get(k), (int, float)):
                say[k] = self.date(v[k]) if k in ("when", "last") else self.span(v[k] / (1 if k == "days" else 24))
        if "ratio" in v:
            say["real"] = self.number(100 * v["ratio"], 0)
        if "first" in v:
            say["says_one"], say["one"], say["two"] = "open" if v["first"] else "closed", short(v["one"], say["name"]), short(v["two"], say["name"])
        if r["code"] == "alarm":
            say["which"] = short(v["which"], say["name"])
        if r["code"] == "neighbours":
            say["unit"] = v.get("unit") or "°C"
        for k in ("ohm", "limit"):
            if k in v and r["code"] == "line":
                say[k] = self.number(v[k], 2)
        out = {k: t[k].format(**say) for k in ("title", "text", "do")}
        for h in (v.get("hours") or []) if r["code"] == "faults" else ():
            out["text"] += table["faults.hours"].format(fault=h["fault"], since=self.clock(h["since"]), until=self.clock(h["until"]))
        return {k: UNIT.sub("\u00a0", ONE.sub(r"1 \1", q[:1].upper() + q[1:]).replace(" every a day", " every day")) for k, q in out.items()}

    def several(self, names):
        """At most three names."""
        return ", ".join(names[:3]) + ("…" if len(names) > 3 else "")

    def witness(self, q):
        """What a witness says about a device."""
        t, role = self.w["witness"], q["role"]
        if q["broken"]:
            return t["broken.it" if role in ("sees", "feels") else "broken"].format(when=self.date(q["when"]))
        if role == "shared":
            return t[role].format(value=self.number(abs(q["value"])), unit="lx" if q["light"] else "W", others=self.several(q["others"]))
        if role == "seen":
            role = "seen.mirror" if q["how"] == "mirror" else "seen.open" if q["light"] and q["what"] == "open" else "seen.light" if q["light"] else "seen.power"
        if role == "sees":
            role = "sees.door" if q["door"] else "sees.person" if q["person"] else role
        return t[role].format(hit=self.number(100 * q["hit"], 0), chance=self.number(100 * q["chance"], 0), value=self.number(abs(q["value"])), n=q["n"])


def thin(chart, most=160):
    """Few enough points for a small chart, with few digits."""
    if not chart:
        return None
    c = plain(chart)
    for k, v in c.items():
        if isinstance(v, list) and len(v) > most and k in ("then", "usually", "v"):
            v = sorted(q for q in v if q is not None)
            v = [v[int(i * (len(v) - 1) / (most - 1))] for i in range(most)]
        c[k] = [round(q, 2) if isinstance(q, float) and k != "t" else q for q in v] if isinstance(v, list) else v
    if c["type"] == "hits" and len(c["t"]) > most:
        c["t"], c["h"] = c["t"][-most:], c["h"][-most:]
    return c


def drawing(r):
    """The chart of a finding. The two middle values that it marks are those of its sentence, so that they never disagree."""
    c, v = r["chart"], r["values"]
    return thin(dict(c, middle=[v["then"], v["usually"]]) if c and c["type"] == "before" else c)


def short(name, area):
    """The name of a device without that of its room, which stands beside it."""
    if area and name.lower().startswith(area.lower() + " ") and len(name) > len(area) + 2:
        name = name[len(area) + 1:]
        return name[:1].upper() + name[1:]
    return name


def issues(d, ignored=()):
    """What is wrong, device by device. Who ignores one thing about a device still hears about the others."""
    out = []
    for hidden in (False, True):
        for q in d["issues"]:
            parts = [r for r in (d["findings"][i] for i in q["findings"]) if (r["key"] in ignored) == hidden]
            if parts:
                out.append(dict(state=parts[0]["state"], device=q["device"], findings=parts, ignored=hidden))
    return out


def page(d, ignored=()):
    """Everything the page shows, already in words. `ignored`: the keys of the findings that somebody does not want to hear about."""
    s = Speaker(d.get("zone"))
    w, ui, ids, found = s.w, s.w["ui"], {k: i for i, k in enumerate(d["devices"])}, d["findings"]
    listed, state = [], {}
    for q in issues(d, ignored):
        told = [dict(s.finding(r), state=r["state"], code=r["code"], chart=drawing(r)) for r in q["findings"]]
        listed.append(dict(told[0], more=told[1:], keys=[r["key"] for r in q["findings"]], device=ids.get(q["device"]), area=q["findings"][0]["area"], ignored=q["ignored"]))
        if not q["ignored"]:
            state.setdefault(q["device"], (q["state"], len(listed) - 1))
    devices = []
    for k, v in d["devices"].items():
        seen, per, now = [], {}, state.get(k, (v["proof"], None))
        for q in v["witnesses"]:
            per.setdefault((q["name"], q["role"]), q)  # one sentence for each witness
        for q in list(per.values())[:8]:
            own = q["id"] == k
            seen.append(dict(name=w["itself"].get(q["role"], q["name"]) if own else q["name"], id=None if own else ids.get(q["id"]), broken=q["broken"], shared=q["role"] == "shared", say=s.witness(q)))
        why = v["proof"]
        if why == "soon":
            why = "soon" if v["wait"] else "shared" if v["shared"] else "weak"
        elif why == "unseen" and v["kind"] in ("eye", "air", "lux"):  # they can only be confirmed by what is in their room
            why = "nowhere" if not v["area"] else "quiet" if v["days"] is not None else "room"
        nobody = w["nobody"].get(why, w["nobody"]["unseen"]).format(wait=s.span(v["wait"]) if v["wait"] else "", area=v["area"] or "")
        known = now[0] in ("fault", "warning") and v["dead"]
        devices.append(dict(id=v["id"], name=v["name"], short=short(v["name"], v["area"]), area=v["area"], kind=v["kind"], state=now[0], issue=now[1], days=v["days"], witnesses=seen, nobody=None if v["proof"] == "seen" or any(q["broken"] and not q["shared"] for q in seen) else nobody, life=v["life"],
                            by=list(dict.fromkeys(q["name"] for q in seen if not q["broken"] and not q["shared"])),
                            when=None if known or v["proof"] in ("absent", "idle", "soon") or now[0] == "fault" else ui["if"][v["then"] if v["days"] is not None else "seldom" if any(q["role"] in LASTING and not q["broken"] for q in v["witnesses"]) else "never"].format(span=s.span(v["days"]))))
    fine = {}
    for r in found:
        if r["state"] == "ok" and r["code"] in w["fine"]:
            fine[r["code"]] = fine.get(r["code"], 0) + 1
    advice = []
    for q in d["advice"][:6]:
        today, then = soonest(q["today"]), soonest(q["then"])
        advice.append(dict(title=w["advice"][q["what"]].format(area=q["area"] or ""), text=w["advice"][("many" if q["n"] > 1 else "text") + ("" if today else ".never")].format(names=", ".join(q["devices"][:4]) + ("…" if q["n"] > 4 else ""), today=s.span(today), then=s.span(then))))
    say = dict(known=d["known"], seen=d["seen"], days=s.number(d["days"], 0), entities=group(d["entities"]), states=group(d["states"]))
    broken, odd = (sum(q["state"] == k and not q["ignored"] for q in listed) for k in ("fault", "warning"))
    put = any(q["ignored"] and q["state"] == "fault" for q in listed)
    ui["title"] = ui["head"][("fault" if broken == 1 else "faults") if broken else "else" if put else "warnings" if odd else "none"].format(n=broken)
    ui["lead"] = ui["sub"][("one" if odd == 1 else "more" if odd else "rest") if broken else "only" if odd == 1 else "some" if odd else "none"].format(n=odd, **say)
    for k in ("foot", "share_text"):
        ui[k] = ui[k].format(**say)
    here = local(d["end"])
    return plain(dict(ui=ui, version=__version__, issues=listed, devices=devices, notes=[s.finding(r) for r in found if r["state"] == "note"], advice=advice, count={k: sum(v["state"] == k for v in devices) for k in ui["state"]},
                      fine=["%s%s (%d)" % (w["fine"][k][:1].upper(), w["fine"][k][1:], n) for k, n in fine.items()], known=d["known"], seen=d["seen"], months=w["months"], life=dict(d["life"], pulse=d["life"]["pulse"] and dict(d["life"]["pulse"], device=ids.get(d["life"]["pulse"]["device"])), links=[[ids[a], ids[b], *q] for a, b, *q in d["life"]["links"]]), made=d["end"],
                      shift=(here if d.get("zone") else here.astimezone()).utcoffset().total_seconds()))


def soonest(days):
    """The shortest of some spans. More than three years is never."""
    return min((q for q in days if q is not None and q <= 365 * 3), default=None)


def group(n):
    return "{:,}".format(int(n))


def summary(d):
    """The diagnosis in a few lines, for the terminal."""
    p, mark = page(d), {"fault": "x", "warning": "!"}
    ui = p["ui"]
    lines = [ui["title"] + ". " + ui["lead"], ""]
    for r in p["issues"]:
        lines += ["%s %s" % (mark[r["state"]], r["title"]), "    " + r["text"], "    " + ui["do"] + ": " + r["do"]]
        lines += ["    %s: %s. %s" % (ui["also"], q["title"], q["text"]) for q in r["more"]]
    lines += ["- %s. %s" % (r["title"], r["text"]) for r in p["notes"]]
    if p["fine"]:
        lines += ["", ui["checked"] + ": " + ", ".join(p["fine"]) + "."]
    if p["advice"]:
        lines += ["", ui["advice"] + ":"] + ["  + %s. %s" % (q["title"], q["text"]) for q in p["advice"][:3]]
    return "\n".join(lines + ["", ui["foot"]])
