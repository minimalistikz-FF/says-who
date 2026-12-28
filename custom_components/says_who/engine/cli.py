"""The command line, and the way Home Assistant runs the engine: in a process of its own, with the lowest priority, that reads and never writes."""
import argparse
import json
import os
import sys
import time

for v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(v, "1")  # one processor is enough: the others are for the home


def answer():
    """For the integration: the question arrives as JSON (database, registries, days, time zone, the diagnosis of yesterday), the new diagnosis goes back as JSON."""
    question = json.load(sys.stdin)
    if hasattr(os, "nice"):
        os.nice(15)
    from sqlalchemy import create_engine, inspect, text

    from . import house
    from .diagnose import diagnose
    house.set_zone(question["zone"])
    url = question["database"]
    if url.startswith("sqlite:///"):
        import sqlite3
        path = url[len("sqlite:///"):].split("?")[0]
        db = sqlite3.connect("file:%s?mode=ro" % path.replace("?", "%3f").replace("#", "%23"), uri=True, timeout=60)
        run, columns = db.execute, [c[1] for c in db.execute("pragma table_info(states)")]
    else:
        engine = create_engine(url, connect_args={"charset": "utf8mb4"} if url.startswith(("mysql", "mariadb")) else {})
        db, columns = engine.connect(), [c["name"] for c in inspect(engine).get_columns("states")]

        def run(query, values):
            return db.execute(text(query), values)
    home = house.House.ask(run, question["home"], question["days"], "last_reported_ts" in columns)
    db.close()
    json.dump(dict(diagnose(home, before=question.get("before")), zone=question["zone"]), sys.stdout)


def main(demo=None):
    if sys.argv[1:] == ["--answer"]:
        return answer()
    p = argparse.ArgumentParser(prog="says_who", description="Every device needs a witness. Finds who can tell that each device of your home really works, in what Home Assistant already recorded.")
    p.add_argument("home", nargs="?", help="the configuration folder of Home Assistant, or a file written by export.py")
    p.add_argument("--days", type=int, default=30, help="how much history to read (30)")
    p.add_argument("--out", default="says-who.html", help="where to write the page (says-who.html)")
    p.add_argument("--json", help="also write everything it found, as JSON")
    if demo:
        p.add_argument("--demo", nargs="?", const=0, type=int, metavar="NUMBER", help="an invented home instead of yours; each number is another home")
    a = p.parse_args()
    from . import report, words
    from .diagnose import diagnose
    from .house import House
    begin = time.time()
    if demo and a.demo is not None:
        home = demo(a.demo)
    elif not a.home:
        p.error("which home? Give the configuration folder of Home Assistant" + (", or --demo" if demo else ""))
    elif os.path.isdir(a.home):
        from .export import open_database, registries
        run = open_database(a.home).execute
        home = House.ask(run, registries(a.home), a.days, any(c[1] == "last_reported_ts" for c in run("pragma table_info(states)")))
    else:
        home = House.read(a.home)
    d = dict(diagnose(home), zone=home.zone)
    d.pop("memory")  # it is for who asks again tomorrow
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(report.html(d))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(words.summary(d))
    print("\nDone in %.0f s. The page is in %s" % (time.time() - begin, os.path.abspath(a.out)))
