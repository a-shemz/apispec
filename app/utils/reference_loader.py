"""Load propolis reference data for result flagging."""

import json
from functools import lru_cache

from app.utils.constants import PROPOLIS_REFERENCE_PATH


@lru_cache(maxsize=1)
def load_propolis_reference() -> dict:
    with open(PROPOLIS_REFERENCE_PATH, encoding="utf-8") as f:
        return json.load(f)


def reload_propolis_reference() -> dict:
    load_propolis_reference.cache_clear()
    return load_propolis_reference()


def is_confirmed_in_propolis(accession: str, protein_name: str = "") -> bool:
    ref = load_propolis_reference()
    accessions = ref.get("accessions", {})
    if accession in accessions:
        return True
    name_lower = protein_name.lower()
    for keyword in ref.get("name_keywords", []):
        if keyword in name_lower:
            return True
    return False
