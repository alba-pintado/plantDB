import json

import pytest

from plantdb import core


@pytest.fixture
def db():
    d = {}
    core.add_plant(d, "Nymphaea alba (Nenúfar blanco)", 30, "acuatico", ["huesca", "Navarra"])
    core.add_plant(d, "Pinus pinea (Pino piñonero)", 1500, "Terrestre", ["Madrid", "Huesca"], dna="atgGCTtaa")
    core.add_plant(d, "Thymus vulgaris (Tomillo)", 20, "terrestre", ["Toledo"])
    return d


def test_normalisation_of_input(db):
    n = db["Nymphaea alba (Nenúfar blanco)"]
    assert n["hábitat"] == "acuático"            # 'acuatico' -> canonical
    assert n["provincias"] == ["Huesca", "Navarra"]  # 'huesca' -> official spelling


def test_overwrite_returns_true_and_keeps_dna(db):
    existed = core.add_plant(db, "Pinus pinea (Pino piñonero)", 1600, "terrestre", ["Madrid"])
    assert existed is True
    assert db["Pinus pinea (Pino piñonero)"]["tamaño"] == 1600
    assert db["Pinus pinea (Pino piñonero)"]["adn"] == "ATGGCTTAA"


@pytest.mark.parametrize("kwargs,msg", [
    ({"size": -1}, "positivo"),
    ({"habitat": "aéreo"}, "hábitat"),
    ({"provinces": ["Narnia"]}, "Narnia"),
    ({"provinces": []}, "provincia"),
    ({"name": "  "}, "vacío"),
])
def test_invalid_data(kwargs, msg):
    args = {"name": "X", "size": 10, "habitat": "terrestre", "provinces": ["Madrid"]} | kwargs
    with pytest.raises(ValueError, match=msg):
        core.add_plant({}, **args)


def test_search_by_size_sorted_and_inclusive(db):
    assert core.search_by_size(db, 20, 30) == [("Thymus vulgaris (Tomillo)", 20.0),
                                                ("Nymphaea alba (Nenúfar blanco)", 30.0)]
    assert core.search_by_size(db, 30, 20) == core.search_by_size(db, 20, 30)   # swapped limits


def test_search_by_habitat(db):
    assert core.search_by_habitat(db, "TERRESTRE") == ["Pinus pinea (Pino piñonero)", "Thymus vulgaris (Tomillo)"]


def test_search_by_province_ignores_case_and_accents():
    d = {}
    core.add_plant(d, "A", 1, "terrestre", ["León"])
    assert core.search_by_province(d, "leon") == ["A"]
    with pytest.raises(ValueError):
        core.search_by_province(d, "Gondor")


def test_search_by_dna(db):
    assert core.search_by_dna(db, "gct") == ["Pinus pinea (Pino piñonero)"]
    assert core.search_by_dna(db, "CCCC") == []


def test_find_plant_by_scientific_name_only(db):
    assert core.find_plant(db, "pinus PINEA") == "Pinus pinea (Pino piñonero)"


def test_delete(db):
    core.delete_plant(db, "thymus vulgaris")
    assert core.find_plant(db, "Thymus vulgaris") is None
    with pytest.raises(KeyError):
        core.delete_plant(db, "no existe")


def test_roundtrip_and_missing_file(tmp_path, db):
    f = tmp_path / "sub" / "bbdd.json"
    assert core.load_db(f) == {}
    core.save_db(db, f)
    assert core.load_db(f) == db
    assert "Nenúfar" in f.read_text(encoding="utf-8")   # ensure_ascii=False


def test_corrupted_file_is_not_overwritten(tmp_path):
    f = tmp_path / "bad.json"
    f.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError):
        core.load_db(f)
    assert f.read_text() == "{not json"


def test_original_database_loads():
    d = core.load_db("data/BBDD_plantas.json")
    assert len(d) == 29
    for rec in d.values():
        assert rec["hábitat"] in core.HABITATS
        assert all(p in core.PROVINCIAS_ES for p in rec["provincias"])
        assert rec["tamaño"] > 0


def test_stats(db):
    s = core.stats(db)
    assert s["n_plantas"] == 3 and s["acuáticas"] == 1 and s["con_adn"] == 1
    assert s["top_provincias"][0] == ("Huesca", 2)
    json.dumps(s)   # serialisable


def test_province_aliases():
    assert core.canonical_province("girona") == "Gerona"
    assert core.canonical_province("A Coruña") == "La Coruña"
