"""export_validated_queries.py

Run MapGPT spatial queries, validate results via POIMatcher (Photon API), and export a CSV of validated queries.

Usage:
  - Install dependencies: pip install -r requirements.txt
    (or at minimum: pip install spacy folium geopy requests pandas)
  - Ensure spaCy model is installed: python -m spacy download en_core_web_sm
  - Run: python scripts/export_validated_queries.py

Notes:
  - This script performs network requests to Nominatim, Overpass, and Photon APIs. Run locally.
  - The script writes ./validated_queries.csv with one row per validated POI.
"""

import csv
import time
from datetime import datetime
from typing import List

from spatial_query_system import SpatialQuerySystem
from poi_matcher import FreePlacesClient, POIMatcher

# Example queries to run. You can edit or extend this list, or modify the script to read from a file.
EXAMPLE_QUERIES: List[str] = [
    "Find hospitals within 5km of Jodhpur",
    "Show restaurants near Bangalore",
    "List pharmacies within 2 miles of current location",
    "What banks are close to London?",
    "Display all schools around Mumbai within 3km"
]

OUTPUT_CSV = "validated_queries.csv"


def validate_and_export(queries: List[str]):
    system = SpatialQuerySystem()
    client = FreePlacesClient()
    matcher = POIMatcher()

    # CSV header
    header = [
        "timestamp",
        "original_query",
        "poi_index",
        "poi_name",
        "poi_type",
        "poi_lat",
        "poi_lon",
        "match_status",
        "confidence",
        "best_candidate_name",
        "candidate_distance_m",
        "flags",
        "notes"
    ]

    rows = []

    for q in queries:
        print(f"Processing query: {q}")
        try:
            results, _ = system.process_query(q)
        except Exception as e:
            print(f"Error processing query '{q}': {e}")
            continue

        if not results:
            print("No results returned for this query.")
            continue

        # Validate top N results; adjust as needed
        top_results = results[:10]

        for idx, res in enumerate(top_results, start=1):
            try:
                print(f"  Validating POI {idx}/{len(top_results)}: {res.name}")
                candidates = client.search_candidates(osm=res, google_type_keyword=res.poi_type, limit=8)
                match_result = matcher.match_osm_to_candidate(osm=res, candidates=candidates, expected_type_keyword=res.poi_type)

                rows.append([
                    datetime.utcnow().isoformat(),
                    q,
                    idx,
                    res.name,
                    res.poi_type,
                    res.lat,
                    res.lon,
                    match_result.match_status,
                    f"{match_result.confidence:.4f}",
                    match_result.best_candidate.name if match_result.best_candidate else "",
                    f"{match_result.distance_m:.2f}" if match_result.distance_m is not None else "",
                    ";".join(match_result.flags) if match_result.flags else "",
                    ""  # notes placeholder
                ])

            except Exception as e:
                print(f"    Error validating POI '{res.name}': {e}")

            # Be polite to APIs
            time.sleep(1)

    # Write CSV
    try:
        with open(OUTPUT_CSV, "w", newline='', encoding='utf-8') as fp:
            writer = csv.writer(fp)
            writer.writerow(header)
            writer.writerows(rows)
        print(f"Wrote {len(rows)} rows to {OUTPUT_CSV}")
    except Exception as e:
        print(f"Error writing CSV: {e}")


if __name__ == "__main__":
    validate_and_export(EXAMPLE_QUERIES)
