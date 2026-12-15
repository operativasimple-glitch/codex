"""The installable app, driven in a real browser against a live server."""
import os
import socket
import subprocess
import threading
import time

import pytest

pytest.importorskip("playwright")
uvicorn = pytest.importorskip("uvicorn")
from playwright.sync_api import expect, sync_playwright  # noqa: E402

from clipbot.browser import Page  # noqa: E402
from clipbot.campaign import Campaign  # noqa: E402
from clipbot.config import Config, Filters, Source  # noqa: E402
from clipbot.detail import Detail  # noqa: E402
from clipbot.server import create_app  # noqa: E402
from clipbot.store import Store  # noqa: E402
from clipbot.worker import Settings  # noqa: E402

NEW = "https://contentrewards.com/c/campaigns/samsung"
READY = "https://contentrewards.com/c/campaigns/fundingpips"
BUSY = "https://contentrewards.com/c/campaigns/omeo"
FAILED = "https://contentrewards.com/c/campaigns/exotic"
RULES_PAGE = "Content requirements\n2 rules\nTag @exotic.\nNo paid promotion.\nReference materials"


class FakeScheduler:
    def __init__(self):
        self.calls = []

    def enqueue(self, cid, source=None):
        self.calls.append((cid, source))


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def live(tmp_path):
    settings = Settings(data_dir=tmp_path, app_password="secreto")
    store = Store(settings.db_file)
    store.upsert_campaign(Campaign(NEW, "Samsung Galaxy Foldable Phone Clipping Campaign", NEW,
                                   2.0, 15000.0, 3400.0, [], "CR"))
    store.set_detail(NEW, Detail(rate=2.0, max_payout=100.0, category="Tech",
                                 platforms=["tiktok", "instagram"]))
    store.upsert_campaign(Campaign(READY, "Fundingpips", READY, 5.0, 5000.0, 500.0, [], "CR"))
    store.set_status(READY, "ready")
    store.upsert_campaign(Campaign(BUSY, "omeo.chat", BUSY, 21.0, 2000.0, 100.0, [], "CR"))
    store.set_status(BUSY, "processing", "Transcribiendo vídeo 1 de 2")
    store.upsert_campaign(Campaign(FAILED, "THE EXOTIC.XYZ PUBLIC LAUNCH", FAILED, 3.0, 2000.0, 100.0, [], "CR"))
    store.set_status(FAILED, "error", "Error: algo ha fallado")
    clip = settings.clips_dir / "fp" / "clip_01.mp4"
    clip.parent.mkdir(parents=True)
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=size=360x640:rate=25:duration=4",
         "-f", "lavfi", "-i", "sine=frequency=440:duration=4", "-c:v", "libx264", "-preset", "ultrafast",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", "-movflags", "+faststart", str(clip)],
        check=True,
    )
    store.add_clip(READY, "fp/clip_01.mp4", 10.0, 34.0, "Así pasé el reto en una semana.",
                   "Así pasé el reto en una semana. #fundingpips")
    sched = FakeScheduler()
    config = Config(sources=[Source("CR", "https://cr")], filters=Filters())
    app = create_app(settings, store, config, scheduler=sched,
                     fetch_page=lambda url, **k: Page(RULES_PAGE, [], "", url))
    port = _free_port()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.time() + 10
    while not server.started and time.time() < deadline:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}", store, sched, settings
    server.should_exit = True
    thread.join(5)


