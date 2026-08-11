
#!/usr/bin/env python3
"""
Natural Language Spatial Query System (MapGPT)
A comprehensive implementation for processing spatial queries using natural language

Author: Based on user requirements for spatial data analysis
Dependencies: spacy, requests, folium, geopy, overpass, pandas, re
"""

import re
import json
import requests
import pandas as pd
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from geopy.distance import geodesic
from geopy.geocoders import Nominatim
import folium
from folium.plugins import FastMarkerCluster

# Install required packages:
# pip install spacy requests folium geopy overpass pandas
# python -m spacy download en_core_web_sm

try:
    import spacy
    nlp = spacy.load("en_core_web_sm")
except ImportError:
    print("Please install spaCy and download the English model:")
    print("pip install spacy")
    print("python -m spacy download en_core_web_sm")

@dataclass
class SpatialQuery:
    """Represents a parsed spatial query"""
    poi_type: str
    location: str
    distance: Optional[float] = None
    distance_unit: str = "km"
    spatial_relation: str = "near"
    coordinates: Optional[Tuple[float, float]] = None

@dataclass  
class POIResult:
    """Represents a Point of Interest result"""
    name: str
    lat: float
    lon: float
    poi_type: str
    distance_from_center: float
    additional_info: Dict = None

class NaturalLanguageProcessor:
    """Handles natural language processing for spatial queries"""

    def __init__(self):
        self.distance_pattern = re.compile(r'(\d+(?:\.\d+)?)\s*(km|kilometers?|miles?|m|meters?)', re.IGNORECASE)
        self.spatial_relations = {
            'within': ['within', 'inside', 'in'],
            'near': ['near', 'close to', 'nearby', 'around'],
            'far': ['far from', 'away from'],
            'north': ['north of', 'northern'],
            'south': ['south of', 'southern'],
            'east': ['east of', 'eastern'],
            'west': ['west of', 'western']
        }

        self.poi_mappings = {
            # Medical
            'hospital': ['hospital', 'hospitals', 'medical center', 'clinic'],
            'pharmacy': ['pharmacy', 'chemist', 'drug store'],

            # Food & Dining
            'restaurant': ['restaurant', 'restaurants', 'dining', 'food'],
            'cafe': ['cafe', 'coffee shop', 'coffee'],

            # Shopping
            'shop': ['shop', 'store', 'market', 'shopping'],
            'supermarket': ['supermarket', 'grocery', 'grocery store'],

            # Services
            'bank': ['bank', 'atm', 'banking'],
            'school': ['school', 'education', 'university', 'college'],
            'police': ['police', 'police station'],

            # Transport
            'bus_stop': ['bus stop', 'bus station', 'public transport'],
            'gas_station': ['gas station', 'petrol pump', 'fuel'],

            # Tourism
            'hotel': ['hotel', 'accommodation', 'lodge'],
            'tourist_attraction': ['attraction', 'tourist spot', 'monument']
        }

    def extract_distance(self, text: str) -> Tuple[Optional[float], str]:
        """Extract distance and unit from text"""
        match = self.distance_pattern.search(text)
        if match:
            distance = float(match.group(1))
            unit = match.group(2).lower()

            # Normalize units
            if unit in ['km', 'kilometer', 'kilometers']:
                return distance, 'km'
            elif unit in ['m', 'meter', 'meters']:
                return distance / 1000, 'km'  # Convert to km
            elif unit in ['mile', 'miles']:
                return distance * 1.60934, 'km'  # Convert to km

        return None, 'km'

    def identify_poi_type(self, text: str) -> str:
        """Identify POI type from text"""
        text_lower = text.lower()

        for poi_type, keywords in self.poi_mappings.items():
            for keyword in keywords:
                if keyword in text_lower:
                    return poi_type

        return 'amenity'  # Default fallback

    def extract_location(self, text: str) -> str:
        """Extract location using spaCy NER"""
        try:
            doc = nlp(text)
            locations = []

            for ent in doc.ents:
                if ent.label_ in ['GPE', 'LOC']:  # Geopolitical entities and locations
                    locations.append(ent.text)

            # Also look for common location indicators
            location_phrases = re.findall(r'(?:in|at|from|near|to)\s+([A-Z][a-zA-Z\s]+)', text)
            locations.extend([phrase.strip() for phrase in location_phrases])

            return locations[0] if locations else "current location"
        except:
            # Fallback if spaCy not available
            location_phrases = re.findall(r'(?:in|at|from|near|to)\s+([A-Z][a-zA-Z\s]+)', text)
            return location_phrases[0].strip() if location_phrases else "current location"

    def identify_spatial_relation(self, text: str) -> str:
        """Identify spatial relationship in text"""
        text_lower = text.lower()

        for relation, keywords in self.spatial_relations.items():
            for keyword in keywords:
                if keyword in text_lower:
                    return relation

        return 'near'  # Default

    def parse_query(self, query: str) -> SpatialQuery:
        """Parse natural language query into structured format"""
        distance, unit = self.extract_distance(query)
        poi_type = self.identify_poi_type(query)
        location = self.extract_location(query)
        spatial_relation = self.identify_spatial_relation(query)

        return SpatialQuery(
            poi_type=poi_type,
            location=location,
            distance=distance or 5.0,  # Default 5km
            distance_unit=unit,
            spatial_relation=spatial_relation
        )

