"""The report: one HTML file with everything inside, that opens without a network."""
import base64
import json
from pathlib import Path

from .words import page

FOLDER = Path(__file__).resolve().parents[1] / "frontend"


def html(diagnosis):
    data = json.dumps(page(diagnosis), ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")  # nothing in a name can close the script
    parts = dict(script=(FOLDER / "says-who.js").read_text(encoding="utf-8"), data=data, letters=base64.b64encode((FOLDER / "letters.woff").read_bytes()).decode())
    head, *rest = (FOLDER / "page.html").read_text(encoding="utf-8").split("{{")
    return head + "".join(parts[name] + text for name, text in (q.split("}}", 1) for q in rest))