@pytest.mark.browser
def test_app_login_campaigns_clips_and_earnings(live):
    base, store, sched, settings = live
    shot = os.environ.get("CLIPBOT_SCREENSHOTS")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1,
                                      permissions=["clipboard-read", "clipboard-write"])
        # Stand-in for the iPhone share sheet: records what the page tries to share.
        context.add_init_script("""
            window.__shared = null;
            navigator.canShare = (d) => !!(d && d.files && d.files.length);
            navigator.share = async (d) => {
                window.__shared = {n: d.files.length, type: d.files[0].type, size: d.files[0].size};
            };
        """)
        page = context.new_page()
        page.goto(base + "/")
        if shot:
            page.get_by_label("Contraseña").wait_for()
            page.screenshot(path=f"{shot}/login.png")

        page.get_by_label("Contraseña").fill("mala")
        page.get_by_role("button", name="Entrar").click()
        expect(page.get_by_text("Contraseña incorrecta")).to_be_visible()

        page.get_by_label("Contraseña").fill("secreto")
        page.get_by_role("button", name="Entrar").click()
        card = page.locator("article", has_text="Samsung Galaxy Foldable")
        expect(card).to_be_visible()
        expect(card).to_contain_text("$2")
        expect(card).to_contain_text("quedan $11.6K de $15K")
        expect(card).to_contain_text("Hasta $100 por clip")
        expect(card).to_contain_text("TikTok")
        if shot:
            page.screenshot(path=f"{shot}/campanas.png")

        card.get_by_role("button", name="Ya me he apuntado").click()
        expect(card).to_have_count(0)
        assert sched.calls == [(NEW, None)]

        page.get_by_role("link", name="Clips").click()
        group = page.locator("section", has_text="Fundingpips")
        expect(group).to_be_visible()
        expect(page.locator("section", has_text="omeo.chat")).to_contain_text("Transcribiendo vídeo 1 de 2")
        video = group.locator("video").first
        expect(video).to_have_attribute("src", "/clips/fp/clip_01.mp4#t=0.1")
        page.wait_for_function("v => v.readyState >= 1", arg=video.element_handle(), timeout=10000)
        if shot:
            page.screenshot(path=f"{shot}/clips.png")

        group.get_by_role("button", name="Ver clip 1 de Fundingpips").click()
        sheet = page.get_by_role("dialog")
        expect(sheet).to_contain_text("#fundingpips")
        expect(sheet.get_by_role("button", name="Copiar texto")).to_be_visible()
        share = sheet.get_by_role("button", name="Compartir")
        expect(share).to_be_enabled()
        share.click()
        page.wait_for_function("window.__shared !== null")
        shared = page.evaluate("window.__shared")
        clip_size = (settings.clips_dir / "fp" / "clip_01.mp4").stat().st_size
        assert shared == {"n": 1, "type": "video/mp4", "size": clip_size}
        assert page.evaluate("navigator.clipboard.readText()") == "Así pasé el reto en una semana. #fundingpips"
        if shot:
            page.wait_for_timeout(500)
            page.screenshot(path=f"{shot}/sheet.png")
        sheet.get_by_role("button", name="He publicado").click()
        sheet.get_by_label("Enlace del post").fill("https://www.tiktok.com/@yo/video/1")
        sheet.get_by_role("button", name="Guardar enlace").click()
        expect(sheet).to_have_count(0)
        assert store.posts_list()[0]["url"] == "https://www.tiktok.com/@yo/video/1"

        page.get_by_role("link", name="Ganancias").click()
        row = page.locator("li", has_text="tiktok.com")
        expect(row).to_be_visible()
        row.get_by_label("Visitas").fill("25000")
        row.get_by_label("Visitas").press("Enter")
        expect(page.get_by_text("$112.50").first).to_be_visible()
        if shot:
            page.wait_for_timeout(3500)
            page.screenshot(path=f"{shot}/ganancias.png")

        page.get_by_role("link", name="Ajustes").click()
        expect(page.get_by_role("button", name="Enviar código")).to_be_visible()
        if shot:
            page.screenshot(path=f"{shot}/ajustes.png")
        browser.close()


@pytest.mark.browser
def test_failed_campaign_can_be_retried(live):
    base, store, sched, settings = live
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 390, "height": 844})
        page.goto(base + "/")
        page.get_by_label("Contraseña").fill("secreto")
        page.get_by_role("button", name="Entrar").click()
        page.get_by_role("link", name="Clips").click()
        group = page.locator("section", has_text="THE EXOTIC.XYZ")
        expect(group).to_contain_text("Ha fallado")
        with page.expect_response(lambda r: r.url.endswith("/joined")):
            group.get_by_role("button", name="Reintentar").click()
        assert sched.calls == [(FAILED, None)]
        browser.close()


