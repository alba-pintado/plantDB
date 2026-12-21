import pytest

from plantdb.sequence import aa_frequencies, clean_dna, gc_content, plot_aa_histogram, transcribe_translate


def test_clean_dna_accepts_fasta_like_input():
    assert clean_dna("atg gct\n  1 taa") == "ATGGCTTAA"


def test_clean_dna_rejects_invalid():
    with pytest.raises(ValueError, match="no válidos"):
        clean_dna("ATGXQ")
    with pytest.raises(ValueError):
        clean_dna("   ")


def test_transcribe_translate():
    r = transcribe_translate("ATGGCTTGGTAA")
    assert r["arn"] == "AUGGCUUGGUAA"
    assert r["proteina"] == "MAW*"
    assert r["bases_descartadas"] == 0


def test_partial_codon_is_trimmed():
    r = transcribe_translate("ATGGCTTG")      # 8 bases
    assert r["proteina"] == "MA" and r["bases_descartadas"] == 2


def test_tyrosine_codon():
    # the course codon table had UAU -> T; it is Tyr (Y)
    assert transcribe_translate("TAT")["proteina"] == "Y"


def test_gc():
    assert gc_content("GGCC") == 100.0 and gc_content("ATGC") == 50.0


def test_aa_frequencies():
    assert aa_frequencies("MAAW*") == {"A": 2, "M": 1, "W": 1}
    assert aa_frequencies("MAAW", relative=True)["A"] == 50.0


def test_histogram_file(tmp_path):
    out = tmp_path / "h.png"
    plot_aa_histogram("MAAW", "test", outfile=str(out))
    assert out.stat().st_size > 1000
