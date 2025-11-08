from typing import List, Optional, Tuple
from pathlib import Path

from models.facility import (
    Facility,
    FacilityDetail,
    EmissionsData,
    PollutantData,
    OBPSStatus,
    RegulatoryContext,
)

# Try to import Supabase client, fall back to mock data if not configured
try:
    from lib.supabase_client import get_supabase_client
    SUPABASE_AVAILABLE = True
except Exception as e:
    print(f"⚠️  Supabase not configured, using mock data: {e}")
    SUPABASE_AVAILABLE = False


class FacilitiesService:
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.facilities_cache: Optional[List[Facility]] = None
        self.obps_covered_ids: set = set()
        
        # Use Supabase if available
        if SUPABASE_AVAILABLE:
            try:
                self.supabase = get_supabase_client()
                self.use_supabase = True
                print("✅ FacilitiesService using Supabase")
            except:
                self.use_supabase = False
                print("⚠️  Supabase client failed, using mock data")
        else:
            self.use_supabase = False

    def load_facilities(self) -> List[Facility]:
        """Load facilities from Supabase or mock data"""
        if self.use_supabase:
            # Query from Supabase
            try:
                response = (
                    self.supabase.table("facilities")
                    .select("*, emissions!inner(year, co2e_tonnes)")
                    .eq("emissions.year", 2023)
                    .execute()
                )
                
                facilities = [self._transform_supabase_facility(f) for f in response.data]
                self.facilities_cache = facilities
                return facilities
            except Exception as e:
                print(f"⚠️  Supabase query failed: {e}, falling back to mock data")
                # Fall through to mock data
        
        # Fallback: use cached or mock data
        if self.facilities_cache:
            return self.facilities_cache

        self.facilities_cache = self._generate_mock_facilities()
        return self.facilities_cache

    def _generate_mock_facilities(self) -> List[Facility]:
        """Generate mock facility data for demo"""
        mock_facilities = [
            Facility(
                id="AB-001",
                name="Syncrude Canada Ltd - Mildred Lake",
                latitude=57.0403,
                longitude=-111.6425,
                province="AB",
                naics_code="211",
                naics_description="Oil and Gas Extraction",
                co2e_2023=21500000,
                co2e_trend=[19800000, 20100000, 20800000, 21200000, 21500000],
                obps_covered=True,
            ),
            Facility(
                id="ON-001",
                name="Vale Canada Limited - Copper Cliff",
                latitude=46.4667,
                longitude=-81.0833,
                province="ON",
                naics_code="212",
                naics_description="Mining (except Oil and Gas)",
                co2e_2023=3200000,
                co2e_trend=[3500000, 3400000, 3300000, 3250000, 3200000],
                obps_covered=True,
            ),
            Facility(
                id="SK-001",
                name="SaskPower - Boundary Dam",
                latitude=49.0667,
                longitude=-103.2333,
                province="SK",
                naics_code="221",
                naics_description="Utilities",
                co2e_2023=4800000,
                co2e_trend=[5200000, 5100000, 5000000, 4900000, 4800000],
                obps_covered=True,
            ),
            Facility(
                id="QC-001",
                name="Rio Tinto Alcan - Arvida",
                latitude=48.4333,
                longitude=-71.1833,
                province="QC",
                naics_code="331",
                naics_description="Primary Metal Manufacturing",
                co2e_2023=2100000,
                co2e_trend=[2200000, 2150000, 2100000, 2080000, 2100000],
                obps_covered=True,
            ),
            Facility(
                id="AB-002",
                name="Canadian Natural Resources - Horizon",
                latitude=57.4333,
                longitude=-111.5333,
                province="AB",
                naics_code="211",
                naics_description="Oil and Gas Extraction",
                co2e_2023=18200000,
                co2e_trend=[16500000, 17000000, 17500000, 17900000, 18200000],
                obps_covered=True,
            ),
        ]
        return mock_facilities

    def get_all_facilities(
        self,
        province: Optional[str] = None,
        naics: Optional[str] = None,
        min_co2e: Optional[float] = None,
        page: int = 1,
        limit: int = 20,
    ) -> tuple[List[Facility], int]:
        """Get paginated list of facilities with filters"""
        if self.use_supabase:
            # Query from Supabase with filters
            try:
                query = (
                    self.supabase.table("facilities")
                    .select("*, emissions!inner(year, co2e_tonnes)", count="exact")
                    .eq("emissions.year", 2023)
                )
                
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
                facilities = [self._transform_supabase_facility(f) for f in response.data]
                
                # Sort by emissions (since we can't use foreign_table ordering)
                facilities.sort(key=lambda f: f.co2e_2023, reverse=True)
                
                total = response.count or 0
                
                return facilities, total
            except Exception as e:
                print(f"⚠️  Supabase query failed: {e}")
                # Fall through to mock data
        
        # Fallback: use mock data
        facilities = self.load_facilities()

        # Apply filters
        if province:
            facilities = [f for f in facilities if f.province == province]
        if naics:
            facilities = [f for f in facilities if f.naics_code.startswith(naics)]
        if min_co2e:
            facilities = [f for f in facilities if f.co2e_2023 >= min_co2e]

        # Sort by emissions (descending)
        facilities.sort(key=lambda f: f.co2e_2023, reverse=True)

        total = len(facilities)

        # Paginate
        start = (page - 1) * limit
        end = start + limit
        return facilities[start:end], total

    def search_facilities(self, query: str) -> List[Facility]:
        """Search facilities by name or ID"""
        if self.use_supabase:
            try:
                response = (
                    self.supabase.table("facilities")
                    .select("*, emissions!inner(year, co2e_tonnes)")
                    .eq("emissions.year", 2023)
                    .or_(f"name.ilike.%{query}%,id.ilike.%{query}%")
                    .limit(10)
                    .execute()
                )
                
                return [self._transform_supabase_facility(f) for f in response.data]
            except Exception as e:
                print(f"⚠️  Supabase search failed: {e}")
                # Fall through
        
        # Fallback: search in cached/mock data
        facilities = self.load_facilities()
        query_lower = query.lower()

        return [
            f
            for f in facilities
            if query_lower in f.name.lower() or query_lower in f.id.lower()
        ]

    def get_facility_by_id(self, facility_id: str) -> Optional[FacilityDetail]:
        """Get detailed facility information"""
        if self.use_supabase:
            try:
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
                
                return self._transform_supabase_facility_detail(response.data)
            except Exception as e:
                print(f"⚠️  Supabase query failed: {e}")
                # Fall through to mock
        
        # Fallback: use mock data
        facilities = self.load_facilities()
        facility = next((f for f in facilities if f.id == facility_id), None)

        if not facility:
            return None

        # Generate detailed data
        emissions_history = self._generate_emissions_history(facility)
        pollutants = self._generate_pollutants(facility)
        obps_status = OBPSStatus(
            covered=facility.obps_covered,
            compliance_info="Facility is covered under OBPS. Offset credits can be used for compliance."
            if facility.obps_covered
            else "Voluntary market only.",
            reporting_method="Direct measurement",
        )
        regulatory_context = RegulatoryContext(
            ghgrp_method="Tier 3 - Continuous Emissions Monitoring",
            last_verification_date="2023-12-15",
            eccc_link=f"https://www.canada.ca/en/environment-climate-change/services/climate-change/greenhouse-gas-emissions/facility-reporting.html",
        )

        return FacilityDetail(
            **facility.model_dump(),
            emissions_history=emissions_history,
            pollutants=pollutants,
            obps_status=obps_status,
            regulatory_context=regulatory_context,
        )

    def _generate_emissions_history(self, facility: Facility) -> List[EmissionsData]:
        """Generate emissions history with YoY changes"""
        if not facility.co2e_trend:
            return []

        history = []
        start_year = 2019
        for i, co2e in enumerate(facility.co2e_trend):
            year = start_year + i
            yoy_change = None
            if i > 0:
                prev_co2e = facility.co2e_trend[i - 1]
                yoy_change = ((co2e - prev_co2e) / prev_co2e) * 100

            history.append(
                EmissionsData(
                    year=year,
                    co2e=co2e,
                    yoy_change=yoy_change,
                    is_anomaly=False,  # Could use anomaly detection here
                )
            )

        return history

    def _generate_pollutants(self, facility: Facility) -> PollutantData:
        """Generate mock pollutant data based on facility type"""
        # Mock pollutants based on emissions scale
        scale = facility.co2e_2023 / 1000000  # Scale by millions of tonnes

        return PollutantData(
            nox=scale * 800,
            sox=scale * 600,
            pm25=scale * 200,
            vocs=scale * 150,
        )
    
    def _transform_supabase_facility(self, data: dict) -> Facility:
        """Transform Supabase row to Facility model"""
        # Extract latest emissions from joined data
        emissions_list = data.get("emissions", [])
        if isinstance(emissions_list, list):
            emissions_2023 = emissions_list[0] if emissions_list else {}
        else:
            emissions_2023 = emissions_list
        
        co2e_2023 = emissions_2023.get("co2e_tonnes", 0)
        
        # Get 5-year trend
        co2e_trend = self._get_emissions_trend_supabase(data["id"])
        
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
    
    def _get_emissions_trend_supabase(self, facility_id: str) -> List[float]:
        """Get 5-year emissions trend from Supabase"""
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
            
            return [e["co2e_tonnes"] for e in response.data]
        except:
            return []
    
    def _transform_supabase_facility_detail(self, data: dict) -> FacilityDetail:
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
            # Generate mock if not available
            latest_pollutants = self._get_mock_pollutants_dict(data["id"])
        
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
        
        # Get latest CO2e
        co2e_2023 = emissions_history[-1].co2e if emissions_history else 0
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
    
    def _get_mock_pollutants_dict(self, facility_id: str) -> dict:
        """Get mock pollutants as dict"""
        if self.use_supabase:
            try:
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
            except:
                scale = 1
        else:
            scale = 1
        
        return {
            "nox": scale * 800,
            "sox": scale * 600,
            "pm25": scale * 200,
            "vocs": scale * 150,
        }

