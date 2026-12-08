"""Search API routes."""

from flask import Blueprint, current_app, jsonify, request

from app.models.search_result import Fragment
from app.services.search_service import run_search
from app.utils.constants import DEFAULT_MASS_TOLERANCE, DEFAULT_ORGANISMS, SUPPORTED_FORMATS, UNSUPPORTED_FORMATS
from app.utils.validators import validate_mass, validate_tolerance

search_bp = Blueprint("search", __name__)


def _parse_fragments(data: list | None) -> list[Fragment]:
    fragments = []
    if not data:
        return fragments
    for item in data:
        try:
            mass = float(item.get("mass"))
            intensity = float(item.get("intensity", 100.0))
            fragments.append(Fragment(mass=mass, intensity=intensity))
        except (TypeError, ValueError, AttributeError):
            continue
    return fragments


def _parse_organisms(data) -> list[int]:
    if not data:
        return DEFAULT_ORGANISMS
    try:
        return [int(o) for o in data]
    except (TypeError, ValueError):
        return DEFAULT_ORGANISMS


@search_bp.route("/api/formats", methods=["GET"])
def formats():
    return jsonify({
        "supported": SUPPORTED_FORMATS,
        "unsupported": UNSUPPORTED_FORMATS,
    })


@search_bp.route("/api/search/mass", methods=["POST"])
def search_mass():
    data = request.get_json(silent=True) or {}
    mass = data.get("mass")
    tolerance = data.get("tolerance", DEFAULT_MASS_TOLERANCE)
    organisms = _parse_organisms(data.get("organisms"))
    search_proteins = data.get("search_proteins", True)
    search_compounds = data.get("search_compounds", True)
    fragments = _parse_fragments(data.get("fragments"))

    if mass is None and len(fragments) >= 2:
        mass = max(f.mass for f in fragments)
    elif mass is None:
        return jsonify({"error": "Mass is required.", "results": [], "total": 0}), 400

    ok, err = validate_mass(mass)
    if not ok:
        return jsonify({"error": err, "results": [], "total": 0}), 400
    ok, err = validate_tolerance(tolerance)
    if not ok:
        return jsonify({"error": err, "results": [], "total": 0}), 400

    result = run_search(
        mass=float(mass),
        tolerance=float(tolerance),
        organism_ids=organisms,
        do_proteins=search_proteins,
        do_compounds=search_compounds,
        fragments=fragments or None,
        input_mode=data.get("input_mode", "mass"),
    )
    if "error" not in result or result.get("results"):
        current_app.config["LAST_SEARCH_RESULTS"] = result.get("results", [])
        current_app.config["LAST_SEARCH_QUERY"] = result.get("query", {})
    status = 400 if result.get("error") and not result.get("results") else 200
    return jsonify(result), status


@search_bp.route("/api/search/spectrum", methods=["POST"])
def search_spectrum():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded.", "results": [], "total": 0}), 400

    uploaded = request.files["file"]
    if not uploaded.filename:
        return jsonify({"error": "No file selected.", "results": [], "total": 0}), 400

    tolerance = request.form.get("tolerance", DEFAULT_MASS_TOLERANCE)
    organisms = _parse_organisms(request.form.getlist("organisms"))
    search_proteins = request.form.get("search_proteins", "true").lower() == "true"
    search_compounds = request.form.get("search_compounds", "true").lower() == "true"

    ok, err = validate_tolerance(tolerance)
    if not ok:
        return jsonify({"error": err, "results": [], "total": 0}), 400

    manual_mass = request.form.get("mass")
    mass = float(manual_mass) if manual_mass else None
    fragments_raw = request.form.get("fragments")
    fragments = None
    if fragments_raw:
        import json
        try:
            fragments = _parse_fragments(json.loads(fragments_raw))
        except json.JSONDecodeError:
            pass

    file_bytes = uploaded.read()
    result = run_search(
        mass=mass,
        tolerance=float(tolerance),
        organism_ids=organisms,
        do_proteins=search_proteins,
        do_compounds=search_compounds,
        fragments=fragments,
        file_bytes=file_bytes,
        filename=uploaded.filename,
        input_mode=request.form.get("input_mode", "spectrum"),
    )
    if "error" not in result or result.get("results"):
        current_app.config["LAST_SEARCH_RESULTS"] = result.get("results", [])
        current_app.config["LAST_SEARCH_QUERY"] = result.get("query", {})
    status = 400 if result.get("error") and not result.get("results") else 200
    return jsonify(result), status
