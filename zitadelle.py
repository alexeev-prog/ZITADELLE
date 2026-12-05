"""ZITADELLE — терминальная RPG о проклятой крепости.

Запуск: python zitadelle.py
"""

from __future__ import annotations

import argparse
import sys


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="zitadelle",
        description="ZITADELLE — curses-RPG о проклятой крепости.",
    )
    parser.add_argument(
        "--no-anim",
        action="store_true",
        help="отключить анимации (быстрый режим)",
    )
    parser.add_argument(
        "--no-music",
        action="store_true",
        help="не включать фоновую 8-битную музыку",
    )
    parser.add_argument(
        "--version",
        action="version",
        version="ZITADELLE 2.2.0",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        from gamecore.ui.curses_ui import run
    except ImportError as error:
        print(f"Не удалось загрузить интерфейс: {error}", file=sys.stderr)
        return 1
    run(
        animations=False if args.no_anim else None,
        music=False if args.no_music else None,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
