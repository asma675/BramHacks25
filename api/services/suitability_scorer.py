import random
from typing import List, Tuple
from models.suitability import (
    SuitabilityPolygon,
    ShapFeature,
    Constraints,
    ProjectType,
)
from services.credit_calculator import CreditCalculator

# Try to use Supabase for real spatial queries
try:
    from lib.supabase_client import get_supabase_client
    SUPABASE_AVAILABLE = True
except:
    SUPABASE_AVAILABLE = False


class SuitabilityScorer:
    """Generate and score suitable polygons for offset projects"""

    def __init__(self):
        self.credit_calc = CreditCalculator()
        
        if SUPABASE_AVAILABLE:
            try:
                self.supabase = get_supabase_client()
                self.use_supabase = True
                print("✅ SuitabilityScorer using Supabase PostGIS")
            except:
                self.use_supabase = False
        else:
            self.use_supabase = False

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
        
        Uses PostGIS if available, otherwise mock algorithm
        """
        # Try to use PostGIS-generated sites
        if self.use_supabase and facility_id:
            try:
                return self._generate_polygons_postgis(
                    facility_id, buffer_km, project_type, constraints, num_polygons
                )
            except Exception as e:
                print(f"⚠️  PostGIS generation failed: {e}, using mock algorithm")
        
        # Fallback: mock algorithm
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

        return {
            "geometry": geometry,
            "area_ha": area_ha,
            "distance_km": distance_km,
            "ndvi": random.uniform(0.3, 0.7),
            "elevation": random.uniform(300, 1200),
            "slope": random.uniform(0, 25),
        }

    def _calculate_suitability(self, polygon_data: dict, constraints: Constraints) -> float:
        """Calculate suitability score (0-1)"""
        score = 0.5  # Base score

        # NDVI contribution (40%)
        ndvi_score = (polygon_data["ndvi"] - 0.2) / 0.5  # Normalize 0.2-0.7 to 0-1
        score += 0.4 * max(0, min(1, ndvi_score))

        # Distance penalty (10%)
        distance_score = 1 - (polygon_data["distance_km"] / 50)  # Closer is better
        score += 0.1 * max(0, distance_score)

        # Slope penalty if constraint enabled (10%)
        if constraints.slope_limit and polygon_data["slope"] > 30:
            score -= 0.2
        else:
            slope_score = 1 - (polygon_data["slope"] / 30)
            score += 0.1 * max(0, slope_score)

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
            if random.random() < 0.2:  # 20% chance of water proximity
                warnings.append("Within 100m water buffer")

        if constraints.slope_limit and polygon_data["slope"] > 30:
            warnings.append("Slope exceeds 30%")

        if constraints.warn_indigenous:
            if random.random() < 0.3:  # 30% chance
                warnings.append("Consultation with Indigenous groups required")

        return warnings
    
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

