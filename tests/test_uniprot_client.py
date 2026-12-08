"""Tests for UniProt client (mocked)."""

from unittest.mock import MagicMock, patch

from app.services.uniprot_client import search_by_mass


MOCK_RESPONSE = {
    "results": [
        {
            "primaryAccession": "P17722",
            "proteinDescription": {
                "recommendedName": {
                    "fullName": {"value": "Defensin-1"},
                }
            },
            "organism": {"scientificName": "Apis mellifera", "taxonId": 7460},
            "sequence": {"value": "MNLKDLKGAAKTVAAELLRKCK", "molWeight": 14382.3},
            "comments": [
                {
                    "commentType": "FUNCTION",
                    "texts": [{"value": "Antibacterial protein"}],
                }
            ],
        }
    ]
}


@patch("app.services.uniprot_client.requests.get")
def test_search_by_mass(mock_get):
    mock_response = MagicMock()
    mock_response.json.return_value = MOCK_RESPONSE
    mock_response.raise_for_status = MagicMock()
    mock_get.return_value = mock_response

    results = search_by_mass(14383.5, tolerance=5000.0, organism_ids=[7460])
    assert len(results) == 1
    assert results[0].accession == "P17722"
    assert results[0].name == "Defensin-1"
    query = mock_get.call_args.kwargs.get("params", mock_get.call_args[1].get("params", {}))["query"]
    assert "7460" in query
