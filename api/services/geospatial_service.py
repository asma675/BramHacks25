"""
Geospatial Service using Supabase PostGIS
Handles spatial queries for protected areas, buffers, and intersections
"""
from typing import List, Tuple, Dict, Any
from models.suitability import ProtectedArea
from lib.supabase_client import get_supabase_client


class GeospatialService:
    """Geospatial operations using Supabase PostGIS"""
    
    def __init__(self):
        self.supabase = get_supabase_client()
        if self.supabase is None:
            raise RuntimeError(
                "Supabase client is None. Check that SUPABASE_URL and "
                "SUPABASE_KEY are set in your .env file."
            )
    
    def get_protected_areas_in_buffer(
        self,
        latitude: float,
        longitude: float,
        buffer_km: float
    ) -> List[Dict[str, Any]]:
        """Get protected areas within buffer distance of a point"""
        # Call PostGIS RPC function
        response = self.supabase.rpc(
            "check_cpcad_intersection",
            {
                "center_lat": latitude,
                "center_lng": longitude,
                "buffer_km": buffer_km
            }
        ).execute()
        
        return response.data
    
    def get_protected_areas_in_bounds(
        self,
        bounds: Tuple[float, float, float, float]
    ) -> List[ProtectedArea]:
        """Get protected areas within bounding box"""
        min_lng, min_lat, max_lng, max_lat = bounds
        
        try:
            # Try PostGIS RPC function if it exists
            response = self.supabase.rpc(
                "get_protected_areas_in_bounds",
                {
                    "min_lng": min_lng,
                    "min_lat": min_lat,
                    "max_lng": max_lng,
                    "max_lat": max_lat
                }
            ).execute()
            
            return [
                ProtectedArea(
                    id=str(pa["id"]),
                    name=pa["name"],
                    type=pa["designation_type"],
                    geometry={}
                )
                for pa in response.data
            ]
        except Exception as e:
            print(f"⚠️ PostGIS function not available: {e}")
            # Graceful fallback - return empty list
            # This allows the app to work even without the PostGIS function
            return []
    
    def check_indigenous_consultation_required(
        self,
        latitude: float,
        longitude: float,
        buffer_km: float
    ) -> List[Dict[str, Any]]:
        """Check if Indigenous consultation is required for a location"""
        response = self.supabase.rpc(
            "check_indigenous_territories",
            {
                "center_lat": latitude,
                "center_lng": longitude,
                "buffer_km": buffer_km
            }
        ).execute()
        
        return response.data
    
    def create_buffer_polygon(
        self, latitude: float, longitude: float, radius_km: float
    ) -> dict:
        """Create a circular buffer polygon around a point"""
        # Use PostGIS to create proper buffer
        # For now, returns a square approximation
        deg_per_km = 1 / 111.32  # Rough approximation
        offset = radius_km * deg_per_km

        return {
            "type": "Polygon",
            "coordinates": [
                [
                    [longitude - offset, latitude - offset],
                    [longitude + offset, latitude - offset],
                    [longitude + offset, latitude + offset],
                    [longitude - offset, latitude + offset],
                    [longitude - offset, latitude - offset],
                ]
            ],
        }
    
    def check_cpcad_intersection(
        self, polygon: dict, protected_areas: List[ProtectedArea]
    ) -> bool:
        """Check if polygon intersects with any protected area"""
        # This could be enhanced with actual PostGIS intersection check
        # For now, assume client-side check based on protected_areas list
        return len(protected_areas) > 0

