"""Alerts: Telegram when configured, otherwise the screen."""
from __future__ import annotations

import os
from collections.abc import Mapping

import requests

from .campaign import Campaign

_NAMES = {"tiktok": "TikTok", "instagram": "Instagram", "youtube": "YouTube", "x": "X"}


def format_alert(c: Campaign) -> str:
    second = f"${c.rate:.2f} por 1.000 visitas"
    if c.budget is not None:
        second += f" · quedan ${c.remaining:,.0f} de ${c.budget:,.0f}"
    lines = [f"💰 {c.title}", second]
    if c.platforms:
        lines.append("Redes: " + ", ".join(_NAMES[p] for p in c.platforms))
    if c.url:
        lines.append(c.url)
    return "\n".join(lines)


def notify(text: str, env: Mapping[str, str] = os.environ, post=requests.post, out=print) -> str:
    """Send text to Telegram; on any problem print it. Returns 'telegram' or 'pantalla'."""
    token, chat = env.get("TELEGRAM_BOT_TOKEN"), env.get("TELEGRAM_CHAT_ID")
    if token and chat:
        try:
            r = post(
                f"https://api.telegram.org/bot{token}/sendMessage",
                json={"chat_id": chat, "text": text, "disable_web_page_preview": True},
                timeout=15,
            )
            if r.status_code == 200:
                return "telegram"
        except Exception:
            pass
    out(text)
    return "pantalla"
