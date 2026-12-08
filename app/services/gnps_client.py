"""GNPS library mass lookup (minimal v1).

Full GNPS library download is too large for interactive use (~3M spectra).
v1 relies on the bundled local metabolite list; GNPS integration is deferred
until an indexed local library is shipped with the tool.
"""

from app.services.metabolite_client import CompoundResult


def search_by_mass(mass: float, tolerance: float = 0.5, max_results: int = 10) -> list[CompoundResult]:
    return []
