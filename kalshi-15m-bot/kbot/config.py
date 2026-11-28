"""Carga de configuración (TOML) con valores por defecto seguros."""

from __future__ import annotations

import copy
import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# Símbolo de cada activo en cada fuente de precios. Kalshi liquida con los
# índices CF Benchmarks (BRTI para BTC, etc.); usamos un exchange spot como proxy.
DEFAULT_SYMBOLS: dict[str, dict[str, str]] = {
    "BTC": {"coinbase": "BTC-USD", "kraken": "XBTUSD", "binance": "BTCUSDT", "binanceus": "BTCUSD"},
    "ETH": {"coinbase": "ETH-USD", "kraken": "ETHUSD", "binance": "ETHUSDT", "binanceus": "ETHUSD"},
    "SOL": {"coinbase": "SOL-USD", "kraken": "SOLUSD", "binance": "SOLUSDT", "binanceus": "SOLUSD"},
    "XRP": {"coinbase": "XRP-USD", "kraken": "XRPUSD", "binance": "XRPUSDT", "binanceus": "XRPUSD"},
    "DOGE": {"coinbase": "DOGE-USD", "kraken": "XDGUSD", "binance": "DOGEUSDT", "binanceus": "DOGEUSD"},
}

DEFAULTS: dict[str, Any] = {
    "general": {
        "mode": "paper",            # paper | live
        "environment": "demo",      # demo | prod
        "poll_seconds": 5,
        "data_dir": "data",
        "paper_bankroll": 100.0,
        "signal_log_seconds": 30,
        "settle_delay_seconds": 20,
    },
    "kalshi": {
        "key_id": "",
        "private_key_path": "",
        "base_url": "",             # vacío = el host oficial del entorno elegido
    },
    "feed": {
        "source": "coinbase",       # coinbase | kraken | binance | binanceus
        "candle_refresh_seconds": 20,
        "history_minutes": 300,
    },
    "assets": [
        {"name": "BTC", "series": "KXBTC15M", "enabled": True},
        {"name": "ETH", "series": "KXETH15M", "enabled": True},
        {"name": "SOL", "series": "KXSOL15M", "enabled": True},
        {"name": "XRP", "series": "KXXRP15M", "enabled": True},
    ],
    "signal": {
        "source": "local",          # local | tradingview | both
        "ema_fast": 9,
        "ema_slow": 21,
        "rsi_len": 14,
        "macd_fast": 12,
        "macd_slow": 26,
        "macd_signal": 9,
        "vwap_len": 60,
        "mom_len": 5,
        "weights": {"ema": 1.0, "macd": 1.0, "rsi": 1.0, "vwap": 1.0, "mom": 1.0},
        "tradingview_max_age_seconds": 150,
        "webhook_host": "0.0.0.0",
        "webhook_port": 8080,
        "webhook_secret": "",
    },
    "model": {
        "vol_halflife_minutes": 30,
        "vol_multiplier": 1.0,
        "vol_floor": 0.0002,        # volatilidad mínima por minuto (log-retorno)
        "drift_weight": 0.0,        # cuánto inclina el indicador la probabilidad (ver RESULTADOS_BACKTEST.md)
        "settlement_avg_seconds": 60,
        "max_strike_distance": 0.05,  # descarta si spot y strike difieren > 5 %
    },
    "strategy": {
        "type": "fair_value",       # fair_value | indicator
        "min_edge": 0.04,
        "indicator_threshold": 0.35,
        "indicator_max_price": 0.60,
        "min_seconds_elapsed": 60,
        "min_seconds_remaining": 45,
        "max_spread": 0.06,
        "min_price": 0.05,
        "max_price": 0.95,
    },
    "risk": {
        "sizing": "fixed",          # fixed | kelly
        "kelly_fraction": 0.1,
        "max_contracts_per_trade": 10,
        "max_cost_per_trade": 5.0,
        "max_cost_per_market": 10.0,
        "max_trades_per_market": 2,
        "max_open_cost": 30.0,
        "daily_loss_limit": 25.0,
        "kill_switch_file": "STOP",
    },
    "fees": {
        "taker_rate": 0.07,
        "use_series_multiplier": True,
    },
}


def _merge(base: dict, override: dict) -> dict:
    out = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = copy.deepcopy(value)
    return out


@dataclass
class Asset:
    name: str
    series: str
    enabled: bool = True
    symbols: dict[str, str] = field(default_factory=dict)

    def symbol(self, source: str) -> str:
        if source in self.symbols:
            return self.symbols[source]
        try:
            return DEFAULT_SYMBOLS[self.name.upper()][source]
        except KeyError as exc:
            raise ValueError(
                f"No hay símbolo para {self.name} en la fuente '{source}'. "
                f"Añade [assets.symbols] {source} = \"...\" en la configuración."
            ) from exc


class Config:
    """Acceso por secciones: cfg.general['mode'], cfg.risk['max_open_cost'], ..."""

    def __init__(self, raw: dict[str, Any], path: Path | None = None):
        self.raw = raw
        self.path = path
        for section in ("general", "kalshi", "feed", "signal", "model", "strategy", "risk", "fees"):
            setattr(self, section, raw[section])
        self.assets = [
            Asset(
                name=a["name"].upper(),
                series=a["series"].upper(),
                enabled=bool(a.get("enabled", True)),
                symbols=dict(a.get("symbols", {})),
            )
            for a in raw["assets"]
        ]
        # Las credenciales pueden venir del entorno (recomendado).
        self.kalshi["key_id"] = os.environ.get("KALSHI_API_KEY_ID", self.kalshi["key_id"])
        self.kalshi["private_key_path"] = os.environ.get(
            "KALSHI_PRIVATE_KEY_PATH", self.kalshi["private_key_path"]
        )
        self.signal["webhook_secret"] = os.environ.get(
            "TV_WEBHOOK_SECRET", self.signal["webhook_secret"]
        )
        self._validate()

    def _validate(self) -> None:
        g = self.general
        if g["mode"] not in ("paper", "live"):
            raise ValueError("general.mode debe ser 'paper' o 'live'")
        if g["environment"] not in ("demo", "prod"):
            raise ValueError("general.environment debe ser 'demo' o 'prod'")
        if self.signal["source"] not in ("local", "tradingview", "both"):
            raise ValueError("signal.source debe ser local, tradingview o both")
        if self.strategy["type"] not in ("fair_value", "indicator"):
            raise ValueError("strategy.type debe ser fair_value o indicator")
        if self.risk["sizing"] not in ("fixed", "kelly"):
            raise ValueError("risk.sizing debe ser fixed o kelly")
        if self.feed["source"] not in ("coinbase", "kraken", "binance", "binanceus"):
            raise ValueError("feed.source no válido")

    @property
    def data_dir(self) -> Path:
        base = self.path.parent if self.path else Path.cwd()
        d = Path(self.general["data_dir"])
        return d if d.is_absolute() else base / d

    def enabled_assets(self) -> list[Asset]:
        return [a for a in self.assets if a.enabled]


def load_config(path: str | os.PathLike | None) -> Config:
    if path is None:
        return Config(copy.deepcopy(DEFAULTS))
    p = Path(path)
    with p.open("rb") as fh:
        user = tomllib.load(fh)
    raw = _merge(DEFAULTS, {k: v for k, v in user.items() if k != "assets"})
    if "assets" in user:
        raw["assets"] = user["assets"]
    return Config(raw, p.resolve())
