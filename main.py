import asyncio
import logging
from contextlib import asynccontextmanager
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Query

from database import (
    FEDERATION_NODES,
    VALID_REQUIREMENTS,
    get_connection,
    init_db,
    row_to_resource,
)
from fetchers import run_all_fetchers
from models import (
    CompareResult,
    HealthResponse,
    Provider,
    RecommendResult,
    RequirementInfo,
    Resource,
    SearchResult,
)

log = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create table and seed from JSON if the database is empty
    init_db()
    # Fetch live metadata from providers (CDSE STAC) and update the catalogue.
    # Falls back silently to seed data if the network is unreachable.
    try:
        await asyncio.wait_for(asyncio.to_thread(run_all_fetchers), timeout=15.0)
    except asyncio.TimeoutError:
        log.warning("Provider fetch timed out at startup — serving seed data.")
    yield


app = FastAPI(
    title="Federated EO Data Space",
    description=(
        "Metadata catalogue for Earth Observation resources supporting "
        "flood monitoring and early warning activities. "
        "Sentinel-1/2/3 metadata is fetched from the live Copernicus STAC API "
        "at startup; other providers use curated enrichment data."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


# ---------------------------------------------------------------------------
# GET /health
# ---------------------------------------------------------------------------


@app.get(
    "/health",
    response_model=HealthResponse,
    summary="Health check",
    tags=["System"],
)
def health() -> HealthResponse:
    conn = get_connection()
    count = conn.execute("SELECT count(*) FROM resources").fetchone()[0]
    return HealthResponse(status="ok", resources_count=count)


# ---------------------------------------------------------------------------
# GET /resources
# ---------------------------------------------------------------------------


@app.get(
    "/resources",
    response_model=List[Resource],
    summary="List all resources with optional filters",
    tags=["Resources"],
)
def list_resources(
    provider: Optional[str] = Query(None, description="Filter by provider name (partial, case-insensitive)"),
    requirement: Optional[str] = Query(None, description="Filter by operational requirement ID"),
    sensor_type: Optional[str] = Query(None, description="Filter by sensor type (partial, case-insensitive)"),
    federation_node: Optional[str] = Query(None, description="Filter by federation node ID"),
    access_type: Optional[str] = Query(None, description="Filter by access type (e.g. 'open', 'registration')"),
) -> List[Resource]:
    conn = get_connection()
    query = "SELECT * FROM resources WHERE 1=1"
    params: list = []

    if provider:
        query += " AND LOWER(provider) LIKE LOWER(?)"
        params.append(f"%{provider}%")

    if requirement:
        query += " AND operational_requirements LIKE ?"
        params.append(f"%{requirement}%")

    if sensor_type:
        query += " AND LOWER(sensor_type) LIKE LOWER(?)"
        params.append(f"%{sensor_type}%")

    if federation_node:
        query += " AND federation_node = ?"
        params.append(federation_node)

    if access_type:
        query += " AND access_type = ?"
        params.append(access_type)

    rows = conn.execute(query, params).fetchall()
    return [Resource(**row_to_resource(r)) for r in rows]


# ---------------------------------------------------------------------------
# GET /resources/{id}
# ---------------------------------------------------------------------------


@app.get(
    "/resources/{resource_id}",
    response_model=Resource,
    summary="Get a single resource by ID",
    tags=["Resources"],
)
def get_resource(resource_id: str) -> Resource:
    conn = get_connection()
    row = conn.execute("SELECT * FROM resources WHERE id = ?", [resource_id]).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail=f"Resource '{resource_id}' not found")
    return Resource(**row_to_resource(row))


# ---------------------------------------------------------------------------
# GET /providers
# ---------------------------------------------------------------------------


@app.get(
    "/providers",
    response_model=List[Provider],
    summary="List all federation nodes with their resources",
    tags=["Providers"],
)
def list_providers() -> List[Provider]:
    conn = get_connection()
    result: List[Provider] = []

    for node in FEDERATION_NODES:
        rows = conn.execute(
            "SELECT * FROM resources WHERE federation_node = ?", [node["node_id"]]
        ).fetchall()
        resources = [Resource(**row_to_resource(r)) for r in rows]
        result.append(
            Provider(
                node_id=node["node_id"],
                name=node["name"],
                base_url=node["base_url"],
                description=node["description"],
                resources=resources,
                resource_count=len(resources),
            )
        )

    return result


# ---------------------------------------------------------------------------
# GET /search
# ---------------------------------------------------------------------------


@app.get(
    "/search",
    response_model=List[SearchResult],
    summary="Free-text search across resource metadata",
    tags=["Search"],
)
def search_resources(
    q: str = Query(..., description="Search term matched against name, description, strengths, limitations, products"),
) -> List[SearchResult]:
    conn = get_connection()
    rows = conn.execute("SELECT * FROM resources").fetchall()

    results: List[SearchResult] = []
    term = q.lower()

    for row in rows:
        resource = row_to_resource(row)
        matched_fields: List[str] = []

        searchable = {
            "name": resource["name"],
            "description": resource["description"],
            "strengths": " ".join(resource["strengths"]),
            "limitations": " ".join(resource["limitations"]),
            "products": " ".join(resource["products"]),
        }

        for field, value in searchable.items():
            if term in value.lower():
                matched_fields.append(field)

        if matched_fields:
            results.append(
                SearchResult(resource=Resource(**resource), matched_fields=matched_fields)
            )

    return results


# ---------------------------------------------------------------------------
# GET /compare
# ---------------------------------------------------------------------------


@app.get(
    "/compare",
    response_model=CompareResult,
    summary="Side-by-side comparison of 2–4 resources",
    tags=["Analysis"],
)
def compare_resources(
    ids: str = Query(..., description="Comma-separated resource IDs (2–4)"),
) -> CompareResult:
    id_list = [i.strip() for i in ids.split(",") if i.strip()]

    if len(id_list) < 2:
        raise HTTPException(status_code=400, detail="Provide at least 2 resource IDs")
    if len(id_list) > 4:
        raise HTTPException(status_code=400, detail="Provide at most 4 resource IDs")

    conn = get_connection()
    resources: List[Resource] = []

    for rid in id_list:
        row = conn.execute("SELECT * FROM resources WHERE id = ?", [rid]).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail=f"Resource '{rid}' not found")
        resources.append(Resource(**row_to_resource(row)))

    capability_matrix = {
        req: [r.id for r in resources if req in r.operational_requirements]
        for req in VALID_REQUIREMENTS
    }

    return CompareResult(
        resources=resources,
        capability_matrix=capability_matrix,
        summary=_build_comparison_summary(resources),
    )


