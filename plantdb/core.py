"""Core logic of plantDB: storage, validation and searches.

Everything here is pure (no input()/print()), so it can be tested and reused
from the interactive menu, the command line or a notebook.

The database is a dict of dicts:

    {
        "Ranunculus hederaceus (Ranúnculo de hiedra)": {
            "tamaño": 40.0,
            "hábitat": "acuático",
            "provincias": ["León", "Zamora"],
            "adn": "ATG..."            # optional
        },
        ...
    }
"""

from __future__ import annotations

import json
import os
import tempfile
import unicodedata
from pathlib import Path

DEFAULT_DB = "BBDD_plantas.json"

HABITATS = ("acuático", "terrestre")

PROVINCIAS_ES = (
    "Álava", "Albacete", "Alicante", "Almería", "Asturias", "Ávila", "Badajoz", "Barcelona",
    "Burgos", "Cáceres", "Cádiz", "Cantabria", "Castellón", "Ciudad Real", "Córdoba", "La Coruña",
    "Cuenca", "Gerona", "Granada", "Guadalajara", "Guipúzcoa", "Huelva", "Huesca", "Islas Baleares",
    "Jaén", "León", "Lérida", "Lugo", "Madrid", "Málaga", "Murcia", "Navarra", "Orense", "Palencia",
    "Las Palmas", "Pontevedra", "La Rioja", "Salamanca", "Santa Cruz de Tenerife", "Segovia", "Sevilla",
    "Soria", "Tarragona", "Teruel", "Toledo", "Valencia", "Valladolid", "Vizcaya", "Zamora", "Zaragoza",
)


# ── text normalisation ──────────────────────────────────────
def normalize(text: str) -> str:
    """Lower-case and strip accents: 'León ' -> 'leon'."""
    text = unicodedata.normalize("NFKD", text.strip().lower())
    return "".join(c for c in text if not unicodedata.combining(c))


# Co-official / alternative names accepted as input and mapped to the canonical list
PROVINCE_ALIASES = {
    "Girona": "Gerona", "Lleida": "Lérida", "A Coruña": "La Coruña", "Coruña": "La Coruña",
    "Ourense": "Orense", "Gipuzkoa": "Guipúzcoa", "Bizkaia": "Vizcaya", "Araba": "Álava",
    "Illes Balears": "Islas Baleares", "Baleares": "Islas Baleares", "Alacant": "Alicante",
    "Castelló": "Castellón", "València": "Valencia", "Tenerife": "Santa Cruz de Tenerife",
}

_PROV_LOOKUP = {normalize(p): p for p in PROVINCIAS_ES}
_PROV_LOOKUP.update({normalize(a): c for a, c in PROVINCE_ALIASES.items()})


def canonical_province(name: str) -> str | None:
    """Return the official spelling of a province, accepting any case/accents."""
    return _PROV_LOOKUP.get(normalize(name))


def canonical_habitat(name: str) -> str | None:
    n = normalize(name)
    return {"acuatico": "acuático", "terrestre": "terrestre"}.get(n)


def find_plant(db: dict, name: str) -> str | None:
    """Find a plant key ignoring case/accents; also matches only the scientific name."""
    target = normalize(name)
    for key in db:
        if normalize(key) == target or normalize(key.split(" (")[0]) == target:
            return key
    return None


# ── persistence ─────────────────────────────────────────────
def load_db(path: str | os.PathLike = DEFAULT_DB) -> dict:
    """Load the JSON database. Missing or empty file -> empty DB.

    A corrupted file raises ValueError instead of silently discarding data.
    """
    path = Path(path)
    if not path.exists() or path.stat().st_size == 0:
        return {}
    with path.open(encoding="utf-8") as fh:
        try:
            return json.load(fh)
        except json.JSONDecodeError as e:
            raise ValueError(f"{path} is not valid JSON ({e}); refusing to overwrite it") from e


