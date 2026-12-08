"""Orchestrates protein and compound search workflows."""

import logging
import time

from app.models.search_result import Fragment, SearchResult
from app.services import gnps_client, metabolite_client
from app.services.file_parser import ParseError, UnsupportedFormatError, parse_spectrum_file
from app.services.fragmentation import msms_confidence, score_fragments
from app.services.pmf_scorer import pmf_confidence, score_pmf
from app.services.uniprot_client import ProteinCandidate, search_by_mass as uniprot_search
from app.utils.constants import SMALL_MOLECULE_THRESHOLD
from app.utils.reference_loader import is_confirmed_in_propolis

logger = logging.getLogger(__name__)


def _mass_only_confidence(score: float) -> str:
    if score >= 70:
        return "medium"
    return "low"


def _rank_results(results: list[SearchResult]) -> list[SearchResult]:
    results.sort(key=lambda r: (r.fragment_score, r.confirmed_in_propolis), reverse=True)
    for i, result in enumerate(results, start=1):
        result.rank = i
    return results


def _protein_to_result(
    candidate: ProteinCandidate,
    score: float,
    matched: int,
    confidence: str,
    mode: str,
    sequence_missing: bool = False,
) -> SearchResult:
    confirmed = is_confirmed_in_propolis(candidate.accession, candidate.name)
    extra = {"search_mode": mode}
    if sequence_missing:
        extra["warning"] = "Sequence unavailable — fragment scoring could not be computed."
    return SearchResult(
        rank=0,
        name=candidate.name,
        type="protein",
        organism=candidate.organism,
        mass_da=candidate.mass,
        fragment_score=score,
        confirmed_in_propolis=confirmed,
        database="UniProt",
        accession=candidate.accession,
        function=candidate.function,
        confidence=confidence,
        matched_peptides=matched,
        extra=extra,
    )


def _score_protein_candidate(
    candidate: ProteinCandidate,
    mass: float,
    tolerance: float,
    fragments: list[Fragment] | None,
    scoring_mode: str,
) -> SearchResult:
    sequence_missing = not candidate.sequence

    if sequence_missing and fragments:
        return _protein_to_result(
            candidate, 0.0, 0, "low", scoring_mode, sequence_missing=True
        )

    if fragments and scoring_mode == "pmf":
        score, matched = score_pmf(candidate.sequence, fragments)
        confidence = pmf_confidence(matched, score)
    elif fragments:
        score, matched = score_fragments(
            candidate.sequence,
            fragments,
            parent_mass=mass,
        )
        confidence = msms_confidence(matched, score)
    elif candidate.sequence:
        mass_delta = abs(candidate.mass - mass)
        score = max(0.0, 100.0 - (mass_delta / max(tolerance, 1.0)) * 50.0)
        matched = 0
        confidence = _mass_only_confidence(score)
    else:
        score = max(0.0, 100.0 - abs(candidate.mass - mass))
        matched = 0
        confidence = _mass_only_confidence(score)

    return _protein_to_result(
        candidate, score, matched, confidence, scoring_mode, sequence_missing=sequence_missing
    )


def _find_proteins(
    mass: float,
    tolerance: float,
    organism_ids: list[int],
    fragments: list[Fragment] | None = None,
    scoring_mode: str = "mass",
) -> tuple[list[SearchResult], str | None]:
    warning = None
    if scoring_mode == "mass" and not fragments:
        warning = (
            "Single mass search returns many possible matches. "
            "Add a peak list or upload a spectrum for higher confidence."
        )

    try:
        candidates = uniprot_search(mass, tolerance, organism_ids)
    except Exception as exc:
        logger.exception("UniProt search failed")
        return [], "UniProt is taking too long to respond. Please try again."

    if not candidates:
        return [], warning

    results = [
        _score_protein_candidate(candidate, mass, tolerance, fragments, scoring_mode)
        for candidate in candidates
    ]

    return _rank_results(results), warning