class SpatialQueryEngine:
    """Handles spatial data queries and geocoding"""

    def __init__(self):
        self.geolocator = Nominatim(user_agent="spatial-query-system")
        # self.overpass_url = "https://overpass.private.coffee/api/interpreter"
        self.overpass_url = "https://overpass-api.de/api/interpreter"

    def geocode_location(self, location_name: str) -> Optional[Tuple[float, float]]:
        """Geocode location name to coordinates"""
        try:
            if location_name.lower() in ['current location', 'my location']:
                # Try to get current location via IP (for demo purposes)
                return self.get_current_location_ip()

            location = self.geolocator.geocode(location_name)
            if location:
                return (location.latitude, location.longitude)
        except Exception as e:
            print(f"Geocoding error: {e}")

        return None

    def get_current_location_ip(self) -> Optional[Tuple[float, float]]:
        """Get approximate current location using IP geolocation"""
        try:
            response = requests.get('https://ipapi.co/json/', timeout=5)
            data = response.json()
            if 'latitude' in data and 'longitude' in data:
                return (data['latitude'], data['longitude'])
        except:
            pass

        # Fallback to a default location (e.g., New York)
        return (40.7128, -74.0060)

    def build_overpass_query(self, poi_type: str, lat: float, lon: float, radius_m: int) -> str:
        """Build Overpass API query for POI search"""

        # Map POI types to OSM tags
        poi_tag_mapping = {
            'hospital': '["amenity"="hospital"]',
            'pharmacy': '["amenity"="pharmacy"]',
            'restaurant': '["amenity"="restaurant"]',
            'cafe': '["amenity"="cafe"]',
            'school': '["amenity"="school"]',
            'bank': '["amenity"="bank"]',
            'police': '["amenity"="police"]',
            'bus_stop': '["highway"="bus_stop"]',
            'gas_station': '["amenity"="fuel"]',
            'hotel': '["tourism"="hotel"]',
            'supermarket': '["shop"="supermarket"]',
            'shop': '["shop"]',
            'tourist_attraction': '["tourism"="attraction"]'
        }

        tag = poi_tag_mapping.get(poi_type, '["amenity"]')

        query = f"""
        [out:json][timeout:25];
        (
          node{tag}(around:{radius_m},{lat},{lon});
          way{tag}(around:{radius_m},{lat},{lon});
          relation{tag}(around:{radius_m},{lat},{lon});
        );
        out center meta;
        """

        return query

    def execute_overpass_query(self, query: str) -> List[Dict]:
        """Execute Overpass API query and return results"""
        try:
            response = requests.post(
                self.overpass_url, 
                data=query, 
                headers={'Content-Type': 'application/x-www-form-urlencoded'},
                timeout=30
            )

            if response.status_code == 200:
                data = response.json()
                return data.get('elements', [])
            else:
                print(f"Overpass API error: {response.status_code}")
                return []

        except Exception as e:
            print(f"Query execution error: {e}")
            return []

    def process_osm_results(self, elements: List[Dict], center: Tuple[float, float], poi_type: str) -> List[POIResult]:
        """Process OSM results into POIResult objects"""
        results = []

        for element in elements:
            try:
                # Get coordinates
                if 'lat' in element and 'lon' in element:
                    lat, lon = element['lat'], element['lon']
                elif 'center' in element:
                    lat, lon = element['center']['lat'], element['center']['lon']
                else:
                    continue

                # Get name
                tags = element.get('tags', {})
                name = tags.get('name', f"Unnamed {poi_type}")

                # Calculate distance
                distance = geodesic(center, (lat, lon)).kilometers

                # Create result
                result = POIResult(
                    name=name,
                    lat=lat,
                    lon=lon,
                    poi_type=poi_type,
                    distance_from_center=distance,
                    additional_info=tags
                )

                results.append(result)

            except Exception as e:
                continue

        return sorted(results, key=lambda x: x.distance_from_center)

    def search_pois(self, spatial_query: SpatialQuery) -> List[POIResult]:
        """Search for POIs based on spatial query"""
        # Geocode location
        if not spatial_query.coordinates:
            coords = self.geocode_location(spatial_query.location)
            if not coords:
                print(f"Could not geocode location: {spatial_query.location}")
                return []
            spatial_query.coordinates = coords

        lat, lon = spatial_query.coordinates
        radius_m = int(spatial_query.distance * 1000)  # Convert km to meters

        # Build and execute query
        query = self.build_overpass_query(spatial_query.poi_type, lat, lon, radius_m)
        elements = self.execute_overpass_query(query)

        # Process results
        results = self.process_osm_results(elements, (lat, lon), spatial_query.poi_type)

        return results

