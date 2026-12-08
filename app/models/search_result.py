"""Data models for search results."""

from dataclasses import asdict, dataclass, field


@dataclass
class Fragment:
    mass: float
    intensity: float = 100.0


@dataclass
class SpectrumData:
    parent_mass: float
    fragments: list[Fragment]
    source_file: str = ""
    format_detected: str = ""


@dataclass
class SearchResult:
    rank: int
    name: str
    type: str  # protein | compound
    organism: str
    mass_da: float
    fragment_score: float
    confirmed_in_propolis: bool
    database: str
    accession: str
    function: str = ""
    confidence: str = "low"  # low | medium | high
    matched_peptides: int = 0
    extra: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)
