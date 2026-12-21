"""plantDB command line: interactive menu (default) and one-shot sub-commands.

    plantdb                          # interactive menu
    plantdb list
    plantdb show "Nymphaea alba"
    plantdb search --size 10 50
    plantdb search --habitat acuático
    plantdb search --province leon
    plantdb search --dna ATGGC
    plantdb translate "Nymphaea alba" [--hist hist.png]
    plantdb stats
"""

from __future__ import annotations

import argparse
import sys

from . import __version__, core
from .sequence import plot_aa_histogram, transcribe_translate

MENU = """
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
"""


def _enumerate(names, empty_msg):
    if not names:
        print(empty_msg)
        return
    for i, n in enumerate(names, start=1):
        print(f"{i}. {n}")


def show_plant(db, name):
    key = core.find_plant(db, name)
    if key is None:
        print(f"No existe la planta '{name}' en la BBDD.")
        return
    d = db[key]
    print(f"Nombre:     {key}")
    print(f"Tamaño:     {d['tamaño']} cm")
    print(f"Hábitat:    {d['hábitat']}")
    print(f"Provincias: {', '.join(d['provincias'])}")
    if "adn" in d:
        s = d["adn"]
        print(f"ADN:        {s[:60]}{'…' if len(s) > 60 else ''} ({len(s)} pb)")


def translate_plant(db, name, hist=None):
    key = core.find_plant(db, name)
    if key is None:
        print(f"No existe la planta '{name}' en la BBDD.")
        return
    if "adn" not in db[key]:
        print(f"'{key}' no tiene secuencia de ADN. Añádela con la opción 7.")
        return
    r = transcribe_translate(db[key]["adn"])
    print(f"ADN:      {r['adn']}")
    print(f"ARN:      {r['arn']}")
    print(f"Proteína: {r['proteina']}")
    print(f"GC:       {r['gc']} %")
    if r["bases_descartadas"]:
        print(f"(Se descartaron {r['bases_descartadas']} bases finales que no completan un codón)")
    if hist is not None:
        plot_aa_histogram(r["proteina"], f"Aminoácidos en {key}", outfile=hist or None)
        if hist:
            print(f"Histograma guardado en {hist}")


def print_stats(db):
    s = core.stats(db)
    print(f"Especies: {s['n_plantas']}  (acuáticas {s['acuáticas']} · terrestres {s['terrestres']})")
    print(f"Con secuencia de ADN: {s['con_adn']}")
    if s["n_plantas"]:
        print(f"Tamaño: min {s['tamaño_min']} · medio {s['tamaño_medio']} · max {s['tamaño_max']} cm")
        print("Provincias con más especies: " + ", ".join(f"{p} ({n})" for p, n in s["top_provincias"]))


# ── interactive menu ────────────────────────────────────────
def _ask_float(prompt):
    while True:
        try:
            return float(input(prompt).replace(",", "."))
        except ValueError:
            print("Debes introducir un número válido.")


