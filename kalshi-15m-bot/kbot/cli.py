"""Línea de comandos: python -m kbot <comando> [opciones]."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from .config import Asset, Config, load_config


def setup_logging(cfg: Config, verbose: bool) -> None:
    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    fmt = "%(asctime)s %(levelname)-7s %(message)s"
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format=fmt,
        handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler(cfg.data_dir / "bot.log")],
    )
    logging.getLogger("urllib3").setLevel(logging.WARNING)


def pick_assets(cfg: Config, names: list[str] | None) -> list[Asset]:
    if not names:
        return cfg.enabled_assets()
    wanted = {n.upper() for n in names}
    found = [a for a in cfg.assets if a.name in wanted]
    missing = wanted - {a.name for a in found}
    if missing:
        raise SystemExit(f"Activos no configurados: {', '.join(sorted(missing))}")
    return found


def cmd_discover(cfg: Config, args) -> None:
    from .kalshi import KalshiClient

    k = KalshiClient(args.env or "prod", base_url=cfg.kalshi["base_url"])
    series = k.list_series(category="Crypto") or k.list_series()
    rows = [s for s in series if s["ticker"].upper().endswith("15M")]
    if not rows:
        print("No encontré series que terminen en 15M. Prueba con --env prod.")
    for s in sorted(rows, key=lambda s: s["ticker"]):
        print(f"{s['ticker']:14s} {s.get('title', '')}  (fee_type={s.get('fee_type')}, "
              f"fee_multiplier={s.get('fee_multiplier')})")


def cmd_scan(cfg: Config, args) -> None:
    from .bot import Bot

    bot = Bot(cfg, live=False)
    for asset in pick_assets(cfg, args.assets):
        try:
            ev = bot.evaluate_asset(asset)
        except Exception as exc:  # noqa: BLE001
            print(f"[{asset.name}] error: {exc}")
            continue
        if ev is None:
            print(f"[{asset.name}] sin mercado abierto o sin datos")
            continue
        print(bot.describe(ev))
        comps = ", ".join(f"{k}={v:+.2f}" for k, v in ev.snapshot.components.items())
        print(f"      componentes: {comps} | sigma/min={ev.snapshot.sigma:.5f} | ventaja={ev.decision.edge:+.3f}")


def cmd_run(cfg: Config, args) -> None:
    from .bot import Bot

    live = args.live
    if live:
        if cfg.general["mode"] != "live":
            raise SystemExit("Para operar con dinero real pon general.mode = \"live\" en la configuración y usa --live.")
        env = cfg.general["environment"]
        print(f"\n*** MODO REAL en '{env}': el bot enviará órdenes a Kalshi. ***")
        if not args.yes:
            if input("Escribe SI para continuar: ").strip().upper() != "SI":
                raise SystemExit("Cancelado.")
    Bot(cfg, live=live).run()


def cmd_status(cfg: Config, args) -> None:
    from .ledger import Ledger

    for mode in ("paper", "live"):
        path = cfg.data_dir / f"ledger_{mode}.json"
        if path.exists():
            print(mode, Ledger.load(path).stats())
    if cfg.general["mode"] == "live" or args.balance:
        from .kalshi import KalshiClient

        k = KalshiClient(cfg.general["environment"], cfg.kalshi["key_id"], cfg.kalshi["private_key_path"],
                         cfg.kalshi["base_url"])
        if k.authenticated:
            print("saldo Kalshi:", k.get_balance())


def cmd_backtest(cfg: Config, args) -> None:
    from .backtest import run_spot_backtest
    from .feeds import make_feed

    feed = make_feed(cfg.feed["source"])
    for asset in pick_assets(cfg, args.assets):
        run_spot_backtest(cfg, feed, asset, args.days, args.entry_minutes, args.half_spread, cfg.data_dir)


def cmd_backtest_kalshi(cfg: Config, args) -> None:
    from .feeds import make_feed
    from .kalshi import KalshiClient
    from .kalshi_backtest import run_kalshi_backtest

    k = KalshiClient("prod", base_url=cfg.kalshi["base_url"])   # datos públicos de producción
    feed = make_feed(cfg.feed["source"])
    for asset in pick_assets(cfg, args.assets):
        run_kalshi_backtest(cfg, k, feed, asset, args.days, args.max_markets, cfg.data_dir)


def cmd_backtest_tv(cfg: Config, args) -> None:
    from .backtest_tv import run_tv_backtest
    from .kalshi import KalshiClient

    k = KalshiClient("prod", base_url=cfg.kalshi["base_url"])
    run_tv_backtest(cfg, k, Path(args.csv), args.asset, args.column, args.buy_column, args.sell_column,
                    args.threshold, args.mode, args.tz, args.delay, args.min_price, args.max_price, args.contracts)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="kbot", description="Bot de scalping para los mercados de 15 min de Kalshi")
    ap.add_argument("-c", "--config", default="config.toml", help="ruta del archivo de configuración")
    ap.add_argument("--env", choices=["demo", "prod"], help="sobrescribe general.environment")
    ap.add_argument("-v", "--verbose", action="store_true")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("discover", help="lista las series de 15 min disponibles en Kalshi")
    p = sub.add_parser("scan", help="evalúa una vez cada activo y muestra la señal (no opera)")
    p.add_argument("assets", nargs="*")
    p = sub.add_parser("run", help="ejecuta el bot (papel por defecto)")
    p.add_argument("--live", action="store_true", help="operar con dinero real (requiere mode=live)")
    p.add_argument("--yes", action="store_true", help="no pedir confirmación en modo real")
    p = sub.add_parser("status", help="resumen de operaciones y saldo")
    p.add_argument("--balance", action="store_true")
    for name, helptext in (("backtest", "backtest del indicador con velas del exchange"),
                           ("backtest-kalshi", "backtest con precios históricos reales de Kalshi")):
        p = sub.add_parser(name, help=helptext)
        p.add_argument("assets", nargs="*")
        p.add_argument("--days", type=float, default=14 if name == "backtest" else 7)
        if name == "backtest":
            p.add_argument("--entry-minutes", type=int, nargs="+", default=[2, 5, 8, 10, 12])
            p.add_argument("--half-spread", type=float, default=0.01)
        else:
            p.add_argument("--max-markets", type=int, default=3000)

    p = sub.add_parser("backtest-tv", help="backtest de TU indicador de TradingView (CSV exportado) en Kalshi")
    p.add_argument("csv", help="CSV exportado de TradingView (datos del gráfico o lista de operaciones)")
    p.add_argument("--asset", help="BTC, ETH, SOL, XRP... (si no, se deduce del nombre del archivo)")
    p.add_argument("--column", help="columna con la señal (1/-1, buy/sell, long/short, sube/baja...)")
    p.add_argument("--buy-column", help="columna que marca las señales de compra/sube")
    p.add_argument("--sell-column", help="columna que marca las señales de venta/baja")
    p.add_argument("--threshold", type=float, default=0.0, help="si la señal es numérica: |valor| mínimo")
    p.add_argument("--mode", choices=["change", "state"], default="change",
                   help="change = apuesta cuando la señal cambia; state = en cada ventana mientras dure")
    p.add_argument("--tz", help="zona horaria si las fechas no la llevan (p. ej. America/New_York)")
    p.add_argument("--delay", type=float, default=5.0, help="segundos entre la señal y la orden")
    p.add_argument("--min-price", type=float, default=0.02)
    p.add_argument("--max-price", type=float, default=0.98)
    p.add_argument("--contracts", type=int, default=10)

    args = ap.parse_args(argv)
    cfg_path = Path(args.config)
    cfg = load_config(cfg_path if cfg_path.exists() else None)
    if not cfg_path.exists():
        print(f"(No existe {cfg_path}; uso la configuración por defecto: papel + demo)")
    if args.env:
        cfg.general["environment"] = args.env
    setup_logging(cfg, args.verbose)
    {
        "discover": cmd_discover,
        "scan": cmd_scan,
        "run": cmd_run,
        "status": cmd_status,
        "backtest": cmd_backtest,
        "backtest-kalshi": cmd_backtest_kalshi,
        "backtest-tv": cmd_backtest_tv,
    }[args.cmd](cfg, args)


if __name__ == "__main__":
    main()
