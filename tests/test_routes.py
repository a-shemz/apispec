"""Tests for Flask routes."""

import json

import pytest

from app import create_app


@pytest.fixture
def client():
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_formats_endpoint(client):
    response = client.get("/api/formats")
    assert response.status_code == 200
    data = response.get_json()
    assert ".mgf" in data["supported"]
    assert ".t2d" in data["unsupported"]


def test_search_mass_compound(client):
    response = client.post(
        "/api/search/mass",
        json={
            "mass": 180.042259,
            "tolerance": 0.5,
            "search_proteins": False,
            "search_compounds": True,
        },
        content_type="application/json",
    )
    assert response.status_code == 200
    data = response.get_json()
    assert data["total"] >= 1
    assert any(r["type"] == "compound" for r in data["results"])


def test_search_mass_invalid(client):
    response = client.post(
        "/api/search/mass",
        json={"mass": "invalid"},
        content_type="application/json",
    )
    assert response.status_code == 400


def test_export_csv(client):
    results = [{
        "rank": 1,
        "name": "Caffeic acid",
        "type": "compound",
        "organism": "",
        "mass_da": 180.04,
        "fragment_score": 99.0,
        "confirmed_in_propolis": True,
        "database": "Local",
        "accession": "C9H8O4",
        "function": "test",
        "confidence": "high",
        "matched_peptides": 0,
    }]
    response = client.post(
        "/api/export/csv",
        json={"results": results, "query": {"mass": 180.04}},
        content_type="application/json",
    )
    assert response.status_code == 200
    assert "Caffeic acid" in response.get_data(as_text=True)
