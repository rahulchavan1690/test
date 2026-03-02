import json
import requests
import os

# Configuration
MARQUEZ_URL = "http://localhost:5000/api/v1/lineage"
JSON_FILE_PATH = "your_file.json"  # Replace with your actual file name

def emit_events():
    if not os.path.exists(JSON_FILE_PATH):
        print(f"Error: {JSON_FILE_PATH} not found.")
        return

    with open(JSON_FILE_PATH, 'r') as f:
        try:
            # OpenLineage files often contain multiple events (one per line or as a list)
            data = json.load(f)
            
            # If the file is a single event, wrap it in a list
            events = data if isinstance(data, list) else [data]
            
            def ensure_schema_facets(dataset):
                """Make sure the schema facet has required fields for Marquez/OpenLineage."""
                facets = dataset.get('facets', {})
                schema = facets.get('schema')
                if isinstance(schema, dict):
                    # add defaults if missing
                    schema.setdefault('_schemaURL',
                        'https://openlineage.io/spec/1-0-0/OpenLineage.json#/$defs/SchemaDatasetFacet')
                    schema.setdefault('_producer',
                        'https://github.com/OpenLineage/OpenLineage/blob/v1-0-0/client-python')

            for event in events:
                # enrich inputs and outputs if needed
                for side in ('inputs', 'outputs'):
                    for ds in event.get(side, []):
                        ensure_schema_facets(ds)

                response = requests.post(
                    MARQUEZ_URL,
                    json=event,
                    headers={"Content-Type": "application/json"}
                )
                
                if response.status_code in [200, 201, 204]:
                    print(f"Successfully emitted event: {event.get('eventType', 'UNKNOWN')}")
                else:
                    print(f"Failed to emit event. Status: {response.status_code}, Response: {response.text}")
                    
        except json.JSONDecodeError:
            # Handle files that are Newline Delimited JSON (NDJSON)
            f.seek(0)
            for line in f:
                if line.strip():
                    event = json.loads(line)
                    response = requests.post(MARQUEZ_URL, json=event)
                    print(f"Emitted NDJSON event: {response.status_code}")

if __name__ == "__main__":
    emit_events()