import json
import logging
import os
from typing import Any, Dict, List, Optional

import duckdb

log = logging.getLogger(__name__)

DB_PATH = "dataspace.duckdb"

FEDERATION_NODES: List[Dict[str, str]] = [
    {
        "node_id": "copernicus-dataspace",
        "name": "Copernicus Data Space Ecosystem",
        "base_url": "https://dataspace.copernicus.eu",
        "description": "Main access point for Sentinel missions",
    },
    {
        "node_id": "eumetsat-node",
        "name": "EUMETSAT Data Store",
        "base_url": "https://data.eumetsat.int",
        "description": "Meteorological satellite data and products",
    },
    {
        "node_id": "copernicus-ems-node",
        "name": "Copernicus EMS",
        "base_url": "https://emergency.copernicus.eu",
        "description": "Emergency mapping and crisis products",
    },
    {
        "node_id": "clms-node",
        "name": "Copernicus Land Monitoring Service",
        "base_url": "https://land.copernicus.eu",
        "description": "Land cover and geospatial reference data",
    },
]

VALID_REQUIREMENTS: Dict[str, str] = {
    "flood_detection": "Flood Detection",
    "flood_extent_assessment": "Flood Extent Assessment",
    "cloudy_conditions": "Cloudy Conditions",
    "night_operations": "Night Operations",
    "emergency_response": "Emergency Response",
}

_conn: Optional[duckdb.DuckDBPyConnection] = None


def get_connection() -> duckdb.DuckDBPyConnection:
    global _conn
    if _conn is None:
        _conn = duckdb.connect(DB_PATH)
    return _conn


def row_to_resource(row: tuple) -> Dict[str, Any]:
    """Convert a raw DuckDB row tuple (resources table) to a resource dict."""
    return {
        "id": row[0],
        "name": row[1],
        "provider": row[2],
        "federation_node": row[3],
        "sensor_type": row[4],
        "products": json.loads(row[5]),
        "spatial_resolution_m": row[6],
        "revisit_days": row[7],
        "temporal_coverage_start": row[8],
        "access_url": row[9],
        "access_type": row[10],
        "license": row[11],
        "operational_requirements": json.loads(row[12]),
        "strengths": json.loads(row[13]),
        "limitations": json.loads(row[14]),
        "description": row[15],
    }


def init_db() -> None:
    """Create the resources table and seed it from JSON if it is empty."""
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS resources (
            id                       VARCHAR PRIMARY KEY,
            name                     VARCHAR NOT NULL,
            provider                 VARCHAR NOT NULL,
            federation_node          VARCHAR NOT NULL,
            sensor_type              VARCHAR NOT NULL,
            products                 VARCHAR NOT NULL,
            spatial_resolution_m     INTEGER,
            revisit_days             INTEGER,
            temporal_coverage_start  VARCHAR,
            access_url               VARCHAR NOT NULL,
            access_type              VARCHAR NOT NULL,
            license                  VARCHAR NOT NULL,
            operational_requirements VARCHAR NOT NULL,
            strengths                VARCHAR NOT NULL,
            limitations              VARCHAR NOT NULL,
            description              VARCHAR NOT NULL
        )
    """)

    count = conn.execute("SELECT count(*) FROM resources").fetchone()[0]
    if count == 0:
        log.info("Empty database — loading seed data.")
        _seed_from_json(conn)


def _seed_from_json(conn: duckdb.DuckDBPyConnection) -> None:
    seed_path = os.path.join(os.path.dirname(__file__), "seed", "resources.json")
    with open(seed_path, encoding="utf-8") as f:
        resources = json.load(f)
    _insert_resources(conn, resources)
    log.info("Seeded %d resources from seed/resources.json.", len(resources))


def upsert_resources(resources: List[Dict[str, Any]]) -> None:
    """Insert or replace resources — used by fetchers to write live data."""
    _insert_resources(get_connection(), resources, upsert=True)


def _insert_resources(
    conn: duckdb.DuckDBPyConnection,
    resources: List[Dict[str, Any]],
    upsert: bool = False,
) -> None:
    verb = "INSERT OR REPLACE" if upsert else "INSERT"
    for r in resources:
        try:
            conn.execute(
                f"{verb} INTO resources VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    r["id"],
                    r["name"],
                    r["provider"],
                    r["federation_node"],
                    r["sensor_type"],
                    json.dumps(r["products"]),
                    r.get("spatial_resolution_m"),
                    r.get("revisit_days"),
                    r.get("temporal_coverage_start"),
                    r["access_url"],
                    r["access_type"],
                    r["license"],
                    json.dumps(r["operational_requirements"]),
                    json.dumps(r["strengths"]),
                    json.dumps(r["limitations"]),
                    r["description"],
                ],
            )
        except Exception as exc:
            log.error("Failed to upsert resource '%s': %s", r.get("id"), exc)
