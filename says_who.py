"""Says Who from the command line. It only reads, and it needs Python 3.9 with numpy:

    python says_who.py --demo          an invented home
    python says_who.py /config         yours: the configuration folder of Home Assistant, or a file written by export.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "custom_components/says_who"), str(HERE / "test")]

from engine.cli import main  # noqa: E402


def demo(number):
    from fake_house import demo_house
    return demo_house(number)


if __name__ == "__main__":
    main(demo)
