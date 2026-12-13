"""Command line: clipbot radar | clips | registro."""
from __future__ import annotations

import argparse
import sys
import time
from datetime import datetime

from . import radar
from .config import load_config
from .store import Store


def _cmd_radar(args) -> int:
    config = load_config(args.config)
    store = Store(args.db)
    while True:
        alerted = radar.run_once(config, store, save_html_dir=args.guardar_html)
        print(f"[{datetime.now():%H:%M}] {len(alerted)} campañas nuevas")
        if args.una_vez:
            return 0
        time.sleep(config.interval_minutes * 60)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="clipbot", description="Radar de campañas de clipping, clips y registro.")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("radar", help="vigila las webs de campañas y avisa de las nuevas")
    r.add_argument("--config", default="config.yaml", help="archivo de configuración (por defecto config.yaml)")
    r.add_argument("--db", default="clipbot.db", help="base de datos (por defecto clipbot.db)")
    r.add_argument("--una-vez", action="store_true", help="una sola pasada y termina")
    r.add_argument("--guardar-html", metavar="CARPETA", help="guarda cada página leída, para revisar")
    r.set_defaults(func=_cmd_radar)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
