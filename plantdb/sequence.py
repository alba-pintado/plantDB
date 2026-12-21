"""DNA utilities: validation, transcription, translation, amino-acid composition."""

from __future__ import annotations

import re
from collections import Counter

from Bio.Seq import Seq

AA_ORDER = "ACDEFGHIKLMNPQRSTVWY"


def clean_dna(seq: str) -> str:
    """Upper-case, drop whitespace/digits (as in FASTA/GenBank) and validate."""
    s = re.sub(r"[\s\d]", "", seq).upper()
    if not s:
        raise ValueError("La secuencia de ADN está vacía.")
    bad = sorted(set(s) - set("ACGTN"))
    if bad:
        raise ValueError(f"Caracteres no válidos en el ADN: {''.join(bad)} (solo A, C, G, T, N)")
    return s


def gc_content(dna: str) -> float:
    s = clean_dna(dna)
    return round(100 * (s.count("G") + s.count("C")) / len(s), 2)


def transcribe_translate(dna: str, to_stop: bool = False) -> dict:
    """DNA (coding strand) -> mRNA -> protein.

    Trailing bases that do not complete a codon are trimmed (and reported),
    which avoids Biopython's 'partial codon' warning.
    """
    s = clean_dna(dna)
    usable = len(s) - len(s) % 3
    seq = Seq(s[:usable])
    rna = seq.transcribe()
    protein = rna.translate(to_stop=to_stop)
    return {
        "adn": s,
        "arn": str(rna),
        "proteina": str(protein),
        "bases_descartadas": len(s) - usable,
        "gc": gc_content(s),
    }


def aa_frequencies(protein: str, relative: bool = False) -> dict[str, float]:
    """Count amino acids (stops '*' excluded), in the standard alphabetical order."""
    counts = Counter(aa for aa in protein if aa != "*")
    total = sum(counts.values())
    out = {aa: counts.get(aa, 0) for aa in AA_ORDER if counts.get(aa, 0)}
    out.update({aa: n for aa, n in counts.items() if aa not in out})   # X or others
    if relative and total:
        out = {aa: round(100 * n / total, 2) for aa, n in out.items()}
    return out


def plot_aa_histogram(protein: str, title: str, outfile: str | None = None):
    """Bar plot of amino-acid frequencies. Saves to outfile if given, else shows it."""
    import matplotlib

    if outfile:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    freq = aa_frequencies(protein)
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.bar(list(freq), list(freq.values()), color="#EC6C97", edgecolor="#C2185B")
    ax.set_xlabel("Aminoácido")
    ax.set_ylabel("Frecuencia")
    ax.set_title(title, fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    if outfile:
        fig.savefig(outfile, dpi=150)
        plt.close(fig)
    else:
        plt.show()
    return freq
