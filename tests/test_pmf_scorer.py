"""Tests for PMF scoring."""

from app.models.search_result import Fragment
from app.services.pmf_scorer import (
    peptide_mass,
    score_pmf,
    tryptic_digest,
)
from app.utils.constants import AMINO_ACID_MASSES, WATER_MASS


def test_peptide_mass_glycine():
    assert abs(peptide_mass("G") - (AMINO_ACID_MASSES["G"] + WATER_MASS)) < 0.001


def test_tryptic_digest_simple():
    sequence = "MKVLWAALLVTFLAGCQAKVSHLMMMK"
    peptides = tryptic_digest(sequence, min_length=5)
    assert len(peptides) >= 2


def test_score_pmf_perfect_match():
    sequence = "AGAGAGAKAGAGAGAR"
    theoretical = [peptide_mass(p) for p in tryptic_digest(sequence, min_length=5)]
    assert len(theoretical) >= 2
    peaks = [Fragment(mass=m, intensity=100) for m in theoretical]
    score, matched = score_pmf(sequence, peaks, tolerance=0.5)
    assert matched == len(theoretical)
    assert score == 100.0


def test_score_pmf_no_match():
    peaks = [Fragment(mass=999.9, intensity=100), Fragment(mass=888.8, intensity=100)]
    score, matched = score_pmf("ACDEFGHIK", peaks, tolerance=0.5)
    assert matched == 0
    assert score == 0.0
