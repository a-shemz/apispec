"""Export API routes."""

from flask import Blueprint, Response, current_app, jsonify, request

from app.models.search_result import SearchResult
from app.services.report_generator import csv_filename, generate_csv

export_bp = Blueprint("export", __name__)


@export_bp.route("/api/export/csv", methods=["POST"])
def export_csv():
    data = request.get_json(silent=True) or {}
    results_data = data.get("results") or current_app.config.get("LAST_SEARCH_RESULTS")
    query = data.get("query") or current_app.config.get("LAST_SEARCH_QUERY") or {}

    if not results_data:
        return jsonify({"error": "No search results to export."}), 400

    results = [
        SearchResult(
            rank=r.get("rank", 0),
            name=r.get("name", ""),
            type=r.get("type", ""),
            organism=r.get("organism", ""),
            mass_da=float(r.get("mass_da", 0)),
            fragment_score=float(r.get("fragment_score", 0)),
            confirmed_in_propolis=bool(r.get("confirmed_in_propolis")),
            database=r.get("database", ""),
            accession=r.get("accession", ""),
            function=r.get("function", ""),
            confidence=r.get("confidence", "low"),
            matched_peptides=int(r.get("matched_peptides", 0)),
        )
        for r in results_data
    ]

    csv_content = generate_csv(results, query)
    filename = csv_filename(query)
    return Response(
        csv_content,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