def _find_compounds(mass: float, tolerance: float = 0.5) -> list[SearchResult]:
    results = []
    seen = set()

    for compound in metabolite_client.search_by_mass(mass, tolerance):
        key = compound.name.lower()
        if key in seen:
            continue
        seen.add(key)
        results.append(
            SearchResult(
                rank=0,
                name=compound.name,
                type="compound",
                organism="",
                mass_da=compound.mass,
                fragment_score=100.0 - abs(compound.mass - mass) * 10,
                confirmed_in_propolis=True,
                database=compound.database,
                accession=compound.formula,
                function=compound.description,
                confidence="high" if abs(compound.mass - mass) <= 0.05 else "medium",
                extra={"class": compound.compound_class},
            )
        )

    if mass < SMALL_MOLECULE_THRESHOLD:
        for compound in gnps_client.search_by_mass(mass, tolerance):
            key = compound.name.lower()
            if key in seen:
                continue
            seen.add(key)
            results.append(
                SearchResult(
                    rank=0,
                    name=compound.name,
                    type="compound",
                    organism="",
                    mass_da=compound.mass,
                    fragment_score=90.0 - abs(compound.mass - mass) * 5,
                    confirmed_in_propolis=False,
                    database=compound.database,
                    accession=compound.formula or compound.name,
                    function=compound.description,
                    confidence="medium",
                    extra={"class": compound.compound_class},
                )
            )

    return _rank_results(results)


def _resolve_scoring_mode(
    input_mode: str,
    fragments: list[Fragment] | None,
    has_spectrum_file: bool,
) -> str:
    if has_spectrum_file:
        return "msms"
    if input_mode == "pmf" and fragments:
        return "pmf"
    if fragments:
        return "msms"
    return "mass"


def run_search(
    mass: float | None,
    tolerance: float,
    organism_ids: list[int],
    do_proteins: bool,
    do_compounds: bool,
    fragments: list[Fragment] | None = None,
    file_bytes: bytes | None = None,
    filename: str | None = None,
    input_mode: str = "mass",
) -> dict:
    start = time.time()
    warnings = []
    query = {
        "mass": mass,
        "tolerance": tolerance,
        "organisms": organism_ids,
        "search_proteins": do_proteins,
        "search_compounds": do_compounds,
        "filename": filename,
        "input_mode": input_mode,
    }

    has_spectrum_file = bool(file_bytes and filename)

    if has_spectrum_file:
        try:
            spectrum = parse_spectrum_file(filename, file_bytes)
        except UnsupportedFormatError as e:
            return {
                "error": str(e),
                "query": query,
                "results": [],
                "total": 0,
            }
        except ParseError as e:
            return {
                "error": f"Could not parse this file. {e}",
                "query": query,
                "results": [],
                "total": 0,
            }
        mass = spectrum.parent_mass
        fragments = spectrum.fragments
        query["mass"] = mass
        query["format_detected"] = spectrum.format_detected

    scoring_mode = _resolve_scoring_mode(input_mode, fragments, has_spectrum_file)

    if input_mode == "pmf" and fragments and len(fragments) >= 2 and mass is None:
        mass = max(f.mass for f in fragments)
        query["mass"] = mass

    if mass is None:
        return {
            "error": "Mass is required.",
            "query": query,
            "results": [],
            "total": 0,
        }

    all_results: list[SearchResult] = []

    if do_proteins:
        protein_results, protein_warning = _find_proteins(
            mass, tolerance, organism_ids, fragments, scoring_mode
        )
        if protein_warning:
            warnings.append(protein_warning)
        all_results.extend(protein_results)

    if do_compounds:
        compound_tol = min(tolerance, 0.5) if tolerance > 1 else tolerance
        all_results.extend(_find_compounds(mass, compound_tol))

    protein_results = [r for r in all_results if r.type == "protein"]
    compound_results = [r for r in all_results if r.type == "compound"]
    all_results = _rank_results(protein_results) + _rank_results(compound_results)
    elapsed_ms = int((time.time() - start) * 1000)

    response = {
        "query": query,
        "results": [r.to_dict() for r in all_results],
        "total": len(all_results),
        "search_time_ms": elapsed_ms,
        "mode": scoring_mode,
    }
    if warnings:
        response["warnings"] = warnings
    if not all_results:
        response["message"] = (
            "No matches found. Try widening the tolerance or checking the mass value."
        )
    return response
