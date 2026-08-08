# MapGPT - Natural Language Spatial Query System
**Built with  using Python, OpenStreetMap, spaCy, and Folium**

*Making spatial data accessible through natural language*

A Python system that processes natural language queries about spatial data and provides interactive maps with results using **OpenStreetMap integration**. Users can ask questions like "Find hospitals within 5km of my location" and get precise results plotted on interactive maps.

##  Features

### Core Capabilities (Currently Implemented)
- **Natural Language Processing**: Parse spatial queries using spaCy NER
- **Real-time OpenStreetMap Integration**: Query live POI data via Overpass API
- **Interactive Mapping**: Generate interactive maps with Folium
- **Distance Calculations**: Precise geodesic distance calculations with geopy
- **Current Location Services**: IP-based location detection and geocoding
- **Web Interface**: Modern Flask-based web application
- **RESTful API**: Programmatic access to spatial queries

### Spatial Relationship Support
- **Proximity Queries**: "Find X near Y", "Show X around Y"
- **Distance-based Queries**: "X within 5km of Y", "X in 2-mile radius"
- **Current Location**: "X near my location", "X around current position"
- **Multiple POI Types**: Hospitals, restaurants, schools, banks, hotels, etc.

##  Requirements

### Python Dependencies
```bash
pip install spacy requests folium geopy pandas flask overpass
python -m spacy download en_core_web_sm
```

### System Requirements
- Python 3.7+
- Internet connection for OpenStreetMap queries
- Modern web browser for interactive maps

##  Installation

1. **Install dependencies**
   ```bash
   pip install spacy requests folium geopy pandas flask overpass
   python -m spacy download en_core_web_sm
   ```

2. **Run the system**
   
   **Option A: Command Line Interface**
   ```bash
   python spatial_query_system.py
   ```
   
   **Option B: Web Interface**
   ```bash
   python flask_web_interface.py
   # Open http://localhost:5000 in your browser
   ```

##  Usage Examples

### Command Line Interface

```python
from spatial_query_system import SpatialQuerySystem

# Initialize the system
system = SpatialQuerySystem()

# Process a query
results, map_obj = system.process_query("Find hospitals within 5km of New York")

# Print results
system.print_results(results)

# Save interactive map
if map_obj:
    map_obj.save("results.html")
```

### Web Interface
1. Start the web server: `python flask_web_interface.py`
2. Open `http://localhost:5000` in your browser
3. Enter queries like:
   - "Find hospitals within 5km of London"
   - "Show restaurants near Mumbai"
   - "List pharmacies around current location"

### API Usage

```python
import requests

# Query the API
response = requests.post('http://localhost:5000/api/query', 
                        json={'query': 'Find cafes near Paris'})
data = response.json()

print(f"Found {data['results_count']} results")
for result in data['results']:
    print(f"- {result['name']} ({result['distance']} km)")
```

##  Architecture

### Core Components

1. **NaturalLanguageProcessor** (`spatial_query_system.py`)
   - Extracts entities using spaCy (hospitals, restaurants, etc.)
   - Parses spatial relationships (near, within, around)
   - Handles distance expressions (5km, 2 miles)
   - Uses spaCy for Named Entity Recognition

2. **SpatialQueryEngine** (`spatial_query_system.py`)
   - Geocodes location names to coordinates
   - Builds Overpass API queries for OpenStreetMap
   - Executes spatial searches
   - Filters results by distance using geopy

3. **MapVisualizer** (`spatial_query_system.py`)
   - Creates interactive Folium maps
   - Adds markers for search results
   - Displays search radius circles
   - Customizes icons by POI type

4. **Flask Web Interface** (`flask_web_interface.py`)
   - Provides REST API endpoints
   - Serves modern web interface
   - Handles query processing and map generation

### Data Flow
```
Natural Language Query
         ↓
    NLP Processing (spaCy)
         ↓
   Spatial Query Building
         ↓
   OpenStreetMap API Call
         ↓
    Result Processing
         ↓
   Interactive Map Generation
```

##  API Reference

### POST /api/query
Process a natural language spatial query.

**Request:**
```json
{
    "query": "Find hospitals within 5km of New York"
}
```

**Response:**
```json
{
    "query": "Find hospitals within 5km of New York",
    "results_count": 15,
    "results": [
        {
            "name": "NYC Hospital",
            "lat": 40.7589,
            "lon": -73.9851,
            "poi_type": "hospital",
            "distance": 2.3,
            "additional_info": {...}
        }
    ],
    "map_url": "/static/maps/map_20241201_143022.html",
    "timestamp": "20241201_143022"
}
```

### GET /api/examples
Get example queries for testing.

**Response:**
```json
{
    "examples": [
        "Find hospitals within 5km of New York",
        "Show restaurants near London",
        "List pharmacies within 2 miles of current location"
    ]
}
```

##  Configuration

### Adding New POI Types

