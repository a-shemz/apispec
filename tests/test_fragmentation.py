"""Tests for fragmentation scoring."""

from app.models.search_result import Fragment
from app.services.fragmentation import _ion_masses, score_fragments


def test_score_fragments_with_observed_ions():
    sequence = "PEPTIDEK"
    ions = _ion_masses(sequence)
    observed = [Fragment(mass=m, intensity=100) for m in ions[:5]]
    score, matched = score_fragments(sequence, observed, tolerance_da=0.5)
    assert matched >= 3
    assert score > 50


def test_melittin_fragment_scoring():
    sequence = "GIGAVLKVLTTGLPALISWIKRKRQQ"
    fragments = [
        Fragment(mass=57.02, intensity=100),
        Fragment(mass=128.09, intensity=85),
        Fragment(mass=227.16, intensity=70),
        Fragment(mass=326.23, intensity=60),
        Fragment(mass=397.26, intensity=55),
    ]
    score, matched = score_fragments(sequence, fragments, tolerance_da=0.5)
    assert matched >= 4
    assert score >= 80.0
