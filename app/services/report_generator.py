"""CSV export for search results."""

import csv
import io
from datetime import datetime

from app.models.search_result import SearchResult


def generate_csv(results: list[SearchResult], query: dict) -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Rank",
        "Name",
        "Type",
        "Organism",
        "Mass (Da)",
        "Match Score (%)",
        "Confidence",
        "Confirmed in Propolis",
        "Database",
        "Accession/ID",
        "Function",
    ])
    for r in results:
        writer.writerow([
            r.rank,
            r.name,
            r.type,
            r.organism,
            f"{r.mass_da:.4f}",
            f"{r.fragment_score:.1f}",
            r.confidence,
            "Yes" if r.confirmed_in_propolis else "No",
            r.database,
            r.accession,
            r.function,
        ])
    return output.getvalue()


def csv_filename(query: dict) -> str:
    mass = query.get("mass", "unknown")
    date_str = datetime.now().strftime("%Y%m%d")
    return f"propolis_search_{mass}Da_{date_str}.csv"
