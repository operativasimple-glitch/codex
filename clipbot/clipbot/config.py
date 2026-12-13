"""Configuration loaded from config.yaml (Spanish keys)."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

ALL_PLATFORMS = ["tiktok", "instagram", "youtube", "x"]
# Public directory of Whop Content Rewards clipping campaigns (about 6 pages in Dec 2026).
CONTENT_REWARDS_DIRECTORY = "https://contentrewards.com/c/discover/clipping?page={pagina}"


@dataclass
class Source:
    name: str
    url: str
    pages: int = 1

    def urls(self) -> list[str]:
        if "{pagina}" not in self.url:
            return [self.url]
        return [self.url.replace("{pagina}", str(i)) for i in range(1, self.pages + 1)]


@dataclass
class Filters:
    min_rate: float = 1.0
    min_remaining: float = 300.0
    platforms: list[str] = field(default_factory=lambda: list(ALL_PLATFORMS))
    exclude: list[str] = field(default_factory=list)


@dataclass
class Config:
    sources: list[Source]
    filters: Filters = field(default_factory=Filters)
    interval_minutes: int = 15
    fee: float = 0.10
    max_alerts: int = 10  # alerts per pass; the rest are remembered without a message


def default_sources() -> list[Source]:
    return [Source("Content Rewards (Whop)", CONTENT_REWARDS_DIRECTORY, 8)]


def load_config(path: str | Path | None) -> Config:
    """Read config.yaml; a missing file gives the defaults."""
    data: dict = {}
    if path is not None and Path(path).exists():
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    sources = [
        Source(s["nombre"], s["url"], int(s.get("paginas", 1))) for s in data.get("fuentes") or []
    ] or default_sources()
    f = data.get("filtros") or {}
    defaults = Filters()
    filters = Filters(
        min_rate=float(f.get("pago_minimo", defaults.min_rate)),
        min_remaining=float(f.get("presupuesto_restante_minimo", defaults.min_remaining)),
        platforms=[p.lower() for p in f.get("redes", defaults.platforms)],
        exclude=list(f.get("excluir") or []),
    )
    return Config(
        sources=sources,
        filters=filters,
        interval_minutes=int(data.get("intervalo_minutos", 15)),
        fee=float(data.get("comision", 0.10)),
        max_alerts=int(data.get("max_avisos", 10)),
    )
