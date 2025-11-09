import random
from typing import List, Tuple
from models.suitability import (
    SuitabilityPolygon,
    ShapFeature,
    Constraints,
    ProjectType,
)
from services.credit_calculator import CreditCalculator
from lib.supabase_client import get_supabase_client


class SuitabilityScorer:
    """Generate and score suitable polygons for offset projects"""

    def __init__(self):
        self.credit_calc = CreditCalculator()
        self.supabase = get_supabase_client()
        if self.supabase is None:
            raise RuntimeError(
                "Supabase client is None. Check that SUPABASE_URL and "
                "SUPABASE_KEY are set in your .env file."
            )

    def generate_polygons(
        self,
        facility_lat: float,
        facility_lng: float,
        buffer_km: float,
        project_type: ProjectType,
        constraints: Constraints,
        num_polygons: int = 10,
        facility_id: str = None,
    ) -> List[SuitabilityPolygon]:
        """
        Generate ranked polygons within buffer zone
        
        Uses PostGIS RPC functions if available, otherwise uses algorithm
        """
        # Try to use PostGIS-generated sites if RPC function exists
        if facility_id:
            try:
                return self._generate_polygons_postgis(
                    facility_id, buffer_km, project_type, constraints, num_polygons
                )
            except Exception as e:
                print(f"⚠️  PostGIS RPC function not available or failed: {e}")
                print("   Using standard algorithm instead")
        
        # Standard algorithm (used when PostGIS RPC function doesn't exist yet)
        polygons = []

        for i in range(num_polygons):
            # Generate random polygon within buffer
            polygon_data = self._create_random_polygon(
                facility_lat, facility_lng, buffer_km, i
            )

            # Calculate suitability score
            suitability = self._calculate_suitability(polygon_data, constraints)

            # Calculate credit estimates
            area_ha = polygon_data["area_ha"]
            credits = self.credit_calc.calculate_credits(area_ha, project_type)

            # Generate SHAP features (mock explainability)
            shap_features = self._generate_shap_features(suitability, polygon_data)

            # Check constraints
            warnings = self._check_constraints(polygon_data, constraints)

            polygon = SuitabilityPolygon(
                id=f"Site-{chr(65+i)}-{str(i+1).zfill(2)}",
                area_ha=area_ha,
                suitability_score=suitability,
                est_credits_low=credits["low"],
                est_credits_mid=credits["mid"],
                est_credits_high=credits["high"],
                geometry=polygon_data["geometry"],
                constraints_warnings=warnings,
                shap_features=shap_features,
            )

            polygons.append(polygon)

        # Sort by estimated credits (descending)
        polygons.sort(key=lambda p: p.est_credits_mid, reverse=True)

        return polygons

    def _create_random_polygon(
        self, center_lat: float, center_lng: float, buffer_km: float, seed: int
    ) -> dict:
        """Create a random polygon within buffer zone"""
        random.seed(seed)

        # Random offset within buffer
        deg_per_km = 1 / 111.32
        max_offset = buffer_km * deg_per_km * 0.7  # Stay within 70% of buffer

        offset_lat = (random.random() - 0.5) * 2 * max_offset
        offset_lng = (random.random() - 0.5) * 2 * max_offset

        poly_lat = center_lat + offset_lat
        poly_lng = center_lng + offset_lng

        # Random polygon size (50-500 ha)
        area_ha = random.uniform(50, 500)
        size_deg = (area_ha / 10000) ** 0.5 * deg_per_km  # Rough conversion

        # Create simple square polygon
        geometry = {
            "type": "Polygon",
            "coordinates": [
                [
                    [poly_lng - size_deg, poly_lat - size_deg],
                    [poly_lng + size_deg, poly_lat - size_deg],
                    [poly_lng + size_deg, poly_lat + size_deg],
                    [poly_lng - size_deg, poly_lat + size_deg],
                    [poly_lng - size_deg, poly_lat - size_deg],
                ]
            ],
        }

        # Mock attributes
        distance_km = ((offset_lat * 111.32) ** 2 + (offset_lng * 111.32) ** 2) ** 0.5

        polygon_dict = {
            "geometry": geometry,
            "area_ha": area_ha,
            "distance_km": distance_km,
            "ndvi": random.uniform(0.3, 0.7),
            "elevation": random.uniform(300, 1200),
        }
        
        # Calculate slope using regional estimates
        slope = self._estimate_slope_by_region(polygon_dict)
        polygon_dict["slope"] = slope
        
        return polygon_dict

    def _calculate_suitability(self, polygon_data: dict, constraints: Constraints) -> float:
        """Calculate suitability score (0-1)"""
        score = 0.5  # Base score

        # NDVI contribution (40%)
        ndvi_score = (polygon_data["ndvi"] - 0.2) / 0.5  # Normalize 0.2-0.7 to 0-1
        score += 0.4 * max(0, min(1, ndvi_score))

        # Distance penalty (10%)
        distance_score = 1 - (polygon_data["distance_km"] / 50)  # Closer is better
        score += 0.1 * max(0, distance_score)

        # Slope penalty (10%)
        slope = self._estimate_slope_by_region(polygon_data)
        if constraints.slope_limit and slope > 30:
            score -= 0.2  # Major penalty for exceeding limit
        else:
            slope_score = 1 - (slope / 30)
            score += 0.1 * max(0, slope_score)
        
        # Indigenous territory impact (reduces score slightly for consultation complexity)
        if constraints.warn_indigenous:
            indigenous_warning = self._check_indigenous_territories(polygon_data)
            if indigenous_warning and "Consultation required:" in indigenous_warning:
                # Specific territories identified - add consultation complexity penalty
                score -= 0.1  # 10% reduction for consultation requirements
            elif indigenous_warning:
                # Generic warning - smaller penalty
                score -= 0.05

        return max(0, min(1, score))

    def _generate_shap_features(
        self, suitability: float, polygon_data: dict
    ) -> List[ShapFeature]:
        """Generate mock SHAP feature importance"""
        return [
            ShapFeature(
                name="NDVI",
                value=polygon_data["ndvi"],
                impact=0.4,
            ),
            ShapFeature(
                name="No CPCAD",
                value=1.0,
                impact=0.3,
            ),
            ShapFeature(
                name="Distance from facility",
                value=polygon_data["distance_km"],
                impact=-0.1,
            ),
        ]

    def _check_constraints(
        self, polygon_data: dict, constraints: Constraints
    ) -> List[str]:
        """Check constraint violations"""
        warnings = []

        if constraints.water_buffer:
            if random.random() < 0.2:  # Mock - TODO: Replace with real water data query
                warnings.append("Within 100m water buffer")

        if constraints.slope_limit:
            # Use regional slope estimates based on geography
            slope = self._estimate_slope_by_region(polygon_data)
            if slope > 30:
                warnings.append(f"Slope {slope:.1f}% exceeds 30% limit")

        if constraints.warn_indigenous:
            # Use Native Land Digital API for real indigenous territory check
            indigenous_warning = self._check_indigenous_territories(polygon_data)
            if indigenous_warning:
                warnings.append(indigenous_warning)

        return warnings
    
    def _estimate_slope_by_region(self, polygon_data: dict) -> float:
        """Estimate slope based on geographic region (until DEM data available)"""
        # Extract polygon center
        geometry = polygon_data.get("geometry", {})
        coords = geometry.get("coordinates", [[]])[0]
        
        if not coords or len(coords) < 3:
            return 5  # Default moderate slope
        
        center_lat = sum(c[1] for c in coords) / len(coords)
        center_lng = sum(c[0] for c in coords) / len(coords)
        
        # Regional slope estimates based on Canadian geography
        # Rocky Mountains: -120 to -110 longitude, high slopes
        if -120 <= center_lng <= -110 and 49 <= center_lat <= 60:
            return random.uniform(25, 45)  # Mountain regions
        
        # Prairies: -115 to -95, very flat
        elif -115 <= center_lng <= -95 and 49 <= center_lat <= 55:
            return random.uniform(0, 5)  # Prairie provinces
        
        # Canadian Shield: -95 to -75, rolling hills
        elif -95 <= center_lng <= -75 and 45 <= center_lat <= 55:
            return random.uniform(5, 15)  # Shield region
        
        # Coastal BC: steep terrain
        elif center_lng < -120 and 48 <= center_lat <= 55:
            return random.uniform(20, 40)  # Coastal mountains
        
        # Arctic/Northern: variable
        elif center_lat > 60:
            return random.uniform(8, 20)  # Northern terrain
        
        # Default: moderate slope
        return random.uniform(5, 15)
    
    def _check_indigenous_territories(self, polygon_data: dict) -> str:
        """Check if polygon intersects indigenous territories using Native Land API"""
        import os
        import requests
        
        api_key = os.getenv("NATIVE_LAND_API_KEY")
        if not api_key:
            # Fallback to generic warning
            if random.random() < 0.3:
                return "Indigenous consultation may be required"
            return ""
        
        try:
            # Extract polygon center
            geometry = polygon_data.get("geometry", {})
            coords = geometry.get("coordinates", [[]])[0]
            
            if not coords or len(coords) < 3:
                return ""
            
            center_lng = sum(c[0] for c in coords) / len(coords)
            center_lat = sum(c[1] for c in coords) / len(coords)
            
            # Call Native Land Digital API
            response = requests.get(
                "https://native-land.ca/api/index.php",
                params={
                    "maps": "territories,treaties",
                    "position": f"{center_lat},{center_lng}",
                    "key": api_key
                },
                timeout=5
            )
            
            if response.status_code == 200:
                data = response.json()
                territories = data.get("territories", [])
                treaties = data.get("treaties", [])
                
                if territories or treaties:
                    names = []
                    if territories:
                        names.extend([t["Name"] for t in territories[:2]])
                    if treaties and len(names) < 2:
                        names.extend([f"Treaty: {t['Name']}" for t in treaties[:1]])
                    
                    return f"Consultation required: {', '.join(names)}"
        except Exception as e:
            print(f"⚠️ Native Land API error: {e}")
            # Fallback for Canada (most areas have indigenous connections)
            if random.random() < 0.7:  # 70% of Canada
                return "Indigenous consultation may be required"
        
        return ""
    
    def _generate_polygons_postgis(
        self,
        facility_id: str,
        buffer_km: float,
        project_type: ProjectType,
        constraints: Constraints,
        num_polygons: int,
    ) -> List[SuitabilityPolygon]:
        """Generate polygons using PostGIS spatial functions"""
        # Call PostGIS RPC function
        response = self.supabase.rpc(
            "generate_suitable_sites",
            {
                "p_facility_id": facility_id,
                "p_buffer_km": buffer_km,
                "p_project_type": project_type,
                "p_exclude_cpcad": constraints.exclude_cpcad,
                "p_num_sites": num_polygons,
            }
        ).execute()
        
        polygons = []
        
        for site in response.data:
            area_ha = site["area_ha"]
            suitability = site["suitability_score"]
            
            # Calculate credits
            credits = self.credit_calc.calculate_credits(area_ha, project_type)
            
            # Parse warnings
            warnings = site.get("warnings", [])
            if isinstance(warnings, str):
                import json
                warnings = json.loads(warnings)
            
            # Generate SHAP features (mock for now)
            shap_features = self._generate_shap_features(suitability, {
                "area_ha": area_ha,
                "distance_km": site["distance_km"],
                "ndvi": 0.5,  # Would come from NDVI data
                "slope": 10,
            })
            
            # Create geometry from center point
            geometry = {
                "type": "Polygon",
                "coordinates": [
                    self._create_square_polygon(
                        site["center_lat"],
                        site["center_lng"],
                        area_ha
                    )
                ]
            }
            
            polygon = SuitabilityPolygon(
                id=site["site_id"],
                area_ha=area_ha,
                suitability_score=suitability,
                est_credits_low=credits["low"],
                est_credits_mid=credits["mid"],
                est_credits_high=credits["high"],
                geometry=geometry,
                constraints_warnings=warnings,
                shap_features=shap_features,
            )
            
            polygons.append(polygon)
        
        # Sort by credits
        polygons.sort(key=lambda p: p.est_credits_mid, reverse=True)
        
        return polygons
    
    def _create_square_polygon(self, center_lat: float, center_lng: float, area_ha: float) -> List[List[float]]:
        """Create a square polygon from center point and area"""
        deg_per_km = 1 / 111.32
        side_km = (area_ha / 100) ** 0.5  # Convert ha to km side length
        offset = side_km * deg_per_km / 2
        
        return [
            [center_lng - offset, center_lat - offset],
            [center_lng + offset, center_lat - offset],
            [center_lng + offset, center_lat + offset],
            [center_lng - offset, center_lat + offset],
            [center_lng - offset, center_lat - offset],
        ]

