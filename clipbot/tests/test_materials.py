import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

import pytest

from clipbot import materials
from clipbot.materials import download_material, find_material_links, video_duration


def test_find_material_links_keeps_media_and_drops_profiles():
    links = [
        "https://contentrewards.com/c/discover",
        "https://www.youtube.com/watch?v=abc",
        "https://youtu.be/xyz",
        "https://www.youtube.com/@brand",
        "https://drive.google.com/drive/folders/123",
        "https://x.com/brand",
        "https://x.com/brand/status/42",
        "https://www.tiktok.com/@brand",
        "https://www.instagram.com/brand/",
        "https://cdn.example.com/raw/ep12.MP4?sig=1",
        "https://www.dropbox.com/s/abc/file.mov?dl=0",
        "https://www.youtube.com/watch?v=abc",
    ]
    assert find_material_links(links) == [
        "https://www.youtube.com/watch?v=abc",
        "https://youtu.be/xyz",
        "https://drive.google.com/drive/folders/123",
        "https://x.com/brand/status/42",
        "https://cdn.example.com/raw/ep12.MP4?sig=1",
        "https://www.dropbox.com/s/abc/file.mov?dl=0",
    ]


@pytest.fixture
def http_dir(tmp_path, sample_video):
    root = tmp_path / "srv"
    root.mkdir()
    (root / "ep.mp4").write_bytes(sample_video.read_bytes())
    handler = partial(SimpleHTTPRequestHandler, directory=str(root))
    handler.log_message = lambda *a: None
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


def test_direct_video_download(http_dir, tmp_path):
    files = download_material(f"{http_dir}/ep.mp4", tmp_path / "out")
    assert len(files) == 1 and files[0].suffix == ".mp4"
    assert video_duration(files[0]) == pytest.approx(30, abs=0.5)


def test_drive_goes_to_gdown(tmp_path, monkeypatch):
    calls = []

    def fake_folder(url, output, quiet, use_cookies=False):
        calls.append(("folder", url))
        (tmp_path / "out" / "a.mp4").write_bytes(b"x")
        (tmp_path / "out" / "notes.pdf").write_bytes(b"x")
        return [str(tmp_path / "out" / "a.mp4"), str(tmp_path / "out" / "notes.pdf")]

    monkeypatch.setattr(materials, "_gdown_folder", fake_folder)
    files = download_material("https://drive.google.com/drive/folders/123", tmp_path / "out")
    assert calls == [("folder", "https://drive.google.com/drive/folders/123")]
    assert [f.name for f in files] == ["a.mp4"]


def test_other_links_go_to_yt_dlp(tmp_path, monkeypatch):
    def fake_download(url, dest):
        p = dest / "fuente.mp4"
        p.write_bytes(b"x")
        return p

    monkeypatch.setattr(materials, "yt_download", fake_download)
    files = download_material("https://youtu.be/xyz", tmp_path / "out")
    assert [f.name for f in files] == ["fuente.mp4"]


def test_drive_folder_keeps_the_videos_that_did_download(tmp_path, monkeypatch):
    # gdown downloads file by file and raises at the end if any one failed (seen: a "B-rolls" item).
    def fake_folder(url, output, quiet, use_cookies=False):
        sub = tmp_path / "out" / "Hooks"
        sub.mkdir(parents=True)
        (tmp_path / "out" / "a.mp4").write_bytes(b"x")
        (sub / "b.MOV").write_bytes(b"x")
        (tmp_path / "out" / "notes.pdf").write_bytes(b"x")
        raise RuntimeError("Failed to download the following files:\n- out/B-rolls")

    monkeypatch.setattr(materials, "_gdown_folder", fake_folder)
    files = download_material("https://drive.google.com/drive/folders/123", tmp_path / "out")
    assert sorted(f.name for f in files) == ["a.mp4", "b.MOV"]


def test_drive_folder_with_nothing_downloaded_still_fails(tmp_path, monkeypatch):
    def fake_folder(url, output, quiet, use_cookies=False):
        raise RuntimeError("Failed to download the following files:\n- out/B-rolls")

    monkeypatch.setattr(materials, "_gdown_folder", fake_folder)
    with pytest.raises(RuntimeError, match="B-rolls"):
        download_material("https://drive.google.com/drive/folders/123", tmp_path / "out")
