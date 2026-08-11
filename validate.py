from spatial_query_system import SpatialQuerySystem
from tests.poi_matcher import FreePlacesClient, POIMatcher

def main():
    print("======================================================")
    print(" STEP 1: Discovering POIs via MapGPT (Overpass API)")
    print("======================================================")
    
    # Initialize MapGPT
    system = SpatialQuerySystem()
    query = "Find hospitals within 5km of Jodhpur"
    
    # MapGPT extracts intent and fetches results
    results, map_obj = system.process_query(query)

    if not results:
        print("No results found to validate.")
        return

    print("\n======================================================")
    print(" STEP 2: Validating Results via POIMatcher (Photon API)")
    print("======================================================")
    
    # Initialize Validator Clients
    client = FreePlacesClient()
    matcher = POIMatcher()

    # Validate the top 5 results to keep terminal output clean
    top_results = results[:5]
    
    for i, res in enumerate(top_results, 1):
        print(f"\n[{i}/{len(top_results)}] Validating: {res.name}")
        print(f"Target coords: ({res.lat:.4f}, {res.lon:.4f}) | Expected Type: {res.poi_type}")

        # Note: mapgpt.POIResult has .name, .lat, .lon so it perfectly satisfies 
        # the type hinting required by poi_matcher's search_candidates!
        candidates = client.search_candidates(
            osm=res,
            google_type_keyword=res.poi_type,
            limit=5
        )

        match_result = matcher.match_osm_to_candidate(
            osm=res,
            candidates=candidates,
            expected_type_keyword=res.poi_type
        )

        # Output the Validation Audit
        if match_result.match_status in ["exact_match", "likely_match"]:
            status_symbol = "✅"
        elif match_result.match_status == "possible_mismatch":
            status_symbol = "⚠️"
        else:
            status_symbol = "❌"

        print(f"  {status_symbol} Status:     {match_result.match_status.upper()}")
        print(f"  📊 Confidence: {match_result.confidence:.2f}")
        
        if match_result.best_candidate:
            print(f"  🎯 Best Match: {match_result.best_candidate.name}")
            print(f"  📍 Offset:     {match_result.distance_m:.1f} meters away")
            if match_result.flags:
                print(f"  🚩 Flags:      {', '.join(match_result.flags)}")
        else:
            print("  👻 Result:     No matching candidate found on Photon API.")

    print("\nValidation complete!")

if __name__ == "__main__":
    main()