def save_db(db: dict, path: str | os.PathLike = DEFAULT_DB) -> None:
    """Atomic save: write to a temp file and rename, so a crash never corrupts the DB."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(db, fh, indent=4, ensure_ascii=False)
    os.replace(tmp, path)


# ── create / update / delete ────────────────────────────────
def add_plant(db: dict, name: str, size: float, habitat: str, provinces: list[str],
              dna: str | None = None) -> bool:
    """Add or overwrite a plant. Returns True if it already existed.

    Raises ValueError with a clear message for invalid data.
    """
    name = name.strip()
    if not name:
        raise ValueError("El nombre no puede estar vacío.")
    size = float(size)
    if size <= 0:
        raise ValueError("El tamaño debe ser un número positivo.")
    hab = canonical_habitat(habitat)
    if hab is None:
        raise ValueError("El hábitat debe ser 'acuático' o 'terrestre'.")
    if not provinces:
        raise ValueError("Indica al menos una provincia.")
    provs, bad = [], []
    for p in provinces:
        c = canonical_province(p)
        (provs if c else bad).append(c or p)
    if bad:
        raise ValueError("Provincias no válidas: " + ", ".join(bad))

    existed = name in db
    record = {"tamaño": size, "hábitat": hab, "provincias": sorted(set(provs), key=provs.index)}
    if dna:
        from .sequence import clean_dna
        record["adn"] = clean_dna(dna)
    elif existed and "adn" in db[name]:
        record["adn"] = db[name]["adn"]          # keep a previously stored sequence
    db[name] = record
    return existed


def set_dna(db: dict, name: str, dna: str) -> None:
    from .sequence import clean_dna
    key = find_plant(db, name)
    if key is None:
        raise KeyError(name)
    db[key]["adn"] = clean_dna(dna)


def delete_plant(db: dict, name: str) -> str:
    key = find_plant(db, name)
    if key is None:
        raise KeyError(name)
    del db[key]
    return key


# ── searches (all return sorted lists) ──────────────────────
def list_plants(db: dict) -> list[str]:
    return sorted(db, key=normalize)


def search_by_size(db: dict, min_cm: float, max_cm: float) -> list[tuple[str, float]]:
    """Plants with min_cm <= size <= max_cm, sorted by size then name."""
    if min_cm > max_cm:
        min_cm, max_cm = max_cm, min_cm
    hits = [(n, d["tamaño"]) for n, d in db.items() if min_cm <= d["tamaño"] <= max_cm]
    return sorted(hits, key=lambda x: (x[1], normalize(x[0])))


def search_by_habitat(db: dict, habitat: str) -> list[str]:
    hab = canonical_habitat(habitat)
    if hab is None:
        raise ValueError("El hábitat debe ser 'acuático' o 'terrestre'.")
    return sorted((n for n, d in db.items() if d["hábitat"] == hab), key=normalize)


def search_by_province(db: dict, province: str) -> list[str]:
    prov = canonical_province(province)
    if prov is None:
        raise ValueError(f"Provincia no válida: {province}")
    return sorted((n for n, d in db.items() if prov in d["provincias"]), key=normalize)


def search_by_dna(db: dict, fragment: str) -> list[str]:
    """Plants whose stored DNA contains the fragment (case-insensitive)."""
    from .sequence import clean_dna
    frag = clean_dna(fragment)
    return sorted((n for n, d in db.items() if frag in d.get("adn", "")), key=normalize)


def stats(db: dict) -> dict:
    """Quick summary of the collection."""
    sizes = [d["tamaño"] for d in db.values()]
    prov_count: dict[str, int] = {}
    for d in db.values():
        for p in d["provincias"]:
            prov_count[p] = prov_count.get(p, 0) + 1
    return {
        "n_plantas": len(db),
        "acuáticas": sum(d["hábitat"] == "acuático" for d in db.values()),
        "terrestres": sum(d["hábitat"] == "terrestre" for d in db.values()),
        "con_adn": sum("adn" in d for d in db.values()),
        "tamaño_min": min(sizes, default=None),
        "tamaño_max": max(sizes, default=None),
        "tamaño_medio": round(sum(sizes) / len(sizes), 2) if sizes else None,
        "top_provincias": sorted(prov_count.items(), key=lambda kv: (-kv[1], kv[0]))[:5],
    }
