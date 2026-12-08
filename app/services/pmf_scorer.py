"""Peptide mass fingerprint scoring via in-silico tryptic digest."""

from app.models.search_result import Fragment
from app.utils.constants import (
    AMINO_ACID_MASSES,
    DEFAULT_PMF_TOLERANCE,
    PMF_MIN_MATCHES,
    WATER_MASS,
)


def tryptic_digest(sequence: str, min_length: int = 5, max_length: int = 50) -> list[str]:
    if not sequence:
        return []
    peptides = []
    current = ""
    for i, aa in enumerate(sequence.upper()):
        if aa not in AMINO_ACID_MASSES:
            continue
        current += aa
        next_aa = sequence[i + 1].upper() if i + 1 < len(sequence) else ""
        cuts_after = aa in ("K", "R") and next_aa != "P"
        if cuts_after and len(current) >= min_length:
            peptides.append(current)
            current = ""
        elif i == len(sequence) - 1 and len(current) >= min_length:
            peptides.append(current)
    if current and len(current) >= min_length and current not in peptides:
        peptides.append(current)
    return [p for p in peptides if len(p) <= max_length]


def peptide_mass(sequence: str) -> float:
    total = sum(AMINO_ACID_MASSES.get(aa, 0) for aa in sequence.upper())
    return total + WATER_MASS


def theoretical_peptide_masses(sequence: str) -> list[float]:
    return [peptide_mass(p) for p in tryptic_digest(sequence)]


def _mass_match(observed: float, theoretical: float, tolerance: float) -> bool:
    return abs(observed - theoretical) <= tolerance


def score_pmf(
    sequence: str,
    observed_peaks: list[Fragment],
    tolerance: float = DEFAULT_PMF_TOLERANCE,
) -> tuple[float, int]:
    if not sequence or not observed_peaks:
        return 0.0, 0

    theoretical = theoretical_peptide_masses(sequence)
    if not theoretical:
        return 0.0, 0

    matched = 0
    used_theoretical = set()
    for peak in observed_peaks:
        for idx, t_mass in enumerate(theoretical):
            if idx in used_theoretical:
                continue
            if _mass_match(peak.mass, t_mass, tolerance):
                matched += 1
                used_theoretical.add(idx)
                break

    score = (matched / len(observed_peaks)) * 100.0
    return round(score, 1), matched


def pmf_confidence(matched_peptides: int, score: float) -> str:
    if matched_peptides >= PMF_MIN_MATCHES and score >= 40:
        return "high"
    if matched_peptides >= 2 or score >= 25:
        return "medium"
    return "low"
