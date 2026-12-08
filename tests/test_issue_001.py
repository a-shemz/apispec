"""Regression tests for issue #001 (Melittin search)."""

from unittest.mock import MagicMock, patch

from app.models.search_result import Fragment
from app.services.search_service import run_search
from app.services.uniprot_client import ProteinCandidate
from app.utils.constants import CONFIRMED_PROPOLIS_PROTEINS


MELITTIN_SEQUENCE = "GIGAVLKVLTTGLPALISWIKRKRQQ"

DECOYS = [
    ProteinCandidate("Q99999", "Unrelated protein A", "Apis mellifera", 7600.0, "ACDEFGHIKLMNPQRSTVWY", ""),
    ProteinCandidate("Q99998", "Unrelated protein B", "Apis mellifera", 7550.0, "MMMMMMMKKKKKKK", ""),
]


def test_p01501_in_confirmed_list():
    assert "P01501" in CONFIRMED_PROPOLIS_PROTEINS


@patch("app.services.search_service.uniprot_search")
def test_melittin_ranked_first_with_fragments(mock_search):
    mock_search.return_value = [
        ProteinCandidate(
            "P01501",
            "Melittin",
            "Apis mellifera",
            7585.0,
            MELITTIN_SEQUENCE,
            "Bee venom peptide",
        ),
        *DECOYS,
    ]
    fragments = [
        Fragment(57.02, 100),
        Fragment(128.09, 85),
        Fragment(227.16, 70),
        Fragment(326.23, 60),
        Fragment(397.26, 55),
    ]
    result = run_search(
        mass=7585.0,
        tolerance=100.0,
        organism_ids=[7460, 3694],
        do_proteins=True,
        do_compounds=False,
        fragments=fragments,
        input_mode="mass",
    )
    proteins = [r for r in result["results"] if r["type"] == "protein"]
    assert proteins
    top = proteins[0]
    assert top["accession"] == "P01501"
    assert top["fragment_score"] >= 80.0
    assert top["confirmed_in_propolis"] is True
    assert top["confidence"] == "high"
    for protein in proteins:
        assert 7485.0 <= protein["mass_da"] <= 7685.0


@patch("app.services.uniprot_client.requests.get")
def test_uniprot_mass_filter_excludes_out_of_range(mock_get):
    from app.services.uniprot_client import search_by_mass

    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {
        "results": [
            {
                "primaryAccession": "P01501",
                "proteinDescription": {"recommendedName": {"fullName": {"value": "Melittin"}}},
                "organism": {"scientificName": "Apis mellifera"},
                "sequence": {"value": MELITTIN_SEQUENCE, "molWeight": 7585.0},
                "comments": [],
            },
            {
                "primaryAccession": "P00001",
                "proteinDescription": {"recommendedName": {"fullName": {"value": "Too small"}}},
                "organism": {"scientificName": "Apis mellifera"},
                "sequence": {"value": "ACDE", "molWeight": 2460.0},
                "comments": [],
            },
        ]
    }
    mock_get.return_value = mock_response

    results = search_by_mass(7585.0, tolerance=100.0, organism_ids=[7460])
    accessions = [r.accession for r in results]
    assert "P01501" in accessions
    assert "P00001" not in accessions
