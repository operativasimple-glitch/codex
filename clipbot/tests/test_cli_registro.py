from clipbot.cli import main


def test_registro_flow(tmp_path, capsys):
    db = ["--db", str(tmp_path / "db"), "--config", str(tmp_path / "none.yaml")]
    assert main(["registro", "nuevo", "Gym", "https://tt/1", "--pago", "1.5", *db]) == 0
    assert "id 1" in capsys.readouterr().out
    assert main(["registro", "visitas", "1", "100000", *db]) == 0
    assert main(["registro", "informe", *db]) == 0
    out = capsys.readouterr().out
    assert "Gym" in out and "150.00" in out and "135.00" in out
    assert main(["registro", "visitas", "9", "1", *db]) == 1


def test_registro_informe_empty(tmp_path, capsys):
    assert main(["registro", "informe", "--db", str(tmp_path / "db"), "--config", str(tmp_path / "x.yaml")]) == 0
    assert "Todavía no has apuntado" in capsys.readouterr().out
