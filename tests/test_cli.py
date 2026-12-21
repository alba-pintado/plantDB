import builtins

from plantdb import cli, core


def run_menu(monkeypatch, tmp_path, answers):
    it = iter(answers)
    monkeypatch.setattr(builtins, "input", lambda *_: next(it))
    db = tmp_path / "db.json"
    cli.main(["--db", str(db)])
    return core.load_db(db)


def test_menu_add_dna_search_translate(monkeypatch, tmp_path, capsys):
    db = run_menu(monkeypatch, tmp_path, [
        "1", "Nymphaea alba", "30,5", "acuático", "huesca, navarra", "",   # add (no DNA)
        "7", "nymphaea alba", "ATGGCTTGGTAA",                              # add DNA
        "8", "gcttgg",                                                     # search by DNA
        "9", "Nymphaea alba", "n",                                         # translate
        "4", "abc", "10", "40",                                            # invalid number retried
        "0",
    ])
    out = capsys.readouterr().out
    assert db["Nymphaea alba"]["tamaño"] == 30.5
    assert db["Nymphaea alba"]["provincias"] == ["Huesca", "Navarra"]
    assert "1. Nymphaea alba" in out
    assert "Proteína: MAW*" in out
    assert "Debes introducir un número válido" in out


def test_menu_errors_do_not_crash(monkeypatch, tmp_path, capsys):
    run_menu(monkeypatch, tmp_path, ["1", "X", "-5", "terrestre", "Madrid", "", "6", "Mordor", "99", "0"])
    out = capsys.readouterr().out
    assert "positivo" in out and "Provincia no válida" in out and "Opción no válida" in out


def test_autosave_without_exit(monkeypatch, tmp_path):
    it = iter(["1", "A", "1", "terrestre", "Madrid", ""])
    monkeypatch.setattr(builtins, "input", lambda *_: next(it))
    db = tmp_path / "db.json"
    try:
        cli.main(["--db", str(db)])
    except StopIteration:          # simulate the program being closed abruptly
        pass
    assert "A" in core.load_db(db)


def test_subcommands(capsys):
    cli.main(["--db", "data/BBDD_plantas.json", "search", "--habitat", "acuatico"])
    cli.main(["--db", "data/BBDD_plantas.json", "stats"])
    out = capsys.readouterr().out
    assert "1. " in out and "Especies: 29" in out
