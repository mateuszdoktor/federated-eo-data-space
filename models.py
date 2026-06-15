from typing import Dict, List, Optional

from pydantic import BaseModel


class Resource(BaseModel):
    id: str
    name: str
    provider: str
    federation_node: str
    sensor_type: str
    products: List[str]
    spatial_resolution_m: Optional[int] = None
    revisit_days: Optional[int] = None
    temporal_coverage_start: Optional[str] = None
    access_url: str
    access_type: str
    license: str
    operational_requirements: List[str]
    strengths: List[str]
    limitations: List[str]
    description: str


class Provider(BaseModel):
    node_id: str
    name: str
    base_url: str
    description: str
    resources: List[Resource]
    resource_count: int


class SearchResult(BaseModel):
    resource: Resource
    matched_fields: List[str]


class CompareResult(BaseModel):
    resources: List[Resource]
    capability_matrix: Dict[str, List[str]]
    summary: str


class RecommendResult(BaseModel):
    resource: Resource
    score: int
    matched_requirements: List[str]
    missing_requirements: List[str]


class RequirementInfo(BaseModel):
    requirement_id: str
    label: str
    resources: List[Resource]
    resource_count: int


class HealthResponse(BaseModel):
    status: str
    resources_count: int
