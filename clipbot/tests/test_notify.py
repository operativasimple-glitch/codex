from types import SimpleNamespace

from clipbot.campaign import Campaign
from clipbot.notify import format_alert, notify


def test_format_alert():
    c = Campaign("https://w/c/1", "Dracula Nights", "https://w/c/1", 0.9, 962.78, 718.56, ["tiktok", "youtube"])
    assert format_alert(c) == (
        "💰 Dracula Nights\n$0.90 por 1.000 visitas · quedan $244 de $963\n"
        "Redes: TikTok, YouTube\nhttps://w/c/1"
    )


def test_format_alert_minimal():
    c = Campaign("title:p", "Pod", None, 2.0, None, None, [])
    assert format_alert(c) == "💰 Pod\n$2.00 por 1.000 visitas"


def test_notify_falls_back_to_print():
    printed = []

    def boom(*a, **k):
        raise OSError("no net")

    env = {"TELEGRAM_BOT_TOKEN": "t", "TELEGRAM_CHAT_ID": "1"}
    assert notify("hola", env=env, post=boom, out=printed.append) == "pantalla"
    assert printed == ["hola"]
    bad = lambda url, json, timeout: SimpleNamespace(status_code=401)
    assert notify("hey", env=env, post=bad, out=printed.append) == "pantalla"
    assert notify("x", env={}, out=printed.append) == "pantalla"
    assert printed == ["hola", "hey", "x"]


def test_notify_telegram_ok():
    calls = []

    def ok(url, json, timeout):
        calls.append((url, json))
        return SimpleNamespace(status_code=200)

    env = {"TELEGRAM_BOT_TOKEN": "t", "TELEGRAM_CHAT_ID": "1"}
    assert notify("hi", env=env, post=ok) == "telegram"
    assert calls[0][0] == "https://api.telegram.org/bott/sendMessage"
    assert calls[0][1]["chat_id"] == "1" and calls[0][1]["text"] == "hi"
