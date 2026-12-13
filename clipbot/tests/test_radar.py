from clipbot.browser import RawCard
from clipbot.cli import main
from clipbot.config import Config, Filters, Source
from clipbot.radar import run_once
from clipbot.store import Store


def test_run_once_alerts_best_first_and_once(tmp_path):
    cfg = Config(sources=[Source("S", "https://s")], filters=Filters(min_rate=1.0, min_remaining=0, platforms=["tiktok"]))
    cards = [
        RawCard("Low\n$1 / 1K\nBudget: $5,000\nTikTok", "https://s/1"),
        RawCard("High\n$3 / 1K\nBudget: $5,000\nTikTok", "https://s/2"),
        RawCard("Cheap\n$0.2 / 1K\nTikTok", "https://s/3"),
    ]
    sent = []
    out = run_once(cfg, Store(tmp_path / "db"), fetch=lambda url, **k: cards, send=sent.append)
    assert [c.title for c in out] == ["High", "Low"] and len(sent) == 2
    assert run_once(cfg, Store(tmp_path / "db"), fetch=lambda url, **k: cards, send=sent.append) == []


def test_run_once_same_campaign_on_two_pages_alerts_once(tmp_path):
    cfg = Config(sources=[Source("S", "https://s/p/{pagina}/", 2)], filters=Filters(min_remaining=0))
    card = RawCard("A\n$2 / 1K", "https://s/1")
    sent = []
    out = run_once(cfg, Store(tmp_path / "db"), fetch=lambda url, **k: [card], send=sent.append)
    assert len(out) == 1 and len(sent) == 1


def test_run_once_survives_fetch_error(tmp_path, capsys):
    cfg = Config(sources=[Source("S", "https://s")], filters=Filters())

    def bad(url, **k):
        raise RuntimeError("timeout")

    assert run_once(cfg, Store(tmp_path / "db"), fetch=bad, send=print) == []
    assert "Error leyendo https://s" in capsys.readouterr().out


def test_cli_radar_once(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("clipbot.radar.fetch_cards", lambda url, **k: [RawCard("A\n$2 / 1K\nTikTok", "https://s/1")])
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    assert main(["radar", "--una-vez", "--config", str(tmp_path / "none.yaml"), "--db", str(tmp_path / "db")]) == 0
    assert "💰 A" in capsys.readouterr().out


def test_run_once_uses_card_label_as_title(tmp_path):
    cfg = Config(sources=[Source("S", "https://s")], filters=Filters(min_remaining=0))
    card = RawCard("Agency\n·\n1w\nShort\n$1K\n/$9K\n$2/1K", "https://s/1", "Preview Short")
    out = run_once(cfg, Store(tmp_path / "db"), fetch=lambda url, **k: [card], send=lambda t: None)
    assert out[0].title == "Short" and out[0].budget == 9000.0


def test_run_once_alerts_only_the_best_but_remembers_all(tmp_path):
    cfg = Config(sources=[Source("S", "https://s")], filters=Filters(min_remaining=0), max_alerts=3)
    cards = [RawCard(f"C{i}\n${i}/1K", f"https://s/{i}") for i in range(1, 16)]
    sent = []
    out = run_once(cfg, Store(tmp_path / "db"), fetch=lambda url, **k: cards, send=sent.append)
    assert len(out) == 15
    assert [t.splitlines()[0] for t in sent] == ["💰 C15", "💰 C14", "💰 C13"]
    assert run_once(cfg, Store(tmp_path / "db"), fetch=lambda url, **k: cards, send=sent.append) == []
