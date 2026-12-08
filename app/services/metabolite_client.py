"""Local propolis metabolite search by mass."""

import csv
from dataclasses import dataclass
from functools import lru_cache

from app.utils.constants import METABOLITES_PATH


@dataclass
class CompoundResult:
    name: str
    formula: str
    mass: float
    compound_class: str
    description: str
    database: str = "Local propolis metabolites"


@lru_cache(maxsize=1)
def _load_metabolites() -> list[CompoundResult]:
    compounds = []
    with open(METABOLITES_PATH, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            compounds.append(
                CompoundResult(
                    name=row["name"],
                    formula=row["formula"],
                    mass=float(row["monoisotopic_mass"]),
                    compound_class=row["class"],
                    description=row["description"],
                )
            )
    return compounds


def search_by_mass(mass: float, tolerance: float = 0.5) -> list[CompoundResult]:
    results = []
    for compound in _load_metabolites():
        if abs(compound.mass - mass) <= tolerance:
            results.append(compound)
    results.sort(key=lambda c: abs(c.mass - mass))
    return results


def search_by_mass_range(mass: float, tolerance: float = 0.5) -> list[CompoundResult]:
    return search_by_mass(mass, tolerance)
