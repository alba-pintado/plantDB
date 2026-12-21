# Changelog

## v2.0.0 — Portfolio version
- Refactored into a Python package (`plantdb/`): pure logic (`core.py`, `sequence.py`) separated from the interface (`cli.py`).
- **DNA features integrated into the same database** (in v1, the extra exercise used a separate list).
- Fixed `KeyError` in the DNA search (plants were stored as `"nombre científico"` but read as `"nombre"`).
- Input is case- and accent-insensitive (`leon` → `León`), and co-official province names are accepted (`Girona` → `Gerona`).
- Fixed a data inconsistency in the original DB (`Girona` was not in the official list used by the validator).
- **Autosave** after each change plus atomic writes. A corrupted JSON is never overwritten.
- New: delete species, collection statistics, GC content, and one-shot commands (`plantdb search --province leon`).
- Partial codons are trimmed before translation; histogram can be saved to a PNG.
- 30 tests (pytest) + GitHub Actions CI on Python 3.9 and 3.12.

## v1.0.0 — Course submission (Programación en Python, ISCIII, 2025/26) · grade 10/10
- Original Jupyter notebook kept in [`docs/original/`](docs/original/practica_final_original.ipynb).