def interactive(db_path):
    try:
        db = core.load_db(db_path)
    except ValueError as e:
        sys.exit(f"Error: {e}")
    print(f"BBDD cargada: {db_path} ({len(db)} especies). Los cambios se guardan automáticamente.")

    def save():
        core.save_db(db, db_path)

    while True:
        print(MENU)
        op = input("Elija una opción (0-11): ").strip()
        print()
        try:
            if op == "1":
                name = input("Nombre (Nombre científico (Nombre común)): ")
                size = _ask_float("Tamaño en cm: ")
                hab = input("Hábitat (acuático/terrestre): ")
                provs = input("Provincias separadas por comas: ").split(",")
                dna = input("Secuencia de ADN (opcional, Enter para omitir): ").strip() or None
                existed = core.add_plant(db, name, size, hab, [p for p in provs if p.strip()], dna)
                save()
                print(f"'{name.strip()}' {'actualizada' if existed else 'añadida'} correctamente.")
            elif op == "2":
                _enumerate(core.list_plants(db), "No hay plantas en la BBDD.")
            elif op == "3":
                show_plant(db, input("Nombre de la planta: "))
            elif op == "4":
                lo, hi = _ask_float("Tamaño mínimo (cm): "), _ask_float("Tamaño máximo (cm): ")
                hits = core.search_by_size(db, lo, hi)
                _enumerate([f"{n} - {t} cm" for n, t in hits], "No se encontraron plantas en ese rango.")
            elif op == "5":
                _enumerate(core.search_by_habitat(db, input("Hábitat (acuático/terrestre): ")),
                           "No se encontraron plantas de ese hábitat.")
            elif op == "6":
                _enumerate(core.search_by_province(db, input("Provincia: ")),
                           "No se encontraron plantas para esa provincia.")
            elif op == "7":
                core.set_dna(db, input("Nombre de la planta: "), input("Secuencia de ADN: "))
                save()
                print("Secuencia guardada.")
            elif op == "8":
                _enumerate(core.search_by_dna(db, input("Fragmento de ADN: ")),
                           "Ninguna planta contiene ese fragmento.")
            elif op == "9":
                name = input("Nombre de la planta: ")
                want = input("¿Mostrar histograma de aminoácidos? (s/n): ").strip().lower() == "s"
                translate_plant(db, name, hist="" if want else None)
            elif op == "10":
                print_stats(db)
            elif op == "11":
                name = input("Nombre de la planta a eliminar: ")
                if input(f"¿Seguro que quieres eliminar '{name}'? (s/n): ").strip().lower() == "s":
                    print(f"Eliminada: {core.delete_plant(db, name)}")
                    save()
            elif op == "0":
                save()
                print("BBDD guardada. Gracias por su aportación. ¡Hasta luego! 🌱")
                return
            else:
                print("Opción no válida.")
        except (ValueError, KeyError) as e:
            print(f"⚠️  {e if not isinstance(e, KeyError) else 'No existe la planta ' + str(e)}")


# ── one-shot commands ───────────────────────────────────────
def build_parser():
    p = argparse.ArgumentParser(prog="plantdb", description="Base de datos de plantas con análisis de secuencias")
    p.add_argument("--db", default=core.DEFAULT_DB, help="fichero JSON de la BBDD (por defecto: %(default)s)")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("list", help="listar especies")
    s = sub.add_parser("show", help="mostrar una especie"); s.add_argument("name")
    s = sub.add_parser("search", help="buscar especies")
    g = s.add_mutually_exclusive_group(required=True)
    g.add_argument("--size", nargs=2, type=float, metavar=("MIN", "MAX"))
    g.add_argument("--habitat")
    g.add_argument("--province")
    g.add_argument("--dna")
    s = sub.add_parser("translate", help="transcribir y traducir el ADN de una especie")
    s.add_argument("name"); s.add_argument("--hist", metavar="PNG", help="guardar histograma de aminoácidos")
    sub.add_parser("stats", help="estadísticas de la colección")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.cmd is None:
        return interactive(args.db)
    try:
        db = core.load_db(args.db)
        if args.cmd == "list":
            _enumerate(core.list_plants(db), "No hay plantas en la BBDD.")
        elif args.cmd == "show":
            show_plant(db, args.name)
        elif args.cmd == "search":
            if args.size:
                hits = [f"{n} - {t} cm" for n, t in core.search_by_size(db, *args.size)]
            elif args.habitat:
                hits = core.search_by_habitat(db, args.habitat)
            elif args.province:
                hits = core.search_by_province(db, args.province)
            else:
                hits = core.search_by_dna(db, args.dna)
            _enumerate(hits, "Sin resultados.")
        elif args.cmd == "translate":
            translate_plant(db, args.name, hist=args.hist)
        elif args.cmd == "stats":
            print_stats(db)
    except ValueError as e:
        sys.exit(f"Error: {e}")


if __name__ == "__main__":
    main()
