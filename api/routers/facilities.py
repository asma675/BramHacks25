from fastapi import APIRouter, Query, HTTPException
from typing import Optional
from models.facility import (
    Facility,
    FacilityDetail,
    FacilityListResponse,
    EmissionsData,
    PollutantData,
    OBPSStatus,
)
from services.facilities_service import FacilitiesService

router = APIRouter(prefix="/api/facilities", tags=["facilities"])
facilities_service = FacilitiesService()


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

