import re
import math
import difflib
import logging
import requests
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from geopy.distance import geodesic

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class POIResult:
    name: str
    lat: float
    lon: float


@dataclass
class CandidatePlace:
    """Generic candidate object replacing GoogleCandidate."""
    place_id: str
    name: str
    lat: float
    lon: float
    vicinity: Optional[str] = None
    formatted_address: Optional[str] = None
    types: Optional[List[str]] = None
    url: Optional[str] = None
    raw: Optional[Dict[str, Any]] = None


class FreePlacesClient:
    """
    Free place search client using Photon API (OpenStreetMap-backed).
    No API key required.
    """

    def __init__(self, user_agent: str = "POIMatcherApp/1.0"):
        self.headers = {"User-Agent": user_agent}
        self.photon_url = "https://photon.komoot.io/api/"

    def _place_search(self, lat: float, lon: float, keyword: str, limit: int = 10) -> List[CandidatePlace]:
        params = {
            "q": keyword,
            "lat": lat,
            "lon": lon,
            "limit": limit
        }

        try:
            resp = requests.get(self.photon_url, params=params, headers=self.headers, timeout=15)
            resp.raise_for_status()
            data = resp.json()
        except Exception as e:
            logger.error(f"Error querying Photon API: {e}")
            return []

        candidates = []
        for feature in data.get("features", []):
            coords = feature.get("geometry", {}).get("coordinates", [])
            properties = feature.get("properties", {})

            if len(coords) < 2:
                continue

            # Photon returns coordinates as [lon, lat]
            candidate_lon, candidate_lat = float(coords[0]), float(coords[1])
            
            # Construct readable address/vicinity from properties
            street = properties.get("street", "")
            city = properties.get("city", "")
            vicinity = f"{street}, {city}".strip(", ") if (street or city) else None

            # Category / Type tags from OSM
            osm_value = properties.get("osm_value")
            osm_key = properties.get("osm_key")
            types = [t for t in [osm_key, osm_value] if t]

            candidates.append(CandidatePlace(
                place_id=str(properties.get("osm_id", "")),
                name=properties.get("name", "Unnamed"),
                lat=candidate_lat,
                lon=candidate_lon,
                vicinity=vicinity,
                formatted_address=properties.get("state", "") + ", " + properties.get("country", ""),
                types=types,
                raw=feature
            ))

        return candidates

    def search_candidates(
        self, 
        osm: POIResult, 
        google_type_keyword: str, 
        limit: int = 10
    ) -> List[CandidatePlace]:
        
        keyword = google_type_keyword
        if osm.name and osm.name.lower() not in ["unnamed", "unknown"]:
            keyword = f"{google_type_keyword} {osm.name}"

        return self._place_search(
            lat=osm.lat,
            lon=osm.lon,
            keyword=keyword,
            limit=limit
        )


@dataclass
class AuditMatch:
    osm: POIResult
    best_candidate: Optional[CandidatePlace]
    confidence: float
    match_status: str
    distance_m: Optional[float]
    name_sim: float
    flags: List[str] = field(default_factory=list)


class POIMatcher:
    WEIGHT_NAME = 0.45
    WEIGHT_DIST = 0.35
    WEIGHT_TYPE = 0.20

    @staticmethod
    def normalize_text(s: str) -> str:
        s = (s or "").lower().strip()
        s = re.sub(r"[^a-z0-9\s]", " ", s)
        return re.sub(r"\s+", " ", s).strip()

    @classmethod
    def name_similarity(cls, a: str, b: str) -> float:
        a_n = cls.normalize_text(a)
        b_n = cls.normalize_text(b)
        if not a_n or not b_n:
            return 0.0
        return difflib.SequenceMatcher(None, a_n, b_n).ratio()

    @staticmethod
    def distance_meters(a_lat: float, a_lon: float, b_lat: float, b_lon: float) -> float:
        return geodesic((a_lat, a_lon), (b_lat, b_lon)).meters

    def match_osm_to_candidate(
        self,
        osm: POIResult,
        candidates: List[CandidatePlace],
        expected_type_keyword: str,
        distance_scale_m: float = 100.0
    ) -> AuditMatch:
        
        if not candidates:
            return AuditMatch(
                osm=osm, best_candidate=None, confidence=0.0,
                match_status="no_match", distance_m=None,
                name_sim=0.0, flags=["no_candidates_found"]
            )

        best = None
        best_score = -1.0
        best_distance = None
        best_name_sim = 0.0
        best_flags = []

        type_keyword_norm = self.normalize_text(expected_type_keyword)

        for c in candidates:
            d_m = self.distance_meters(osm.lat, osm.lon, c.lat, c.lon)
            name_sim = self.name_similarity(osm.name, c.name)

            # Distance decay function
            dist_score = math.exp(-d_m / distance_scale_m)

            # Type checking
            type_score = 0.4
            if c.types:
                if any(type_keyword_norm in self.normalize_text(t) for t in c.types):
                    type_score = 1.0

            confidence = (self.WEIGHT_NAME * name_sim) + \
                         (self.WEIGHT_DIST * dist_score) + \
                         (self.WEIGHT_TYPE * type_score)

            local_flags = []
            if d_m > 250:
                local_flags.append("geometry_offset_high")
            elif d_m > 100:
                local_flags.append("geometry_offset_medium")

            if name_sim < 0.35 and d_m < 80:
                local_flags.append("name_mismatch_possible")

            if confidence > best_score:
                best_score = confidence
                best = c
                best_distance = d_m
                best_name_sim = name_sim
                best_flags = local_flags

        if best_score >= 0.85 and not any(f.startswith("geometry_offset_high") for f in best_flags):
            status = "exact_match"
        elif best_score >= 0.65:
            status = "likely_match"
        elif best_score >= 0.35:
            status = "possible_mismatch"
        else:
            status = "no_match"

        return AuditMatch(
            osm=osm,
            best_candidate=best,
            confidence=best_score,
            match_status=status,
            distance_m=best_distance,
            name_sim=best_name_sim,
            flags=best_flags
        )

if __name__ == "__main__":
    # 1. Create a test POI (e.g., a coffee shop in London)
    # Using the coordinates for the general area of the British Museum
    my_osm_poi = POIResult(
        name="Starbucks", 
        lat=51.5194, 
        lon=-0.1269
    )

    # 2. Initialize the client and matcher
    client = FreePlacesClient()
    matcher = POIMatcher()

    print(f"Searching for '{my_osm_poi.name}' near lat:{my_osm_poi.lat}, lon:{my_osm_poi.lon}...")
    
    # 3. Fetch candidates from the free Photon API
    # We pass "cafe" as the expected type keyword
    candidates = client.search_candidates(
        osm=my_osm_poi, 
        google_type_keyword="cafe", 
        limit=5
    )
    print(f"Found {len(candidates)} candidates.")

    # 4. Match our target POI against the fetched candidates
    match_result = matcher.match_osm_to_candidate(
        osm=my_osm_poi,
        candidates=candidates,
        expected_type_keyword="cafe"
    )

    # 5. Print the results
    print("\n--- Match Results ---")
    print(f"Status: {match_result.match_status}")
    print(f"Confidence Score: {match_result.confidence:.2f}")
    
    if match_result.best_candidate:
        print(f"Best Match Name: {match_result.best_candidate.name}")
        print(f"Address: {match_result.best_candidate.vicinity}")
        print(f"Distance: {match_result.distance_m:.1f} meters")
        print(f"Flags: {match_result.flags}")
