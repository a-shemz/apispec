"""Tests for metabolite and reference data."""

from app.services.metabolite_client import search_by_mass
from app.utils.reference_loader import is_confirmed_in_propolis


def test_caffeic_acid_mass():
    hits = search_by_mass(180.042259, tolerance=0.01)
    assert any("Caffeic acid" in h.name for h in hits)


def test_confirmed_propolis_accession():
    assert is_confirmed_in_propolis("P17722", "Defensin-1")


def test_confirmed_by_name_keyword():
    assert is_confirmed_in_propolis("UNKNOWN123", "Beta-1,3-glucanase")
