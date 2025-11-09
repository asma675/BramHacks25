"""
Facilities Service using Supabase PostgreSQL
"""
from typing import List, Optional, Tuple
from models.facility import (
    Facility,
    FacilityDetail,
    FacilityMapPoint,
    FacilityCluster,
    EmissionsData,
    PollutantData,
    OBPSStatus,
    RegulatoryContext,
)
from lib.supabase_client import get_supabase_client


class FacilitiesService:
    """Service for facility data using Supabase"""
    
    def __init__(self):
        self.supabase = get_supabase_client()
        if self.supabase is None:
            raise RuntimeError(
                "Supabase client is None. Check that SUPABASE_URL and "
                "SUPABASE_KEY are set in your .env file."
            )
    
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
    
    def get_facilities_in_bounds(
        self,
        bounds: Tuple[float, float, float, float],
        limit: int = 1000
    ) -> List[FacilityMapPoint]:
        """Get facilities within viewport bounds using PostGIS"""
        min_lng, min_lat, max_lng, max_lat = bounds
        
        try:
            # Call PostGIS RPC function
            response = self.supabase.rpc(
                "get_facilities_in_bounds",
                {
                    "min_lng": min_lng,
                    "min_lat": min_lat,
                    "max_lng": max_lng,
                    "max_lat": max_lat
                }
            ).limit(limit).execute()
            
            return [
                FacilityMapPoint(
                    id=f["facility_id"],
                    name=f["name"],
                    latitude=float(f["latitude"]),
                    longitude=float(f["longitude"]),
                    province=f["province"],
                    co2e_2023=float(f["co2e_2023"])
                )
                for f in response.data
            ]
        except Exception as e:
            print(f"PostGIS RPC function failed: {e}")
            # Fallback to direct query
            return self._get_facilities_in_bounds_fallback(bounds, limit)
    
    def _get_facilities_in_bounds_fallback(
        self,
        bounds: Tuple[float, float, float, float],
        limit: int = 1000
    ) -> List[FacilityMapPoint]:
        """Fallback method if RPC function doesn't exist"""
        min_lng, min_lat, max_lng, max_lat = bounds
        
        response = (
            self.supabase.table("facilities")
            .select("id, name, latitude, longitude, province, emissions!inner(co2e_tonnes)")
            .eq("emissions.year", 2023)
            .gte("latitude", min_lat)
            .lte("latitude", max_lat)
            .gte("longitude", min_lng)
            .lte("longitude", max_lng)
            .limit(limit)
            .execute()
        )
        
        return [
            FacilityMapPoint(
                id=f["id"],
                name=f["name"],
                latitude=float(f["latitude"]),
                longitude=float(f["longitude"]),
                province=f["province"],
                co2e_2023=float(f["emissions"][0]["co2e_tonnes"]) if f.get("emissions") else 0
            )
            for f in response.data
        ]
    
    def get_facility_clusters(
        self,
        bounds: Tuple[float, float, float, float],
        zoom_level: int
    ) -> List[FacilityCluster]:
        """Get aggregated facility clusters for low zoom levels"""
        min_lng, min_lat, max_lng, max_lat = bounds
        
        # Calculate grid size based on zoom level
        # Lower zoom = larger grid cells = fewer clusters
        grid_size = max(0.5, 10 / (2 ** zoom_level))
        
        # Query facilities in bounds and group by province
        response = (
            self.supabase.table("facilities")
            .select("latitude, longitude, province, emissions!inner(co2e_tonnes)")
            .eq("emissions.year", 2023)
            .gte("latitude", min_lat)
            .lte("latitude", max_lat)
            .gte("longitude", min_lng)
            .lte("longitude", max_lng)
            .execute()
        )
        
        # Group facilities into clusters
        clusters_dict = {}
        for f in response.data:
            lat = float(f["latitude"])
            lng = float(f["longitude"])
            co2e = float(f["emissions"][0]["co2e_tonnes"]) if f.get("emissions") else 0
            province = f["province"]
            
            # Snap to grid
            grid_lat = round(lat / grid_size) * grid_size
            grid_lng = round(lng / grid_size) * grid_size
            key = (grid_lat, grid_lng, province)
            
            if key not in clusters_dict:
                clusters_dict[key] = {
                    "lat": grid_lat,
                    "lng": grid_lng,
                    "count": 0,
                    "total_co2e": 0,
                    "province": province
                }
            
            clusters_dict[key]["count"] += 1
            clusters_dict[key]["total_co2e"] += co2e
        
        return [
            FacilityCluster(
                latitude=c["lat"],
                longitude=c["lng"],
                facility_count=c["count"],
                total_co2e=c["total_co2e"],
                province=c["province"]
            )
            for c in clusters_dict.values()
        ]
    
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
        
        # If co2e_2023 is still 0 and we have trend data, use the last value from trend
        if co2e_2023 == 0 and co2e_trend and len(co2e_trend) > 0:
            co2e_2023 = co2e_trend[-1]  # Last value should be 2023
        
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
        try:
            response = (
                self.supabase.table("emissions")
                .select("year, co2e_tonnes")
                .eq("facility_id", facility_id)
                .gte("year", 2019)
                .lte("year", 2023)
                .order("year")
                .execute()
            )
            
            if not response.data:
                return []
            
            return [e["co2e_tonnes"] for e in response.data]
        except Exception:
            # If query fails, return empty trend
            return []
    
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
            # Real NPRI data - preserve NULLs as None, not 0
            pollutants = PollutantData(
                nox=latest_pollutants.get("nox"),  # Can be None
                sox=latest_pollutants.get("sox"),
                pm25=latest_pollutants.get("pm25"),
                vocs=latest_pollutants.get("vocs"),
            )
        elif isinstance(pollutants_data, dict):
            latest_pollutants = pollutants_data
            pollutants = PollutantData(
                nox=latest_pollutants.get("nox"),
                sox=latest_pollutants.get("sox"),
                pm25=latest_pollutants.get("pm25"),
                vocs=latest_pollutants.get("vocs"),
            )
        else:
            # Generate mock pollutants if not available
            npri_id = data.get("npri_id") if isinstance(data.get("npri_id"), int) else None
            latest_pollutants = self._generate_mock_pollutants(data["id"], npri_id)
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
            (e.co2e for e in emissions_history if e.year == 2023),
            emissions_history[-1].co2e if emissions_history else 0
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
    
    def _generate_mock_pollutants(self, facility_id: str, npri_id: Optional[int] = None) -> dict:
        """
        Generate mock pollutants if NPRI data not available
        
        TODO: This should be replaced with actual NPRI API integration
        once the NPRI service is fully implemented.
        """
        # Try to fetch from NPRI service first
        try:
            from services.npri_service import get_npri_service
            npri_service = get_npri_service()
            
            npri_data = npri_service.get_facility_pollutants(
                npri_id=npri_id,
                year=2023
            )
            
            if npri_data:
                return npri_data
        except Exception as e:
            # If NPRI service fails, continue with mock data
            pass
        
        # Fallback: Generate mock pollutants scaled by emissions
        # Get facility's latest emissions to scale pollutants
        try:
            response = (
                self.supabase.table("emissions")
                .select("co2e_tonnes")
                .eq("facility_id", facility_id)
                .eq("year", 2023)
                .limit(1)
                .execute()
            )
            
            if response.data and len(response.data) > 0:
                scale = response.data[0]["co2e_tonnes"] / 1000000
            else:
                scale = 1
        except Exception:
            # If query fails, use default scale
            scale = 1
        
        return {
            "nox": scale * 800,
            "sox": scale * 600,
            "pm25": scale * 200,
            "vocs": scale * 150,
        }
    
    def get_top_polluters(self, limit: int = 5, year: int = 2023) -> List[Facility]:
        """Get top polluting facilities by emissions"""
        # First, get top facility IDs by emissions
        emissions_response = (
            self.supabase.table("emissions")
            .select("facility_id, co2e_tonnes")
            .eq("year", year)
            .order("co2e_tonnes", desc=True)
            .limit(limit)
            .execute()
        )
        
        if not emissions_response.data:
            return []
        
        # Get facility IDs
        facility_ids = [row["facility_id"] for row in emissions_response.data]
        
        # Fetch full facility data
        facilities_response = (
            self.supabase.table("facilities")
            .select("*")
            .in_("id", facility_ids)
            .execute()
        )
        
        if not facilities_response.data:
            return []
        
        # Create a map of facility_id to co2e for sorting
        co2e_map = {row["facility_id"]: row["co2e_tonnes"] for row in emissions_response.data}
        
        # Transform and sort facilities by their emissions
        facilities = [self._transform_facility(row) for row in facilities_response.data]
        
        # Sort by emissions (using co2e_2023 from transformed data)
        facilities.sort(key=lambda f: f.co2e_2023, reverse=True)
        
        return facilities