def _build_comparison_summary(resources: List[Resource]) -> str:
    parts: List[str] = []
    for r in resources:
        res = f"{r.spatial_resolution_m}m" if r.spatial_resolution_m else "variable resolution"
        rev = f"{r.revisit_days}-day revisit" if r.revisit_days else "on-demand/continuous"
        parts.append(
            f"{r.name} ({r.sensor_type}, {res}, {rev}, "
            f"covers {len(r.operational_requirements)} requirement(s))"
        )
    return f"Comparing {len(resources)} resource(s): " + "; ".join(parts) + "."


# ---------------------------------------------------------------------------
# GET /recommend
# ---------------------------------------------------------------------------


@app.get(
    "/recommend",
    response_model=List[RecommendResult],
    summary="Recommend resources ranked by operational requirement coverage",
    tags=["Analysis"],
)
def recommend_resources(
    requirements: str = Query(..., description="Comma-separated operational requirement IDs"),
) -> List[RecommendResult]:
    req_list = [r.strip() for r in requirements.split(",") if r.strip()]

    invalid = [r for r in req_list if r not in VALID_REQUIREMENTS]
    if invalid:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Invalid requirement identifier(s)",
                "invalid": invalid,
                "valid_values": list(VALID_REQUIREMENTS.keys()),
            },
        )

    conn = get_connection()
    rows = conn.execute("SELECT * FROM resources").fetchall()

    results: List[RecommendResult] = []
    for row in rows:
        resource = Resource(**row_to_resource(row))
        matched = [r for r in req_list if r in resource.operational_requirements]
        missing = [r for r in req_list if r not in resource.operational_requirements]
        if matched:
            results.append(
                RecommendResult(
                    resource=resource,
                    score=len(matched),
                    matched_requirements=matched,
                    missing_requirements=missing,
                )
            )

    results.sort(key=lambda x: x.score, reverse=True)
    return results


# ---------------------------------------------------------------------------
# GET /requirements
# ---------------------------------------------------------------------------


@app.get(
    "/requirements",
    response_model=List[RequirementInfo],
    summary="List all valid operational requirement identifiers",
    tags=["Resources"],
)
def list_requirements() -> List[RequirementInfo]:
    conn = get_connection()
    rows = conn.execute("SELECT * FROM resources").fetchall()
    all_resources = [Resource(**row_to_resource(r)) for r in rows]

    return [
        RequirementInfo(
            requirement_id=req_id,
            label=label,
            resources=[r for r in all_resources if req_id in r.operational_requirements],
            resource_count=sum(1 for r in all_resources if req_id in r.operational_requirements),
        )
        for req_id, label in VALID_REQUIREMENTS.items()
    ]
