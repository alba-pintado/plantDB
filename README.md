# 🌿 plantDB

<p align="center"><img src="docs/banner.png" alt="Project banner" width="100%"></p>

[![CI](https://github.com/alba-pintado/plantDB/actions/workflows/ci.yml/badge.svg)](https://github.com/alba-pintado/plantDB/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%2B-3776AB.svg?logo=python&logoColor=white)](pyproject.toml)
[![Biopython](https://img.shields.io/badge/Biopython-Seq-EC6C97.svg)](https://biopython.org)
[![tests](https://img.shields.io/badge/tests-30%20passing-2A9D8F.svg)](tests/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**A small database for a botanical lab's plant collection**, built from scratch in Python: store species with their size, habitat and the Spanish provinces where they grow, search them in several ways and analyse each species' DNA (transcription, translation, GC content and amino-acid composition).

> 🇪🇸 *Práctica final de **Programación en Python** del Máster en Bioinformática Aplicada a Medicina Personalizada y Salud (ISCIII), calificada con **10/10**, refactorizada y ampliada como proyecto de portfolio.*

<p align="center">
  <img src="docs/overview.svg" alt="plantDB overview" width="100%">
</p>

---

## Quick start

```bash
git clone https://github.com/alba-pintado/plantDB.git
cd plantDB
pip install -e .                    # or: conda env create -f environment.yml

plantdb --db data/BBDD_plantas.json         # interactive menu
```

```
🌿 plantDB · Menú principal

 1. Introducir / actualizar una especie
 2. Listar todas las especies
 3. Mostrar datos de una especie
 4. Buscar por tamaño
 5. Buscar por hábitat
 6. Buscar por provincia
 7. Añadir secuencia de ADN a una especie
 8. Buscar especies por fragmento de ADN
 9. Transcribir y traducir el ADN de una especie (+ histograma de aminoácidos)
10. Estadísticas de la colección
11. Eliminar una especie
 0. Salir
```

### One-shot commands

```bash
plantdb --db data/BBDD_plantas.json list
plantdb --db data/BBDD_plantas.json show "nymphaea alba"          # case/accent-insensitive
plantdb --db data/BBDD_plantas.json search --size 100 300
plantdb --db data/BBDD_plantas.json search --habitat acuatico
plantdb --db data/BBDD_plantas.json search --province leon
plantdb --db data/BBDD_plantas.json search --dna ATGGC
plantdb --db data/BBDD_plantas.json translate "Nymphaea alba" --hist aa.png
plantdb --db data/BBDD_plantas.json stats
```

```
$ plantdb --db data/BBDD_plantas.json stats
Especies: 29  (acuáticas 14 · terrestres 15)
Con secuencia de ADN: 0
Tamaño: min 6.0 · medio 914.69 · max 4000.0 cm
Provincias con más especies: Huelva (5), Córdoba (4), Sevilla (4), Cáceres (3), Madrid (3)
```

### As a library

```python
from plantdb import core, sequence

db = core.load_db("data/BBDD_plantas.json")
core.search_by_province(db, "Huelva")
core.set_dna(db, "Nymphaea alba", open("docs/example_dna.txt").read())
r = sequence.transcribe_translate(db["Nymphaea alba (Nenúfar blanco)"]["adn"])
r["proteina"], r["gc"]
sequence.plot_aa_histogram(r["proteina"], "Nymphaea alba", outfile="aa.png")
```

<p align="center"><img src="docs/aa_histogram_example.png" width="620" alt="amino-acid histogram"><br>
<sub>Amino-acid histogram of the example sequence in <code>docs/example_dna.txt</code> (a synthetic ORF used for demos and tests).</sub></p>

---

## Data model

The database is a **dictionary of dictionaries** stored as UTF-8 JSON (`data/BBDD_plantas.json`, 29 Iberian species: 14 aquatic and 15 terrestrial):

```json
{
    "Nymphaea alba (Nenúfar blanco)": {
        "tamaño": 150.0,
        "hábitat": "acuático",
        "provincias": ["Sevilla", "Huelva"],
        "adn": "ATG…"
    }
}
```

| Field | Rule |
|---|---|
| key | `Scientific name (Common name)`; lookups also work with the scientific name alone |
| `tamaño` | size in cm, `> 0` |
| `hábitat` | `acuático` or `terrestre` |
| `provincias` | one or more of the 50 Spanish provinces; co-official names are accepted (`Girona` → `Gerona`) |
| `adn` | optional; A/C/G/T/N only. Spaces and digits are stripped, so a GenBank `ORIGIN` block can be pasted as-is |

---

## Project layout

```
plantdb/
├── core.py        storage, validation and searches (pure functions, no input/print)
├── sequence.py    DNA cleaning, transcription/translation (Biopython), GC, amino-acid histogram
└── cli.py         interactive menu + argparse sub-commands
tests/             30 pytest tests (core, sequence and an end-to-end menu simulation)
data/              the original collection (29 species)
docs/original/     the notebook as submitted for the course
```

## From course project to v2

| v1 · course submission | v2 · this repo |
|---|---|
| Single notebook, one long cell | Installable package with a `plantdb` command |
| Extra exercise (DNA) in a **separate list** | DNA stored **in the same database** |
| `KeyError` in DNA search (`"nombre científico"` vs `"nombre"`) | Fixed and covered by tests |
| Exact spelling required (`León`) | Case- and accent-insensitive input |
| Changes saved only on exit (option 0) | **Autosave** with atomic writes; a corrupted file is never overwritten |
| — | Delete species, statistics, GC content, partial-codon handling, CLI commands, CI |

See [CHANGELOG.md](CHANGELOG.md).

## Development

```bash
pip install -e ".[dev]"
pytest -v
ruff check .
```

---
*Author: **Alba Pintado Rodrigo** · MSc Bioinformatics & Data Science in Precision Medicine (ISCIII)*
