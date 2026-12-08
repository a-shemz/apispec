"""Application constants."""

from pathlib import Path

UTILS_DIR = Path(__file__).resolve().parent

DEFAULT_ORGANISMS = [7460, 3694]  # Apis mellifera, Populus trichocarpa
ORGANISM_NAMES = {
    7460: "Apis mellifera",
    3694: "Populus trichocarpa",
}

MASS_MIN = 100.0
MASS_MAX = 200000.0
DEFAULT_MASS_TOLERANCE = 50.0
DEFAULT_FRAGMENT_TOLERANCE = 0.5
DEFAULT_PMF_TOLERANCE = 1.0
SMALL_MOLECULE_THRESHOLD = 2000.0
PMF_MIN_MATCHES = 3
UNIPROT_MAX_RESULTS = 20

SUPPORTED_FORMATS = {
    ".mgf": "Mascot Generic Format",
    ".mzml": "mzML",
    ".mzxml": "mzXML",
    ".txt": "Plain peak list",
    ".csv": "CSV peak list",
}

UNSUPPORTED_FORMATS = {
    ".t2d": "AB Sciex proprietary format",
    ".raw": "Thermo Fisher proprietary format",
    ".wiff": "AB Sciex proprietary format",
}

CONVERSION_MESSAGE = (
    "This file format ({ext}) is not directly supported. "
    "Please convert it to mzML or MGF using ProteoWizard msconvert "
    "(free download at proteowizard.sourceforge.io), then re-upload."
)

PROPOLIS_REFERENCE_PATH = UTILS_DIR / "propolis_reference.json"
METABOLITES_PATH = UTILS_DIR / "propolis_metabolites.csv"


def _load_confirmed_accessions() -> list[str]:
    import json

    with open(PROPOLIS_REFERENCE_PATH, encoding="utf-8") as handle:
        data = json.load(handle)
    return list(data.get("accessions", {}).keys())


CONFIRMED_PROPOLIS_PROTEINS = _load_confirmed_accessions()

UNIPROT_SEARCH_URL = "https://rest.uniprot.org/uniprotkb/search"
GNPS_LIBRARY_URL = "https://external.gnps2.org/gnpslibraryjson"

# Monoisotopic residue masses (Da)
AMINO_ACID_MASSES = {
    "A": 71.03711,
    "R": 156.10111,
    "N": 114.04293,
    "D": 115.02694,
    "C": 103.00919,
    "E": 129.04259,
    "Q": 128.05858,
    "G": 57.02146,
    "H": 137.05891,
    "I": 113.08406,
    "L": 113.08406,
    "K": 128.09496,
    "M": 131.04049,
    "F": 147.06841,
    "P": 97.05276,
    "S": 87.03203,
    "T": 101.04768,
    "W": 186.07931,
    "Y": 163.06333,
    "V": 99.06841,
}

WATER_MASS = 18.01056
PROTON_MASS = 1.00728

# Common immonium ion masses (Da) for MALDI-TOF/TOF fragment lists
IMMONIUM_MASSES = {
    "A": 44.0531,
    "R": 101.0714,
    "N": 87.0553,
    "D": 74.0242,
    "C": 76.0217,
    "E": 102.0317,
    "Q": 101.0477,
    "G": 30.0344,
    "H": 110.0718,
    "I": 86.0964,
    "L": 86.0964,
    "K": 128.0950,
    "M": 104.0534,
    "F": 120.0813,
    "P": 70.0651,
    "S": 60.0317,
    "T": 76.0473,
    "W": 159.0917,
    "Y": 136.0762,
    "V": 72.0813,
}
