"""What Says Who learns every night, and keeps for longer than Home Assistant does.

If nobody told it otherwise, the recorder forgets after ten days. A blind that moves twice a day needs more than that to show that it has a witness, and the lamp of the guest room much more. So every
night the evidence that is about to be forgotten is put aside: for each pair, when the device did something and what the witness measured then. Thirty days, and few events for each pair.
"""
import numpy as np

from .house import DAY

FORMAT = 1
KEEP = 30 * DAY
MOST = 150  # events for each pair: who does more than that in ten days does not need the older ones
EDGE = 2.5 * DAY  # what is so close to the beginning of the history may not be there tomorrow
FIRM = 5 * DAY  # who has been a witness for so long, night after night, does not have to prove it again
MISSING = {"s": 1.0, "b": np.nan, "home": 0.0}


def key(members, value, witness, how):
    return "|".join([*members, str(value), witness, how])


class Memory:
    def __init__(self, kept=None):
        kept = kept if kept and kept.get("format") == FORMAT else {}
        self.meter, self.way, self.eyes = kept.get("meter"), kept.get("way") or {}, kept.get("eyes") or {}
        self.pairs = {key(p["of"], p["value"], p["by"], p["how"]): p for p in kept.get("pairs") or ()}
        self.entities = {e for p in self.pairs.values() for e in p["of"]}

    def of(self, f, witness, how, times):
        """The events of a pair that are older than those in the history (`times`): when, what the witness answered, the way (on or off), the brightness, and whether others were surely at home. Then how
        surely one is the witness of the other (`p`, 1 if it is not settled yet) and, if it broke, until when it worked."""
        p = self.pairs.get(key(f["members"], f["value"], witness, how)) or {"t": [], "r": []}
        t = np.asarray(p["t"], float)
        old = t < (times.min() if len(times) else np.inf) - 1
        events = {k: np.array([MISSING.get(k) if v is None else v for v in p.get(k) or [None] * len(t)], float)[old] for k in ("t", "r", "s", "b", "home")}
        return dict(events, p=p["p"] if p.get("firm") else 1.0, until=p.get("until") or -np.inf)

    def seen(self, eye, times):
        """When a motion sensor noticed somebody: the times in the history and, for each day before it, as many as there were on that day."""
        days = [DAY * (d + (np.arange(n) + 0.5) / n) for d, n in self.eyes.get(eye, ()) if (d + 1) * DAY < times[0]]
        return np.concatenate([*days, times])


def learned(h, x):
    """What to keep for tomorrow: the evidence that the history is about to lose, and what was already kept and is not too old."""
    first, limit = h.end - KEEP, h.start + EDGE
    pairs = {k: p for k, p in x.known.pairs.items() if all(e in h.entities or e in h.registry for e in (*p["of"], p["by"]))}
    eyes = {e: v for e, v in x.known.eyes.items() if e in h.entities or e in h.registry}
    for q in x.tried:
        f, people = q["fact"], q["how"] == "people"
        k = key(f["members"], f["value"], q["witness"], q["how"])
        old = pairs.pop(k, {})
        i = np.flatnonzero(q["times"] < limit)[-MOST:] if q["keep"] else ()
        if len(i):
            answers = q["hits"] if people else q["answers"] / q["value"] if q["how"] == "mirror" else q["answers"]
            pairs[k] = dict(of=f["members"], value=str(f["value"]), by=q["witness"], how=q["how"], t=np.round(q["times"][i]).astype(int), r=answers[i].astype(int) if people else np.round(answers[i], 3 if q["how"] == "mirror" else 1))
            if q["valid"]:
                since = old.get("since") or h.end
                pairs[k].update(p=float(q["p"]), since=round(since), firm=bool(h.end - since > FIRM), until=q["until"])
            for name, v in (("s", q["sign"]), ("b", q["glow"]), ("home", q["home"])):
                if v is not None and np.isfinite(v[i].astype(float)).any():
                    pairs[k][name] = [int(z) if np.isfinite(z) else None for z in v[i].astype(float)]
        if people and q["keep"]:
            d, n = np.unique(q["seen"][q["seen"] < limit] // DAY, return_counts=True)
            eyes[q["witness"]] = np.c_[d, n].astype(int)
    out = []
    for p in pairs.values():
        ok = np.asarray(p["t"]) >= first
        if ok.any():
            out.append({k: [v for v, good in zip(v, ok) if good] if k in ("t", "r", "s", "b", "home") else v for k, v in p.items()})
    return dict(format=FORMAT, meter=x.meter or x.known.meter, way={**x.known.way, **x.way}, eyes={e: [q for q in np.asarray(v).tolist() if q[0] * DAY >= first] for e, v in eyes.items()}, pairs=out)
