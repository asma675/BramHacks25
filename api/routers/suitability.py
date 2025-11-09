from fastapi import APIRouter, HTTPException, Query
from typing import List
from models.suitability import (
    SuitabilityAnalysisRequest,
    SuitabilityAnalysisResponse,
    ProtectedArea,
    ShapFeature,
)
from services.facilities_service import FacilitiesService
from services.suitability_scorer import SuitabilityScorer
from services.geospatial_service import GeospatialService

router = APIRouter(prefix="/api", tags=["suitability"])
facilities_service = FacilitiesService()
suitability_scorer = SuitabilityScorer()
geo_service = GeospatialService()


@router.post("/suitability/analyze", response_model=SuitabilityAnalysisResponse)
async def analyze_suitability(request: SuitabilityAnalysisRequest):
    """
    Analyze suitability for offset projects within buffer zone
    Returns ranked polygons with credit estimates
    """
    # Get facility
    facility = facilities_service.get_facility_by_id(request.facility_id)
    if not facility:
        raise HTTPException(status_code=404, detail="Facility not found")

    # Generate polygons (pass facility_id for PostGIS integration)
    polygons = suitability_scorer.generate_polygons(
        facility_lat=facility.latitude,
        facility_lng=facility.longitude,
        buffer_km=request.buffer_km,
        project_type=request.project_type,
        constraints=request.constraints,
        num_polygons=15,  # Generate 15 candidate sites
        facility_id=facility.id,  # Pass for PostGIS queries
    )

    # Calculate totals
    total_area = sum(p.area_ha for p in polygons)
    avg_suitability = sum(p.suitability_score for p in polygons) / len(polygons)

    return SuitabilityAnalysisResponse(
        polygons=polygons,
        total_area_ha=total_area,
        avg_suitability=avg_suitability,
    )


@router.get("/suitability/polygon/{polygon_id}/thumbnail")
async def get_polygon_thumbnail(polygon_id: str) -> dict:
    """Get thumbnail image URL for a polygon"""
    # Mock response - would generate actual thumbnail in production
    return {
        "thumbnail_url": f"https://api.mapbox.com/styles/v1/mapbox/satellite-v9/static/[{polygon_id}]/400x400?access_token=placeholder"
    }


@router.get("/suitability/shap-features/{polygon_id}", response_model=List[ShapFeature])
async def get_shap_features(polygon_id: str):
    """Get SHAP feature importance for a polygon"""
    # Mock response - would calculate actual SHAP values in production
    return [
        ShapFeature(name="NDVI", value=0.45, impact=0.4),
        ShapFeature(name="No CPCAD", value=1.0, impact=0.3),
        ShapFeature(name="Distance from facility", value=12.5, impact=-0.1),
    ]


@router.get("/protected-areas", response_model=List[ProtectedArea])
async def get_protected_areas(
    bounds: str = Query(..., description="Bounding box as minLng,minLat,maxLng,maxLat")
):
    """Get protected areas within bounding box"""
    try:
        coords = [float(x) for x in bounds.split(",")]
        if len(coords) != 4:
            raise ValueError()
    except:
        raise HTTPException(
            status_code=400, detail="Invalid bounds format. Use: minLng,minLat,maxLng,maxLat"
        )

    return geo_service.get_protected_areas_in_bounds(tuple(coords))

