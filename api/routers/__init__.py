from .facilities import router as facilities_router
from .suitability import router as suitability_router
from .projects import router as projects_router

__all__ = ["facilities_router", "suitability_router", "projects_router"]

