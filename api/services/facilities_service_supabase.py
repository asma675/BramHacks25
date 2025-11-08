"""
Facilities Service using Supabase PostgreSQL
Replaces the mock data implementation
"""
from typing import List, Optional, Tuple
from models.facility import (
    Facility,
    FacilityDetail,
    EmissionsData,
    PollutantData,
    OBPSStatus,
    RegulatoryContext,
)
from lib.supabase_client import get_supabase_client


class FacilitiesServiceSupabase:
    """Service for facility data using Supabase"""
    
    def __init__(self):
        self.supabase = get_supabase_client()
    
    def get_all_facilities(
        self,
        province: Optional[str] = None,
        naics: Optional[str] = None,
        min_co2e: Optional[float] = None,
        page: int = 1,
        limit: int = 20,
    ) -> Tuple[List[Facility], int]:
        """Get paginated list of facilities with filters"""
        
        # Build query with latest emissions (2023)
        query = (
            self.supabase.table("facilities")
            .select("*, emissions!inner(year, co2e_tonnes)", count="exact")
            .eq("emissions.year", 2023)
        )
        
        # Apply filters
        if province:
            query = query.eq("province", province)
        if naics:
            query = query.like("naics_code", f"{naics}%")
        if min_co2e:
            query = query.gte("emissions.co2e_tonnes", min_co2e)
        
        # Pagination
        start = (page - 1) * limit
        end = start + limit - 1
        query = query.range(start, end)
        
        response = query.execute()
        
        facilities = [self._transform_facility(f) for f in response.data]
        
        # Sort by emissions (since we can't use foreign_table ordering)
        facilities.sort(key=lambda f: f.co2e_2023, reverse=True)
        
        total = response.count or 0
        
        return facilities, total
    
    def search_facilities(self, search_query: str) -> List[Facility]:
        """Search facilities by name or ID"""
        response = (
            self.supabase.table("facilities")
            .select("*, emissions!inner(year, co2e_tonnes)")
            .eq("emissions.year", 2023)
            .or_(f"name.ilike.%{search_query}%,id.ilike.%{search_query}%")
            .limit(10)
            .execute()
        )
        
        return [self._transform_facility(f) for f in response.data]
    
    def get_facility_by_id(self, facility_id: str) -> Optional[FacilityDetail]:
        """Get detailed facility information"""
        response = (
            self.supabase.table("facilities")
            .select(
                "*, "
                "emissions(year, co2e_tonnes, yoy_change, is_anomaly), "
                "pollutants(year, nox, sox, pm25, vocs)"
            )
            .eq("id", facility_id)
            .single()
            .execute()
        )
        
        if not response.data:
            return None
        
        return self._transform_facility_detail(response.data)
    
    def _transform_facility(self, data: dict) -> Facility:
        """Transform Supabase row to Facility model"""
        # Extract latest emissions from joined data
        emissions_2023 = data.get("emissions", [{}])[0] if isinstance(data.get("emissions"), list) else data.get("emissions", {})
        co2e_2023 = emissions_2023.get("co2e_tonnes", 0)
        
        # Get 5-year trend if available (fetch separately for performance)
        co2e_trend = self._get_emissions_trend(data["id"])
        
        return Facility(
            id=data["id"],
            name=data["name"],
            latitude=data["latitude"],
            longitude=data["longitude"],
            province=data["province"],
            naics_code=data["naics_code"],
            naics_description=data.get("naics_description", ""),
            co2e_2023=co2e_2023,
            co2e_trend=co2e_trend,
            obps_covered=data.get("obps_covered", False),
        )
    
    def _get_emissions_trend(self, facility_id: str) -> List[float]:
        """Get 5-year emissions trend for sparkline"""
        response = (
            self.supabase.table("emissions")
            .select("year, co2e_tonnes")
            .eq("facility_id", facility_id)
            .gte("year", 2019)
            .lte("year", 2023)
            .order("year")
            .execute()
        )
        
        return [e["co2e_tonnes"] for e in response.data]
    
    def _transform_facility_detail(self, data: dict) -> FacilityDetail:
        """Transform Supabase row to FacilityDetail model"""
        # Extract emissions history
        emissions_data = data.get("emissions", [])
        if not isinstance(emissions_data, list):
            emissions_data = [emissions_data] if emissions_data else []
        
        emissions_history = [
            EmissionsData(
                year=e["year"],
                co2e=e["co2e_tonnes"],
                yoy_change=e.get("yoy_change"),
                is_anomaly=e.get("is_anomaly", False),
            )
            for e in sorted(emissions_data, key=lambda x: x["year"])
        ]
        
        # Extract pollutants (latest year)
        pollutants_data = data.get("pollutants", [])
        if isinstance(pollutants_data, list) and len(pollutants_data) > 0:
            latest_pollutants = pollutants_data[-1]
        elif isinstance(pollutants_data, dict):
            latest_pollutants = pollutants_data
        else:
            # Generate mock pollutants if not available
            latest_pollutants = self._generate_mock_pollutants(data["id"])
        
        pollutants = PollutantData(
            nox=latest_pollutants.get("nox", 0),
            sox=latest_pollutants.get("sox", 0),
            pm25=latest_pollutants.get("pm25", 0),
            vocs=latest_pollutants.get("vocs", 0),
        )
        
        # OBPS status
        obps_status = OBPSStatus(
            covered=data.get("obps_covered", False),
            compliance_info=(
                "Offset credits can be used for compliance under OBPS rules (Section 12)."
                if data.get("obps_covered")
                else "Voluntary market only."
            ),
            reporting_method="Tier 3 - Continuous Emissions Monitoring",
        )
        
        # Regulatory context
        regulatory_context = RegulatoryContext(
            ghgrp_method="Tier 3 - Continuous Emissions Monitoring",
            last_verification_date="2023-12-15",
            eccc_link="https://www.canada.ca/en/environment-climate-change/services/climate-change/greenhouse-gas-emissions/facility-reporting.html",
        )
        
        # Get latest CO2e for the base Facility fields
        co2e_2023 = next(
            (e["co2e"] for e in emissions_history if e.year == 2023),
            emissions_history[-1]["co2e"] if emissions_history else 0
        )
        
        co2e_trend = [e.co2e for e in emissions_history]
        
        return FacilityDetail(
            id=data["id"],
            name=data["name"],
            latitude=data["latitude"],
            longitude=data["longitude"],
            province=data["province"],
            naics_code=data["naics_code"],
            naics_description=data.get("naics_description", ""),
            co2e_2023=co2e_2023,
            co2e_trend=co2e_trend,
            obps_covered=data.get("obps_covered", False),
            emissions_history=emissions_history,
            pollutants=pollutants,
            obps_status=obps_status,
            regulatory_context=regulatory_context,
        )
    
    def _generate_mock_pollutants(self, facility_id: str) -> dict:
        """Generate mock pollutants if NPRI data not available"""
        # Get facility's latest emissions to scale pollutants
        response = (
            self.supabase.table("emissions")
            .select("co2e_tonnes")
            .eq("facility_id", facility_id)
            .eq("year", 2023)
            .single()
            .execute()
        )
        
        if response.data:
            scale = response.data["co2e_tonnes"] / 1000000
        else:
            scale = 1
        
        return {
            "nox": scale * 800,
            "sox": scale * 600,
            "pm25": scale * 200,
            "vocs": scale * 150,
        }


