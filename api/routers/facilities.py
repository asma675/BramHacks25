from fastapi import APIRouter, Query, HTTPException
from typing import Optional, List
import httpx
import os
from models.facility import (
    Facility,
    FacilityDetail,
    FacilityListResponse,
    FacilityMapPoint,
    FacilityCluster,
    EmissionsData,
    PollutantData,
    OBPSStatus,
)
from services.facilities_service import FacilitiesService
from services.geospatial_service import GeospatialService


router = APIRouter(prefix="/api/facilities", tags=["facilities"])
facilities_service = FacilitiesService()
geo_service = GeospatialService()

# Native Land Digital API configuration
NATIVE_LAND_API_KEY = os.getenv("NATIVE_LAND_API_KEY", "")

@router.get("", response_model=FacilityListResponse)
async def get_facilities(
    q: Optional[str] = Query(None, description="Search query"),
    province: Optional[str] = Query(None, description="Province code"),
    naics: Optional[str] = Query(None, description="NAICS code prefix"),
    min_co2e: Optional[float] = Query(None, description="Minimum CO2e emissions"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
):
    """Get list of facilities with optional filters"""
    facilities, total = facilities_service.get_all_facilities(
        province=province,
        naics=naics,
        min_co2e=min_co2e,
        page=page,
        limit=limit,
    )

    return FacilityListResponse(facilities=facilities, total=total, page=page)


@router.get("/search")
async def search_facilities(
    q: str = Query(..., description="Search query for facility name or ID"),
) -> list[Facility]:
    """Search facilities by name or ID"""
    return facilities_service.search_facilities(q)


def normalize_longitude(lng: float) -> float:
    """Normalize longitude to -180 to 180 range"""
    while lng > 180:
        lng -= 360
    while lng < -180:
        lng += 360
    return lng


@router.get("/map", response_model=List[FacilityMapPoint])
async def get_facilities_for_map(
    bounds: str = Query(..., description="Bounding box: minLng,minLat,maxLng,maxLat"),
    limit: int = Query(1000, ge=1, le=2000, description="Maximum facilities to return"),
):
    """
    Get facilities within viewport bounds for map rendering.
    Returns lightweight facility data optimized for performance.
    """
    try:
        coords = [float(x.strip()) for x in bounds.split(",")]
        if len(coords) != 4:
            raise ValueError("Must provide exactly 4 coordinates")
        
        min_lng, min_lat, max_lng, max_lat = coords
        
        # Normalize wrapped longitude values (e.g., when map wraps around)
        min_lng = normalize_longitude(min_lng)
        max_lng = normalize_longitude(max_lng)
        
        # Clamp latitude to valid range
        min_lat = max(-90, min(90, min_lat))
        max_lat = max(-90, min(90, max_lat))
        
        # Handle edge case where normalization results in min > max (crosses antimeridian)
        # For simplicity, if this happens, query the full longitude range for Canada
        if min_lng >= max_lng:
            min_lng = -180
            max_lng = 180
        
        # Validate bounds after normalization
        if min_lat >= max_lat:
            raise ValueError("Invalid bounds: min latitude must be less than max latitude")
        
        return facilities_service.get_facilities_in_bounds(
            bounds=(min_lng, min_lat, max_lng, max_lat),
            limit=limit
        )
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid bounds format: {str(e)}. Expected: minLng,minLat,maxLng,maxLat"
        )


@router.get("/clusters", response_model=List[FacilityCluster])
async def get_facility_clusters(
    bounds: str = Query(..., description="Bounding box: minLng,minLat,maxLng,maxLat"),
    zoom: int = Query(..., ge=1, le=12, description="Zoom level for cluster aggregation"),
):
    """
    Get aggregated facility clusters for low zoom levels.
    Returns grouped facilities with summed emissions.
    """
    try:
        coords = [float(x.strip()) for x in bounds.split(",")]
        if len(coords) != 4:
            raise ValueError("Must provide exactly 4 coordinates")
        
        min_lng, min_lat, max_lng, max_lat = coords
        
        # Normalize wrapped longitude values
        min_lng = normalize_longitude(min_lng)
        max_lng = normalize_longitude(max_lng)
        
        # Clamp latitude to valid range
        min_lat = max(-90, min(90, min_lat))
        max_lat = max(-90, min(90, max_lat))
        
        # Handle edge case where normalization results in min > max
        if min_lng >= max_lng:
            min_lng = -180
            max_lng = 180
        
        return facilities_service.get_facility_clusters(
            bounds=(min_lng, min_lat, max_lng, max_lat),
            zoom_level=zoom
        )
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid bounds format: {str(e)}. Expected: minLng,minLat,maxLng,maxLat"
        )