class MapVisualizer:
    """Handles map creation and visualization"""

    def create_map(self, center: Tuple[float, float], zoom_start: int = 12) -> folium.Map:
        """Create base folium map"""
        return folium.Map(
            location=list(center),
            zoom_start=zoom_start,
            tiles='OpenStreetMap'
        )

    def add_search_radius(self, map_obj: folium.Map, center: Tuple[float, float], radius_km: float):
        """Add search radius circle to map"""
        folium.Circle(
            location=center,
            radius=radius_km * 1000,  # Convert km to meters
            color='blue',
            fillColor='lightblue',
            fillOpacity=0.2,
            popup=f"Search radius: {radius_km}km"
        ).add_to(map_obj)

    def add_poi_markers(self, map_obj: folium.Map, results: List[POIResult]):
        """Add POI markers to map"""

        # Define icons for different POI types
        poi_icons = {
            'hospital': {'icon': 'plus', 'color': 'red'},
            'pharmacy': {'icon': 'plus', 'color': 'green'},
            'restaurant': {'icon': 'cutlery', 'color': 'orange'},
            'cafe': {'icon': 'coffee', 'color': 'brown'},
            'school': {'icon': 'graduation-cap', 'color': 'blue'},
            'bank': {'icon': 'university', 'color': 'darkgreen'},
            'police': {'icon': 'shield', 'color': 'darkblue'},
            'hotel': {'icon': 'bed', 'color': 'purple'},
            'default': {'icon': 'info-sign', 'color': 'gray'}
        }

        for result in results:
            icon_config = poi_icons.get(result.poi_type, poi_icons['default'])

            popup_text = f"""
            <b>{result.name}</b><br>
            Type: {result.poi_type}<br>
            Distance: {result.distance_from_center:.2f} km<br>
            Coordinates: {result.lat:.4f}, {result.lon:.4f}
            """

            folium.Marker(
                location=[result.lat, result.lon],
                popup=popup_text,
                tooltip=result.name,
                icon=folium.Icon(
                    icon=icon_config['icon'],
                    color=icon_config['color']
                )
            ).add_to(map_obj)

    def add_center_marker(self, map_obj: folium.Map, center: Tuple[float, float], location_name: str):
        """Add center location marker"""
        folium.Marker(
            location=center,
            popup=f"Search Center: {location_name}",
            tooltip="Search Center",
            icon=folium.Icon(icon='star', color='red')
        ).add_to(map_obj)

    def create_visualization(self, spatial_query: SpatialQuery, results: List[POIResult]) -> folium.Map:
        """Create complete map visualization"""
        if not spatial_query.coordinates:
            print("No coordinates available for visualization")
            return None

        # Create base map
        map_obj = self.create_map(spatial_query.coordinates)

        # Add search radius
        self.add_search_radius(map_obj, spatial_query.coordinates, spatial_query.distance)

        # Add center marker
        self.add_center_marker(map_obj, spatial_query.coordinates, spatial_query.location)

        # Add POI markers
        self.add_poi_markers(map_obj, results)

        return map_obj

class SpatialQuerySystem:
    """Main system class that coordinates all components"""

    def __init__(self):
        self.nlp_processor = NaturalLanguageProcessor()
        self.query_engine = SpatialQueryEngine()
        self.visualizer = MapVisualizer()

    def process_query(self, query: str) -> Tuple[List[POIResult], folium.Map]:
        """Process a natural language spatial query end-to-end"""
        print(f"Processing query: {query}")

        # Parse natural language query
        spatial_query = self.nlp_processor.parse_query(query)
        print(f"Parsed query: {spatial_query}")

        # Execute spatial search
        results = self.query_engine.search_pois(spatial_query)
        print(f"Found {len(results)} results")

        # Create visualization
        map_obj = self.visualizer.create_visualization(spatial_query, results)

        return results, map_obj

    def print_results(self, results: List[POIResult]):
        """Print search results in a formatted way"""
        if not results:
            print("No results found.")
            return

        print(f"\nFound {len(results)} locations:")
        print("-" * 80)

        for i, result in enumerate(results[:10], 1):  # Limit to top 10
            print(f"{i:2d}. {result.name}")
            print(f"    Type: {result.poi_type}")
            print(f"    Distance: {result.distance_from_center:.2f} km")
            print(f"    Coordinates: ({result.lat:.4f}, {result.lon:.4f})")
            print()

# Example usage and testing
def main():
    """Example usage of the SpatialQuerySystem"""

    # Initialize the system
    system = SpatialQuerySystem()

    # Example queries
    example_queries = [
        "Find hospitals within 5km of Jodhpur",
        "Show restaurants near Bangalore",
        "List pharmacies within 2 miles of current location",
        "What banks are close to London?",
        "Display all schools around Mumbai within 3km"
    ]

    print("Natural Language Spatial Query System Demo")
    print("=" * 60)

    # Process first example query
    query = example_queries[0]
    results, map_obj = system.process_query(query)

    # Print results
    system.print_results(results)

    # Save map if available
    if map_obj:
        map_obj.save("spatial_query_results.html")
        print("\nMap saved as 'spatial_query_results.html'")
        print("Open this file in a web browser to view the interactive map.")

    print("\nDemo completed!")

if __name__ == "__main__":
    main()