@pytest.mark.browser
def test_redo_button_flips_subtitles(live):
    base, store, sched, settings = live
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 390, "height": 844})
        page.goto(base + "/")
        page.get_by_label("Contraseña").fill("secreto")
        page.get_by_role("button", name="Entrar").click()
        page.get_by_role("link", name="Clips").click()
        group = page.locator("section", has_text="Fundingpips")
        with page.expect_response(lambda r: r.url.endswith("/redo")):
            group.get_by_role("button", name="Rehacer sin subtítulos").click()
        assert sched.calls == [(READY, None)] and store.get_campaign(READY)["subtitles"] is False
        expect(group.get_by_role("button", name="Rehacer con subtítulos")).to_be_visible()
        browser.close()


def _clips_tab(p, base):
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 390, "height": 844})
    page.goto(base + "/")
    page.get_by_label("Contraseña").fill("secreto")
    page.get_by_role("button", name="Entrar").click()
    page.get_by_role("link", name="Clips").click()
    return browser, page


WARN = "Ojo: alguna regla habla de pagar promoción, anuncios o visitas. Léelas antes de pagar a TikTok."
QUIET = "Ninguna regla habla de promoción pagada. Si vas a pagar, pregunta antes a la campaña."


@pytest.mark.browser
def test_rules_warn_about_paid_promotion(live):
    base, store, sched, settings = live
    store.set_detail(READY, Detail(rules=["Tag @fp.", "No paid promotion or <b>boost</b>."]))
    with sync_playwright() as p:
        browser, page = _clips_tab(p, base)
        group = page.locator("section", has_text="Fundingpips")
        expect(group).to_contain_text(WARN)
        group.get_by_text("Reglas de la campaña (2)").click()
        rules = group.locator("li")
        expect(rules).to_have_count(2)
        expect(rules.nth(1)).to_have_class("paid")
        expect(rules.nth(1)).to_have_text("No paid promotion or <b>boost</b>.")
        expect(rules.nth(0)).not_to_have_class("paid")
        browser.close()


@pytest.mark.browser
def test_rules_quiet_note_when_nothing_about_paying(live):
    base, store, sched, settings = live
    store.set_detail(READY, Detail(rules=["Tag @fp."]))
    with sync_playwright() as p:
        browser, page = _clips_tab(p, base)
        group = page.locator("section", has_text="Fundingpips")
        expect(group.get_by_text("Reglas de la campaña (1)")).to_be_visible()
        expect(group).not_to_contain_text(WARN)
        group.get_by_text("Reglas de la campaña (1)").click()
        expect(group.get_by_text(QUIET)).to_be_visible()
        browser.close()


@pytest.mark.browser
def test_read_rules_button(live):
    base, store, sched, settings = live
    store.set_detail(READY, Detail(rules=[]))
    settings.session_file.write_text("{}")
    with sync_playwright() as p:
        browser, page = _clips_tab(p, base)
        empty = page.locator("section", has_text="Fundingpips")
        expect(empty).to_contain_text("No he encontrado las reglas en la página.")
        expect(empty.get_by_role("link", name="Abrir campaña")).to_have_attribute("href", READY)
        expect(empty.get_by_role("button", name="Leer otra vez")).to_be_visible()
        group = page.locator("section", has_text="THE EXOTIC.XYZ")
        expect(group).to_contain_text("Aún no he leído las reglas.")
        with page.expect_response(lambda r: r.url.endswith("/rules")):
            group.get_by_role("button", name="Leer reglas").click()
        expect(group.get_by_text("Reglas de la campaña (2)")).to_be_visible()
        expect(group).to_contain_text(WARN)
        assert store.get_campaign(FAILED)["detail"]["rules"] == ["Tag @exotic.", "No paid promotion."]
        browser.close()
