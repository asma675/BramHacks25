from typing import List, Tuple
import json
from pathlib import Path
from models.suitability import ProtectedArea


class GeospatialService:
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.protected_areas_cache = None

    def load_protected_areas(self) -> List[ProtectedArea]:
        """Load CPCAD protected areas from GeoJSON"""
        if self.protected_areas_cache:
            return self.protected_areas_cache

        # For now, return mock data
        # TODO: Load from actual CPCAD GeoJSON when downloaded
        self.protected_areas_cache = self._generate_mock_protected_areas()
        return self.protected_areas_cache

    def _generate_mock_protected_areas(self) -> List[ProtectedArea]:
        """Generate mock protected areas for demo"""
        # Mock protected areas near sample facilities
        return [
            ProtectedArea(
                id="CPCAD-AB-001",
                name="Wood Buffalo National Park",
                type="National Park",
                geometry={
                    "type": "Polygon",
                    "coordinates": [
                        [
                            [-112.5, 58.5],
                            [-110.5, 58.5],
                            [-110.5, 59.5],
                            [-112.5, 59.5],
                            [-112.5, 58.5],
                        ]
                    ],
                },
            ),
        ]

    def get_protected_areas_in_bounds(
        self, bounds: Tuple[float, float, float, float]
    ) -> List[ProtectedArea]:
        """Get protected areas within bounding box"""
        min_lng, min_lat, max_lng, max_lat = bounds
        all_areas = self.load_protected_areas()

        # Simple bbox filter (proper spatial query would use geopandas)
        # For now, return all for demo
        return all_areas

    def create_buffer_polygon(
        self, latitude: float, longitude: float, radius_km: float
    ) -> dict:
        """Create a circular buffer polygon around a point"""
        # Simplified - returns a square for demo
        # TODO: Use shapely for proper buffer creation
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
        # Simplified check for demo
        # TODO: Use shapely for proper spatial intersection
        return False  # For demo, assume no intersection

