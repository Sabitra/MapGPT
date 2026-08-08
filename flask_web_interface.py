
#!/usr/bin/env python3
"""
Web Interface for Natural Language Spatial Query System
Flask-based web interface for the MapGPT system

Author: Based on user requirements
Dependencies: flask, spatial_query_system module
"""

from flask import Flask, render_template, request, jsonify, send_file
import json
import os
from datetime import datetime

# Import our spatial query system
try:
    from spatial_query_system import SpatialQuerySystem
except ImportError:
    print("Please ensure spatial_query_system.py is in the same directory")

app = Flask(__name__)

# Initialize the spatial query system
spatial_system = SpatialQuerySystem()

@app.route('/')
def index():
    """Main page with query interface"""
    return render_template('index.html')

@app.route('/api/query', methods=['POST'])
def api_query():
    """API endpoint for processing spatial queries"""
    try:
        data = request.get_json()
        query = data.get('query', '')

        if not query:
            return jsonify({'error': 'No query provided'}), 400

        # Process the query
        results, map_obj = spatial_system.process_query(query)

        # Save map to temporary file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        map_filename = f"map_{timestamp}.html"
        map_path = os.path.join('static', 'maps', map_filename)

        # Ensure directory exists
        os.makedirs(os.path.dirname(map_path), exist_ok=True)

        if map_obj:
            map_obj.save(map_path)

        # Convert results to JSON-serializable format
        results_data = []
        for result in results:
            results_data.append({
                'name': result.name,
                'lat': result.lat,
                'lon': result.lon,
                'poi_type': result.poi_type,
                'distance': round(result.distance_from_center, 2),
                'additional_info': result.additional_info or {}
            })

        response = {
            'query': query,
            'results_count': len(results_data),
            'results': results_data[:20],  # Limit to 20 results
            'map_url': f'/static/maps/{map_filename}' if map_obj else None,
            'timestamp': timestamp
        }

        return jsonify(response)

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/examples')
def api_examples():
    """Get example queries"""
    examples = [
        "Find hospitals within 5km of New York",
        "Show restaurants near London", 
        "List pharmacies within 2 miles of current location",
        "What banks are close to Mumbai?",
        "Display all schools around Tokyo within 3km",
        "Find gas stations near San Francisco",
        "Show hotels within 1km of Paris",
        "List cafes around current location"
    ]

    return jsonify({'examples': examples})

@app.route('/map/<filename>')
def serve_map(filename):
    """Serve generated map files"""
    map_path = os.path.join('static', 'maps', filename)
    if os.path.exists(map_path):
        return send_file(map_path)
    return "Map not found", 404

if __name__ == '__main__':
    # Create necessary directories
    os.makedirs('static/maps', exist_ok=True)
    os.makedirs('templates', exist_ok=True)

    # Run the Flask app
    app.run(debug=True, host='0.0.0.0', port=5000)
