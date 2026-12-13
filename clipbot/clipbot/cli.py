"""Command line: clipbot radar | clips | registro | servidor."""
from __future__ import annotations

import argparse
import os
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
        new = radar.run_once(config, store, save_html_dir=args.guardar_html)
        line = f"[{datetime.now():%H:%M}] {len(new)} campañas nuevas"
        if len(new) > config.max_alerts:
            line += f" (te he avisado de las {config.max_alerts} mejores)"
        print(line)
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


def _cmd_registro(args) -> int:
    store = Store(args.db)
    if args.accion == "nuevo":
        post_id = store.add_post(args.campana, args.enlace, args.pago)
        print(f"Apuntado con id {post_id}. Actualiza sus visitas con: clipbot registro visitas {post_id} <número>")
        return 0
    if args.accion == "visitas":
        try:
            store.set_views(args.id, args.numero)
        except KeyError:
            print(f"No hay ningún post con id {args.id}")
            return 1
        print(f"Post {args.id}: {args.numero:,} visitas")
        return 0
    fee = load_config(args.config).fee
    rows = store.report(fee)
    if not rows:
        print("Todavía no has apuntado ningún post. Usa: clipbot registro nuevo <campaña> <enlace> --pago <$ por 1.000>")
        return 0
    print(f"{'Campaña':<30} {'Posts':>5} {'Visitas':>12} {'Bruto $':>10} {'Neto $':>10}")
    for r in rows:
        print(f"{r.campaign[:30]:<30} {r.posts:>5} {r.views:>12,} {r.gross:>10.2f} {r.net:>10.2f}")
    print(
        f"{'TOTAL':<30} {sum(r.posts for r in rows):>5} {sum(r.views for r in rows):>12,} "
        f"{sum(r.gross for r in rows):>10.2f} {sum(r.net for r in rows):>10.2f}"
    )
    print(f"(Neto = bruto menos la comisión del {fee:.0%})")
    return 0


def _cmd_servidor(args) -> int:
    password = os.environ.get("APP_PASSWORD", "").strip()
    if not password:
        print("Falta la contraseña de la app: define la variable APP_PASSWORD.", file=sys.stderr)
        return 1
    try:
        import uvicorn

        from .push import send_push
        from .server import create_app
        from .worker import Scheduler, Settings
    except ImportError as e:
        print(f"Falta una pieza del servidor ({e.name}). Instala: pip install '.[server,radar,clips]'", file=sys.stderr)
        return 1

    data_dir = Path(args.datos or os.environ.get("DATA_DIR") or "/data")
    data_dir.mkdir(parents=True, exist_ok=True)
    settings = Settings(
        data_dir=data_dir,
        app_password=password,
        interval_minutes=int(os.environ.get("INTERVALO_MINUTOS") or 30),
        whisper_model=os.environ.get("WHISPER_MODEL") or "small",
        keep_days=int(os.environ.get("DIAS_CLIPS") or 10),
    )
    store = Store(settings.db_file)
    config = load_config(data_dir / "config.yaml")

    def push(title: str, body: str, url: str = "/") -> int:
        try:
            return send_push(store, data_dir, title, body, url)
        except Exception as e:  # a failed notification must never stop the work
            print(f"No he podido enviar el aviso: {e}", file=sys.stderr)
            return 0

    scheduler = Scheduler(settings, config, store, notify=push)
    try:
        from .login import LoginRelay
        relay = LoginRelay(settings.session_file, debug_dir=settings.debug_dir)
    except ImportError:
        relay = None
    app = create_app(settings, store, config, scheduler=scheduler, relay=relay, push_sender=push)
    if os.environ.get("CLIPBOT_NO_SCHEDULER") != "1":
        scheduler.start()
    port = args.port or int(os.environ.get("PORT") or 8000)
    print(f"Clipbot escuchando en el puerto {port} (datos en {data_dir})", flush=True)
    uvicorn.run(app, host=args.host, port=port, proxy_headers=True, forwarded_allow_ips="*", log_level="warning")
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

    reg = sub.add_parser("registro", help="apunta tus posts y calcula lo que vas a cobrar")
    acciones = reg.add_subparsers(dest="accion", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--db", default="clipbot.db", help="base de datos (por defecto clipbot.db)")
    common.add_argument("--config", default="config.yaml", help="configuración, para la comisión")
    n = acciones.add_parser("nuevo", parents=[common], help="apunta un post subido a una campaña")
    n.add_argument("campana", metavar="CAMPAÑA")
    n.add_argument("enlace", metavar="ENLACE")
    n.add_argument("--pago", type=float, required=True, help="dólares por cada 1.000 visitas")
    v = acciones.add_parser("visitas", parents=[common], help="actualiza las visitas de un post")
    v.add_argument("id", type=int)
    v.add_argument("numero", type=int, metavar="NÚMERO")
    acciones.add_parser("informe", parents=[common], help="visitas y cobro estimado por campaña")
    reg.set_defaults(func=_cmd_registro)

    s = sub.add_parser("servidor", help="la app y el trabajo automático, para Railway o cualquier servidor")
    s.add_argument("--datos", default=None, help="carpeta de datos (por defecto $DATA_DIR o /data)")
    s.add_argument("--host", default="0.0.0.0", help="dirección donde escuchar (por defecto 0.0.0.0)")
    s.add_argument("--port", type=int, default=None, help="puerto (por defecto $PORT o 8000)")
    s.set_defaults(func=_cmd_servidor)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