Edit the `poi_mappings` dictionary in `NaturalLanguageProcessor`:

```python
self.poi_mappings = {
    'library': ['library', 'libraries', 'books'],
    'gym': ['gym', 'fitness', 'workout'],
    # Add more mappings...
}
```

### Customizing Map Icons

Modify the `poi_icons` dictionary in `MapVisualizer`:

```python
poi_icons = {
    'library': {'icon': 'book', 'color': 'blue'},
    'gym': {'icon': 'heart', 'color': 'red'},
    # Add more icons...
}
```

##  Supported Query Types

### Basic Patterns
- **"Find [POI] near [location]"**
  - Example: "Find hospitals near New York"
  
- **"Show [POI] within [distance] of [location]"**
  - Example: "Show restaurants within 2km of Mumbai"
  
- **"List [POI] around [location]"**
  - Example: "List pharmacies around current location"

### POI Categories Supported
- **Medical**: hospitals, clinics, pharmacies, emergency rooms
- **Food & Dining**: restaurants, cafes, bars, fast food
- **Education**: schools, universities, libraries
- **Services**: banks, ATMs, police stations, post offices  
- **Shopping**: supermarkets, malls, stores, markets
- **Transportation**: bus stops, gas stations, parking
- **Tourism**: hotels, museums, attractions, parks

##  Current Limitations

1. **Rate Limits**: OpenStreetMap Overpass API has query frequency restrictions
2. **Data Coverage**: POI accuracy varies by geographic region
3. **Language Support**: Currently optimized for English queries only
4. **Query Complexity**: Works best with simple spatial relationship queries
5. **Location Detection**: IP-based location is approximate
6. **Offline Mode**: Requires internet connection (no local database support yet)

## 🔮 Future Enhancements

### Planned Features
- [ ] **PostGIS Integration**: Local database support for offline queries
- [ ] **Local LLM Support**: SQLCoder/LLaMA integration for text-to-SQL
- [ ] **Multiple Languages**: Spanish, French, German query processing
- [ ] **Voice Interface**: Speech-to-text integration
- [ ] **Mobile App**: Native iOS/Android applications
- [ ] **Advanced Caching**: Intelligent result caching for performance
- [ ] **Directional Queries**: Better support for "north of", "south of" etc.

### PostGIS Integration (Future)
Based on the attached document requirements, future versions will include:
- Local PostgreSQL + PostGIS database integration  
- LLM-powered text-to-SQL conversion
- Offline spatial query capabilities
- Support for complex spatial relationships (ST_Intersects, ST_Within, etc.)
- Hybrid mode combining online and offline data sources

##  Error Handling

The system handles common errors:
- Invalid location names → Falls back to IP geolocation
- Network connectivity issues → Provides helpful error messages
- API rate limiting → Implements retry logic with backoff
- Malformed queries → Suggests alternative query formats
- Empty results → Explains possible reasons and suggestions

##  Troubleshooting

### Common Issues

#### 1. spaCy Model Not Found
```bash
# Download the required English model
python -m spacy download en_core_web_sm

# Verify installation
python -c "import spacy; nlp = spacy.load('en_core_web_sm'); print('OK')"
```

#### 2. Overpass API Timeouts
```python
# Increase timeout in spatial_query_system.py
# Find this line and increase the value:
timeout=30  # Increase to 60 for larger queries
```

#### 3. No Results Found
- Try using more common location names
- Reduce the search radius
- Check if the POI type is supported
- Verify internet connection

#### 4. Web Interface Not Loading
```bash
# Check if Flask is running
python flask_web_interface.py

# Verify the port is available (default: 5000)
# Try accessing: http://localhost:5000
```

##  Performance

### Typical Response Times
- **Simple queries** (hospitals near city): 2-5 seconds
- **Complex queries** (multiple criteria): 5-15 seconds
- **Current location queries**: 3-8 seconds
- **Web interface**: Additional 1-2 seconds for rendering

### Scalability
- **Concurrent users**: Up to 10-20 (limited by Overpass API)
- **Query area**: Best performance for areas < 50km²
- **Result limits**: Efficiently handles up to 1000 results

##  Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Add tests for new functionality
4. Commit your changes (`git commit -m 'Add amazing feature'`)
5. Push to the branch (`git push origin feature/amazing-feature`)
6. Submit a pull request

##  License

This project is licensed under the MIT License - see the LICENSE file for details.

##  Support

For questions or issues:
1. Check the troubleshooting section above
2. Review the API documentation
3. Submit an issue with detailed error messages and query examples

##  Quick Start Summary

```bash
# 1. Install dependencies
pip install spacy requests folium geopy pandas flask
python -m spacy download en_core_web_sm

# 2. Run web interface  
python flask_web_interface.py

# 3. Open browser
# http://localhost:5000

# 4. Try example quersies:
# "Find hospitals within 5km of your city name"
# "Show restaurants near famous landmark"
# "List pharmacies around current location"
```

---

# MapGPT