@router.get("/{facility_id}/cpcad-proximity")
async def check_cpcad_proximity(
    facility_id: str,
    buffer_km: float = Query(5.0, ge=0.1, le=50, description="Buffer distance in km")
):
    """Check if facility is within specified distance of CPCAD protected areas"""
    facility = facilities_service.get_facility_by_id(facility_id)
    if not facility:
        raise HTTPException(status_code=404, detail="Facility not found")
    
    # Call geospatial service to check proximity
    protected_areas = geo_service.get_protected_areas_in_buffer(
        latitude=facility.latitude,
        longitude=facility.longitude,
        buffer_km=buffer_km
    )
    
    return {
        "facility_id": facility_id,
        "buffer_km": buffer_km,
        "near_protected_area": len(protected_areas) > 0,
        "protected_areas_count": len(protected_areas),
        "nearest_areas": protected_areas[:3] if protected_areas else []
    }


@router.get("/{facility_id}/indigenous-check")
async def check_indigenous_territories(facility_id: str):
    """Check if facility intersects with indigenous territories using Native Land Digital API"""
    facility = facilities_service.get_facility_by_id(facility_id)
    if not facility:
        raise HTTPException(status_code=404, detail="Facility not found")
    
    if not NATIVE_LAND_API_KEY:
        # Fallback if API key not configured
        return {
            "facility_id": facility_id,
            "has_indigenous_overlap": False,
            "territories": [],
            "treaties": [],
            "consultation_required": False,
            "error": "Native Land API key not configured"
        }
    
    # Call Native Land Digital API
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://native-land.ca/api/index.php",
                params={
                    "maps": "territories,treaties",
                    "position": f"{facility.latitude},{facility.longitude}",
                    "key": NATIVE_LAND_API_KEY
                },
                timeout=10.0
            )
            
            if response.status_code == 200:
                data = response.json()
                
                return {
                    "facility_id": facility_id,
                    "has_indigenous_overlap": len(data) > 0,
                    "territories": data.get("territories", []),
                    "treaties": data.get("treaties", []),
                    "consultation_required": len(data) > 0,
                    "details": data
                }
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail="Failed to check indigenous territories"
                )
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Native Land API timeout")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error checking indigenous territories: {str(e)}")


@router.get("/top-polluters", response_model=List[Facility])
async def get_top_polluters(
    limit: int = Query(5, ge=1, le=20, description="Number of top polluters to return"),
    year: int = Query(2023, description="Year to filter by"),
):
    """
    Get top polluting facilities by CO2e emissions
    Returns facilities with highest emissions for quick access
    """
    return facilities_service.get_top_polluters(limit=limit, year=year)


@router.get("/{facility_id}", response_model=FacilityDetail)
async def get_facility(facility_id: str):
    """Get detailed facility information"""
    facility = facilities_service.get_facility_by_id(facility_id)
    if not facility:
        raise HTTPException(status_code=404, detail="Facility not found")
    return facility


@router.get("/{facility_id}/emissions-history", response_model=list[EmissionsData])
async def get_emissions_history(facility_id: str):
    """Get emissions history for a facility"""
    facility = facilities_service.get_facility_by_id(facility_id)
    if not facility:
        raise HTTPException(status_code=404, detail="Facility not found")
    return facility.emissions_history


@router.get("/{facility_id}/pollutants", response_model=PollutantData)
async def get_pollutants(facility_id: str):
    """Get pollutant data for a facility"""
    facility = facilities_service.get_facility_by_id(facility_id)
    if not facility:
        raise HTTPException(status_code=404, detail="Facility not found")
    return facility.pollutants


@router.get("/{facility_id}/obps-status", response_model=OBPSStatus)
async def get_obps_status(facility_id: str):
    """Get OBPS compliance status for a facility"""
    facility = facilities_service.get_facility_by_id(facility_id)
    if not facility:
        raise HTTPException(status_code=404, detail="Facility not found")
    return facility.obps_status

