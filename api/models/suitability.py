from pydantic import BaseModel
from typing import List, Literal, Optional, Dict, Any


ProjectType = Literal["reforestation", "wetland", "grassland"]


class Constraints(BaseModel):
    exclude_cpcad: bool = True
    water_buffer: bool = False
    slope_limit: bool = False
    exclude_infrastructure: bool = False
    warn_indigenous: bool = True


class ShapFeature(BaseModel):
    name: str
    value: float
    impact: float  # -1 to 1


class SuitabilityPolygon(BaseModel):
    id: str
    area_ha: float
    suitability_score: float
    est_credits_low: float
    est_credits_mid: float
    est_credits_high: float
    geometry: Dict[str, Any]  # GeoJSON Polygon
    constraints_warnings: List[str]
    shap_features: List[ShapFeature]
    thumbnail_url: Optional[str] = None


class SuitabilityAnalysisRequest(BaseModel):
    facility_id: str
    buffer_km: float
    project_type: ProjectType
    constraints: Constraints


class SuitabilityAnalysisResponse(BaseModel):
    polygons: List[SuitabilityPolygon]
    total_area_ha: float
    avg_suitability: float


class ProtectedArea(BaseModel):
    id: str
    name: str
    type: str
    geometry: Dict[str, Any]  # GeoJSON Polygon or MultiPolygon