def load_mock_protected_areas():
    """Load mock protected areas for testing"""
    supabase = get_supabase_client()
    
    mock_areas = [
        {
            "cpcad_id": "CPCAD-AB-001",
            "name": "Wood Buffalo National Park",
            "designation_type": "National Park",
            "iucn_category": "II",
            "managing_body": "Parks Canada",
            "area_km2": 44807.0,
        },
        {
            "cpcad_id": "CPCAD-ON-001",
            "name": "Killarney Provincial Park",
            "designation_type": "Provincial Park",
            "iucn_category": "II",
            "managing_body": "Ontario Parks",
            "area_km2": 485.0,
        },
        {
            "cpcad_id": "CPCAD-SK-001",
            "name": "Grasslands National Park",
            "designation_type": "National Park",
            "iucn_category": "II",
            "managing_body": "Parks Canada",
            "area_km2": 907.0,
        },
        {
            "cpcad_id": "CPCAD-QC-001",
            "name": "Saguenay-St. Lawrence Marine Park",
            "designation_type": "National Marine Conservation Area",
            "iucn_category": "II",
            "managing_body": "Parks Canada",
            "area_km2": 1245.0,
        },
    ]
    
    print("📦 Loading mock protected areas...")
    
    try:
        supabase.table("protected_areas").upsert(mock_areas, on_conflict="cpcad_id").execute()
        print(f"✅ Loaded {len(mock_areas)} protected areas")
        print("\n⚠️  Note: Mock data does not include geometry polygons")
        print("   For spatial queries, download real CPCAD GeoJSON")
    except Exception as e:
        print(f"❌ Error loading mock data: {e}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Load CPCAD protected areas into Supabase")
    parser.add_argument(
        "--geojson",
        type=str,
        default="data/cpcad_canada.geojson",
        help="Path to CPCAD GeoJSON file"
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Load mock data instead of GeoJSON"
    )
    
    args = parser.parse_args()
    
    if args.mock:
        load_mock_protected_areas()
    else:
        load_cpcad_data(args.geojson)

