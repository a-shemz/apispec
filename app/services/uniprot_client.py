"""UniProt REST API client."""

import logging
import time
from dataclasses import dataclass

import requests

from app.utils.constants import UNIPROT_MAX_RESULTS, UNIPROT_SEARCH_URL

logger = logging.getLogger(__name__)

UNIPROT_ENTRY_URL = "https://rest.uniprot.org/uniprotkb"


@dataclass
class ProteinCandidate:
    accession: str
    name: str
    organism: str
    mass: float
    sequence: str
    function: str


def _organism_query(organism_ids: list[int]) -> str:
    parts = [f"organism_id:{oid}" for oid in organism_ids]
    return "(" + " OR ".join(parts) + ")"


def _fetch_sequence(accession: str) -> tuple[str, float | None]:
    try:
        response = requests.get(f"{UNIPROT_ENTRY_URL}/{accession}.json", timeout=20)
        response.raise_for_status()
        data = response.json()
        seq_data = data.get("sequence", {})
        sequence = seq_data.get("value", "")
        mass_val = seq_data.get("molWeight")
        return sequence, float(mass_val) if mass_val is not None else None
    except requests.RequestException as exc:
        logger.warning("Failed to fetch sequence for %s: %s", accession, exc)
        return "", None


def search_by_mass(
    mass: float,
    tolerance: float = 50.0,
    organism_ids: list[int] | None = None,
    reviewed_only: bool = False,
) -> list[ProteinCandidate]:
    organism_ids = organism_ids or [7460, 3694]
    low = mass - tolerance
    high = mass + tolerance
    query_parts = [f"mass:[{low:.1f} TO {high:.1f}]", _organism_query(organism_ids)]
    if reviewed_only:
        query_parts.append("reviewed:true")
    query = " AND ".join(query_parts)
    logger.debug("UniProt query: %s", query)

    params = {
        "query": query,
        "format": "json",
        "size": UNIPROT_MAX_RESULTS,
        "fields": "accession,protein_name,organism_name,sequence,cc_function",
    }

    for attempt in range(2):
        try:
            response = requests.get(UNIPROT_SEARCH_URL, params=params, timeout=30)
            response.raise_for_status()
            break
        except requests.RequestException:
            if attempt == 1:
                raise
            time.sleep(1)
    else:
        return []

    results = []
    for entry in response.json().get("results", []):
        accession = entry.get("primaryAccession", "")
        names = entry.get("proteinDescription", {}).get("recommendedName", {})
        full_name = names.get("fullName", {}).get("value", "")
        if not full_name:
            submitted = entry.get("proteinDescription", {}).get("submissionNames", [])
            if submitted:
                full_name = submitted[0].get("fullName", {}).get("value", accession)
            else:
                full_name = accession

        organism = ""
        org_data = entry.get("organism", {})
        if org_data:
            organism = org_data.get("scientificName", "")

        seq_data = entry.get("sequence", {})
        sequence = seq_data.get("value", "") if seq_data else ""
        mass_val = seq_data.get("molWeight") if seq_data else None

        if not sequence:
            sequence, fetched_mass = _fetch_sequence(accession)
            if fetched_mass is not None and mass_val is None:
                mass_val = fetched_mass
            if not sequence:
                logger.warning("No sequence returned for %s (%s)", accession, full_name)

        if mass_val is None:
            mass_val = mass

        function = ""
        for comment in entry.get("comments", []) or []:
            if comment.get("commentType") == "FUNCTION":
                texts = comment.get("texts", [])
                if texts:
                    function = texts[0].get("value", "")
                    break

        candidate_mass = float(mass_val)
        if abs(candidate_mass - mass) > tolerance:
            logger.debug(
                "Excluding %s (mass %.1f Da) outside tolerance window",
                accession,
                candidate_mass,
            )
            continue

        results.append(
            ProteinCandidate(
                accession=accession,
                name=full_name,
                organism=organism,
                mass=candidate_mass,
                sequence=sequence,
                function=function,
            )
        )

    return results
