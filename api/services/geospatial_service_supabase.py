"""
Geospatial Service using Supabase PostGIS
Handles spatial queries for protected areas, buffers, and intersections
"""
from typing import List, Tuple, Dict, Any
import json
from pathlib import Path
from models.suitability import ProtectedArea

# Try to import Supabase, fall back to mock if not available
try:
    from lib.supabase_client import get_supabase_client
    SUPABASE_AVAILABLE = True
except:
    SUPABASE_AVAILABLE = False


class GeospatialServiceSupabase:
    """Geospatial operations using Supabase PostGIS"""
    
    def __init__(self):
        if SUPABASE_AVAILABLE:
            try:
                self.supabase = get_supabase_client()
                self.use_supabase = True
                print("✅ GeospatialService using Supabase PostGIS")
            except:
                self.use_supabase = False
                print("⚠️  Supabase not available, using mock spatial data")
        else:
            self.use_supabase = False
        
        self.protected_areas_cache = None
    
    def get_protected_areas_in_buffer(
        self,
        latitude: float,
        longitude: float,
        buffer_km: float
    ) -> List[Dict[str, Any]]:
        """Get protected areas within buffer distance of a point"""
        if self.use_supabase:
            try:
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
            except Exception as e:
                print(f"⚠️  PostGIS query failed: {e}")
        
        # Fallback: return mock data
        return self._get_mock_protected_areas()
    
    def get_protected_areas_in_bounds(
        self,
        bounds: Tuple[float, float, float, float]
    ) -> List[ProtectedArea]:
        """Get protected areas within bounding box"""
        min_lng, min_lat, max_lng, max_lat = bounds
        
        if self.use_supabase:
            try:
                # Query using PostGIS bbox operator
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
                        geometry={}  # Geometry would be included in full implementation
                    )
                    for pa in response.data
                ]
            except Exception as e:
                print(f"⚠️  PostGIS bounds query failed: {e}")
        
        # Fallback
        return [
            ProtectedArea(
                id="CPCAD-001",
                name="Wood Buffalo National Park",
                type="National Park",
                geometry={"type": "Polygon", "coordinates": []},
            )
        ]
    
    def check_indigenous_consultation_required(
        self,
        latitude: float,
        longitude: float,
        buffer_km: float
    ) -> List[Dict[str, Any]]:
        """Check if Indigenous consultation is required for a location"""
        if self.use_supabase:
            try:
                response = self.supabase.rpc(
                    "check_indigenous_territories",
                    {
                        "center_lat": latitude,
                        "center_lng": longitude,
                        "buffer_km": buffer_km
                    }
                ).execute()
                
                return response.data
            except Exception as e:
                print(f"⚠️  Indigenous territories query failed: {e}")
        
        # Mock: 30% chance consultation required
        import random
        if random.random() < 0.3:
            return [{
                "name": "Treaty 8 Territory",
                "territory_type": "treaty",
                "consultation_required": True,
                "distance_km": buffer_km * 0.5
            }]
        return []
    
    def _get_mock_protected_areas(self) -> List[Dict[str, Any]]:
        """Get mock protected areas for testing"""
        return [
            {
                "protected_area_id": 1,
                "name": "Wood Buffalo National Park",
                "designation_type": "National Park",
                "distance_km": 25.0
            }
        ]

