"""MS/MS b/y ion fragmentation scoring."""

import logging

from app.models.search_result import Fragment
from app.services.pmf_scorer import tryptic_digest
from app.utils.constants import (
    AMINO_ACID_MASSES,
    DEFAULT_FRAGMENT_TOLERANCE,
    IMMONIUM_MASSES,
    PROTON_MASS,
    WATER_MASS,
)

logger = logging.getLogger(__name__)

SHORT_PEPTIDE_MAX_LENGTH = 100
NEUTRAL_LOSSES = (18.01056, 17.02655, 28.03130)


def _ion_masses(peptide: str) -> list[float]:
    peptide = peptide.upper()
    ions = []
    residues = [AMINO_ACID_MASSES[aa] for aa in peptide if aa in AMINO_ACID_MASSES]

    if len(residues) <= 40:
        for start in range(len(residues)):
            running = 0.0
            for end in range(start, len(residues)):
                running += residues[end]
                ions.append(running)
                ions.append(running + PROTON_MASS)

    b_sum = 0.0
    for aa in peptide:
        if aa not in AMINO_ACID_MASSES:
            continue
        b_sum += AMINO_ACID_MASSES[aa]
        ions.append(b_sum)
        ions.append(b_sum + PROTON_MASS)
        if aa in IMMONIUM_MASSES:
            ions.append(IMMONIUM_MASSES[aa])
    y_sum = 0.0
    for aa in reversed(peptide):
        if aa not in AMINO_ACID_MASSES:
            continue
        y_sum += AMINO_ACID_MASSES[aa]
        ions.append(y_sum + WATER_MASS)
        ions.append(y_sum + WATER_MASS + PROTON_MASS)
    expanded = list(ions)
    for ion in ions:
        for loss in NEUTRAL_LOSSES:
            expanded.append(ion - loss)
    return expanded


def _candidate_peptides(sequence: str) -> list[str]:
    sequence = sequence.upper().strip()
    if not sequence:
        return []
    peptides = tryptic_digest(sequence, min_length=5, max_length=60)
    if len(sequence) <= SHORT_PEPTIDE_MAX_LENGTH and sequence not in peptides:
        peptides.insert(0, sequence)
    return peptides or [sequence]


def _match_observed_peaks(
    theoretical_ions: list[float],
    observed_masses: list[float],
    tolerance_da: float,
) -> int:
    matched = 0
    used_obs = set()
    for ion_mass in theoretical_ions:
        for idx, obs in enumerate(observed_masses):
            if idx in used_obs:
                continue
            if abs(obs - ion_mass) <= tolerance_da:
                matched += 1
                used_obs.add(idx)
                break
    return matched


def score_fragments(
    sequence: str,
    observed_fragments: list[Fragment],
    tolerance_da: float = DEFAULT_FRAGMENT_TOLERANCE,
    parent_mass: float | None = None,
) -> tuple[float, int]:
    if not sequence or not observed_fragments:
        logger.debug(
            "score_fragments skipped: sequence=%s fragments=%d",
            "present" if sequence else "missing",
            len(observed_fragments or []),
        )
        return 0.0, 0

    logger.debug(
        "score_fragments called for sequence length %d with %d observed peaks",
        len(sequence),
        len(observed_fragments),
    )

    observed_masses = [f.mass for f in observed_fragments]
    peptides = _candidate_peptides(sequence)

    best_score = 0.0
    best_matches = 0
    for peptide in peptides:
        all_ions = _ion_masses(peptide)
        matched = _match_observed_peaks(all_ions, observed_masses, tolerance_da)
        score = (matched / len(observed_fragments)) * 100.0
        if score > best_score:
            best_score = score
            best_matches = matched

    logger.debug(
        "score_fragments result: score=%.1f matched=%d",
        best_score,
        best_matches,
    )
    return round(best_score, 1), best_matches


def msms_confidence(matched_fragments: int, score: float) -> str:
    if score >= 70 and matched_fragments >= 4:
        return "high"
    if score >= 40 or matched_fragments >= 3:
        return "medium"
    return "low"
