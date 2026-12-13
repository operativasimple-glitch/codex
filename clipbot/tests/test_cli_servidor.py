import os
import socket
import subprocess
import sys
import time

import pytest
import requests

from clipbot.cli import main

pytest.importorskip("fastapi")
pytest.importorskip("uvicorn")


def test_servidor_needs_a_password(monkeypatch, tmp_path, capsys):
    monkeypatch.delenv("APP_PASSWORD", raising=False)
    assert main(["servidor", "--datos", str(tmp_path)]) == 1
    assert "APP_PASSWORD" in capsys.readouterr().err


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_servidor_boots_and_answers(tmp_path):
    port = _free_port()
    env = {**os.environ, "APP_PASSWORD": "secreto", "DATA_DIR": str(tmp_path), "PORT": str(port),
           "CLIPBOT_NO_SCHEDULER": "1"}
    proc = subprocess.Popen([sys.executable, "-m", "clipbot.cli", "servidor", "--host", "127.0.0.1"],
                            env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        deadline = time.time() + 20
        while True:
            try:
                r = requests.get(f"http://127.0.0.1:{port}/api/health", timeout=1)
                break
            except requests.ConnectionError:
                if proc.poll() is not None or time.time() > deadline:
                    raise AssertionError(proc.stdout.read() if proc.poll() is not None else "no arrancó")
                time.sleep(0.2)
        assert r.json() == {"ok": True}
        assert requests.get(f"http://127.0.0.1:{port}/api/campaigns", timeout=2).status_code == 401
        assert (tmp_path / "clipbot.db").exists()
        assert (tmp_path / "secret_key").exists()
    finally:
        proc.terminate()
        proc.wait(10)
