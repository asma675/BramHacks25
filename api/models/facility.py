from pydantic import BaseModel
from typing import Optional, List


class Facility(BaseModel):
    id: str
    name: str
    latitude: float
    longitude: float
    province: str
    naics_code: str
    naics_description: str
    co2e_2023: float
    co2e_trend: Optional[List[float]] = None
    obps_covered: bool


class EmissionsData(BaseModel):
    year: int
    co2e: float
    yoy_change: Optional[float] = None
    is_anomaly: Optional[bool] = False


class PollutantData(BaseModel):
    nox: Optional[float] = None
    sox: Optional[float] = None
    pm25: Optional[float] = None
    vocs: Optional[float] = None


class OBPSStatus(BaseModel):
    covered: bool
    compliance_info: Optional[str] = None
    reporting_method: Optional[str] = None


class RegulatoryContext(BaseModel):
    ghgrp_method: str
    last_verification_date: str
    eccc_link: str


class FacilityDetail(Facility):
    emissions_history: List[EmissionsData]
    pollutants: PollutantData
    obps_status: OBPSStatus
    regulatory_context: RegulatoryContext


class FacilitySearchParams(BaseModel):
    q: Optional[str] = None
    province: Optional[str] = None
    naics: Optional[str] = None
    min_co2e: Optional[float] = None
    page: int = 1
    limit: int = 20


class FacilityListResponse(BaseModel):
    facilities: List[Facility]
    total: int
    page: int


class FacilityMapPoint(BaseModel):
    """Lightweight facility model for map rendering"""
    id: str
    name: str
    latitude: float
    longitude: float
    province: str
    co2e_2023: float


class FacilityCluster(BaseModel):
    """Aggregated facility cluster for low zoom levels"""
    latitude: float
    longitude: float
    facility_count: int
    total_co2e: float
    province: Optional[str] = None
