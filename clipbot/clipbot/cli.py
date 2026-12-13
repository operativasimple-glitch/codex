"""Command line: clipbot radar | clips | registro."""
from __future__ import annotations

import argparse
import sys
import time
from datetime import datetime

from pathlib import Path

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


def _cmd_clips(args) -> int:
    from .clips import pipeline
    from .clips.download import download, is_url

    out = Path(args.salida)
    if is_url(args.fuente):
        print("Descargando el vídeo…")
        src = download(args.fuente, out)
    else:
        src = Path(args.fuente)
        if not src.exists():
            print(f"No encuentro el archivo {src}")
            return 1
    print("Transcribiendo (la primera vez descarga el modelo)…")
    paths = pipeline.make_clips(
        src,
        out,
        lambda p: pipeline.transcribe(p, model=args.modelo, language=args.idioma),
        n=args.n,
        min_len=args.min,
        max_len=args.max,
    )
    if not paths:
        print(f"No he encontrado momentos con voz de al menos {args.min:g} s.")
        return 0
    print(f"Listo: {len(paths)} clips en {out} (los textos están en {out / 'clips.txt'})")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="clipbot", description="Radar de campañas de clipping, clips y registro.")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("radar", help="vigila las webs de campañas y avisa de las nuevas")
    r.add_argument("--config", default="config.yaml", help="archivo de configuración (por defecto config.yaml)")
    r.add_argument("--db", default="clipbot.db", help="base de datos (por defecto clipbot.db)")
    r.add_argument("--una-vez", action="store_true", help="una sola pasada y termina")
    r.add_argument("--guardar-html", metavar="CARPETA", help="guarda cada página leída, para revisar")
    r.set_defaults(func=_cmd_radar)

    c = sub.add_parser("clips", help="saca clips verticales con subtítulos de un vídeo largo")
    c.add_argument("fuente", help="enlace del vídeo o archivo")
    c.add_argument("--n", type=int, default=8, help="cuántos clips (por defecto 8)")
    c.add_argument("--min", type=float, default=20, help="duración mínima en segundos (por defecto 20)")
    c.add_argument("--max", type=float, default=60, help="duración máxima en segundos (por defecto 60)")
    c.add_argument("--salida", default="clips", help="carpeta de salida (por defecto clips)")
    c.add_argument("--modelo", default="small", help="modelo de Whisper: tiny, base, small, medium (por defecto small)")
    c.add_argument("--idioma", default=None, help="idioma del vídeo, p. ej. es o en (por defecto lo detecta)")
    c.set_defaults(func=_cmd_clips)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
