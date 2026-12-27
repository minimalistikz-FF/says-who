"""Turns a diagnosis into sentences and into the data of the page. The sentences are in words.json, the numbers come from here."""
import json
import re
from pathlib import Path

from .diagnose import plain
from .house import local, set_zone


ONE = re.compile(r"(?<![\d.,])1 (day|time|use|step|fault|minute|call|run)s\b")  # "1 days" is not English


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
        """Title, evidence and advice of a finding."""
        v, table = r["values"], self.w["finding"]
        key = "%s.%s" % (r["code"], r["kind"]) if "%s.%s" % (r["code"], r["kind"]) in table else r["code"]
        if r["code"] == "broken_link" and not r["kind"] and v["how"] == "people":
            key = "broken_link.eye"
        t = table[key]
        say = {k: self.number(x) for k, x in v.items() if isinstance(x, (int, float, str)) and not isinstance(x, bool)}
        say.update(name=(r["names"] or [""])[0], by=(r["by_names"] or [self.w["nobody_name"]])[0], all=", ".join(r["names"][:6]), unit=v.get("unit") or "", area=r["area"] or "", real=v.get("real") or "")
        for k in ("days", "when", "hours", "usual"):
            if isinstance(v.get(k), (int, float)) and r["code"] != "voltage":
                say[k] = self.date(v[k]) if k == "when" else self.span(v[k] / (1 if k == "days" else 24))
        if "ratio" in v:
            say["real"] = self.w["in_watts"].format(n=self.number(100 * v["ratio"], 0))
        for k in ("ohm", "limit"):
            if k in v and r["code"] == "line":
                say[k] = self.number(v[k], 2)
        out = {k: t[k].format(**say) for k in ("title", "text", "do")}
        for h in (v.get("hours") or []) if r["code"] == "faults" else ():
            out["text"] += table["faults.hours"].format(fault=h["fault"], since=self.clock(h["since"]), until=self.clock(h["until"]))
        return {k: ONE.sub(r"1 \1", q[:1].upper() + q[1:]) for k, q in out.items()}

    def several(self, names):
        """At most three names."""
        return ", ".join(names[:3]) + ("…" if len(names) > 3 else "")

    def witness(self, q):
        """What a witness says about a device."""
        t, role = self.w["witness"], q["role"]
        if q["broken"]:
            return t["broken"].format(when=self.date(q["when"]))
        if role == "shared":
            return t[role].format(value=self.number(abs(q["value"])), unit="lx" if q["light"] else "W", others=self.several(q["others"]))
        if role == "seen":
            role = "seen.mirror" if q["how"] == "mirror" else "seen.light" if q["light"] else "seen.power"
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


def page(d, made=None):
    """Everything the page shows, already in words."""
    s = Speaker(d.get("zone"))
    w, ids = s.w, {k: i for i, k in enumerate(d["devices"])}
    entity = {e: i for k, i in ids.items() for e in d["devices"][k]["entities"]}
    found = [dict(state=r["state"], code=r["code"], area=r["area"], about=sorted({entity[e] for e in r["about"] if e in entity}), by=sorted({entity[e] for e in r["by"] if e in entity}), chart=drawing(r), **s.finding(r))
             for r in d["findings"] if r["state"] in ("fault", "warning", "note")]
    place = {i: n for n, i in enumerate(i for i, r in enumerate(d["findings"]) if r["state"] in ("fault", "warning", "note"))}
    devices = []
    for v in d["devices"].values():
        seen, per = [], {}
        for q in v["witnesses"]:
            per.setdefault((q["name"], q["role"]), q)  # one sentence for each witness
        for q in list(per.values())[:6]:
            seen.append(dict(name=q["name"], id=ids.get(q["id"]), days=q["days"], broken=q["broken"], shared=q["role"] == "shared", say=s.witness(q)))
        dead = next((found[place[i]] for i in v["findings"] if i in place and v["dead"]), None)
        nobody = dead["text"] if dead else w["nobody"].get("quiet" if v["state"] == "unseen" and v["days"] is not None else v["state"], w["nobody"]["unseen"]).format(wait=s.span(v["wait"]) if v["wait"] else "")
        devices.append(dict(name=v["name"], area=v["area"], kind=v["kind"], state=v["state"], days=v["days"], dead=v["dead"], know=w["ui"]["now"] if v["dead"] else w["ui"]["yet"] if v["state"] == "soon" and v["wait"] else s.span(v["days"]), says=w["says"][v["kind"]], witnesses=seen,
                            nobody=None if seen else nobody, findings=[place[i] for i in v["findings"] if i in place]))
    fine = {}
    for r in d["findings"]:
        if r["state"] == "ok" and r["code"] in w["fine"]:
            fine[r["code"]] = fine.get(r["code"], 0) + 1
    advice = [dict(title=w["advice"][q["what"]].format(area=q["area"] or ""), text=w["advice"]["text"].format(names=", ".join(q["devices"][:4]) + ("…" if q["n"] > 4 else ""), today=s.span(soonest(q["today"])), then=s.span(soonest(q["then"]))),
                   devices=[[ids[i], t] for i, t in zip(q["ids"], q["then"])]) for q in d["advice"][:6]]
    count = {k: sum(v["state"] == k for v in d["devices"].values()) for k in w["ui"]["state"]}
    ui = dict(w["ui"])
    unseen = d["known"] - d["seen"]
    say = dict(known=d["known"], seen=d["seen"], unseen=unseen, days=s.number(d["days"], 0), entities=d["entities"], states=group(d["states"]), tried=group(d["tried"]), links=d["links"])
    for k in ("title_a", "title_b", "lead", "lead_all", "foot"):
        ui[k] = ui[k].format(**say)
    ui["lead"] = ui["lead"] if unseen else ui["lead_all"]
    ui["made"] = ui["made"].format(date=s.date(made or d["end"]))
    return plain(dict(ui=ui, findings=found, devices=devices, advice=advice, count=count, fine=["%s (%d)" % (w["fine"][k], n) for k, n in fine.items()],
                      known=d["known"], seen=d["seen"], months=w["months"], shift=local(d["end"]).astimezone().utcoffset().total_seconds() if not d.get("zone") else local(d["end"]).utcoffset().total_seconds()))


def soonest(days):
    return min((q for q in days if q is not None), default=None)


def group(n):
    return "{:,}".format(int(n))


def summary(d):
    """The diagnosis in a few lines, for the terminal."""
    p, mark = page(d), {"fault": "x", "warning": "!", "note": "-"}
    lines = [p["ui"]["title_a"] + " " + p["ui"]["title_b"], p["ui"]["lead"], ""]
    for r in p["findings"]:
        lines += ["%s %s" % (mark[r["state"]], r["title"]), "    " + r["text"], "    → " + r["do"]]
    if p["fine"]:
        lines += ["", p["ui"]["fine"] + " " + ", ".join(p["fine"]) + "."]
    if p["advice"]:
        lines += ["", p["ui"]["advice"] + ":"] + ["  + %s. %s" % (q["title"], q["text"]) for q in p["advice"][:3]]
    return "\n".join(lines + ["", p["ui"]["foot"]])
