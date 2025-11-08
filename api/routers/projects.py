"""
User Projects Router - Save and manage offset project analyses
"""
from fastapi import APIRouter, HTTPException, Depends, Header
from typing import List, Optional
from pydantic import BaseModel
from models.suitability import ProjectType

# Try to use Supabase
try:
    from lib.supabase_client import get_supabase_client
    SUPABASE_AVAILABLE = True
except:
    SUPABASE_AVAILABLE = False

router = APIRouter(prefix="/api/projects", tags=["projects"])


class ProjectCreate(BaseModel):
    facility_id: str
    project_name: str
    project_type: ProjectType
    selected_polygons: List[str]
    total_credits_mid: float


class ProjectUpdate(BaseModel):
    project_name: Optional[str] = None
    selected_polygons: Optional[List[str]] = None
    total_credits_mid: Optional[float] = None
    status: Optional[str] = None


class Project(BaseModel):
    id: str
    user_id: str
    facility_id: str
    project_name: str
    project_type: str
    selected_polygons: List[str]
    total_credits_mid: float
    status: str
    created_at: str
    updated_at: str


async def get_current_user(authorization: str = Header(None)) -> str:
    """
    Extract user ID from Supabase JWT token
    For MVP, we'll use a mock user ID if auth not configured
    """
    if not SUPABASE_AVAILABLE or not authorization:
        # Return mock user for testing
        return "mock-user-id"
    
    try:
        supabase = get_supabase_client()
        token = authorization.replace("Bearer ", "")
        
        # Verify JWT
        user = supabase.auth.get_user(token)
        return user.user.id
    except:
        # Fallback to mock user
        return "mock-user-id"


@router.post("", response_model=Project)
async def create_project(
    project: ProjectCreate,
    user_id: str = Depends(get_current_user)
):
    """Create a new offset project"""
    if not SUPABASE_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Supabase not configured. Projects require database connection."
        )
    
    supabase = get_supabase_client()
    
    # Insert project
    response = supabase.table("user_projects").insert({
        "user_id": user_id,
        "facility_id": project.facility_id,
        "project_name": project.project_name,
        "project_type": project.project_type,
        "selected_polygons": project.selected_polygons,
        "total_credits_mid": project.total_credits_mid,
        "status": "draft"
    }).execute()
    
    if not response.data:
        raise HTTPException(status_code=500, detail="Failed to create project")
    
    return response.data[0]


@router.get("", response_model=List[Project])
async def get_user_projects(user_id: str = Depends(get_current_user)):
    """Get all projects for the current user"""
    if not SUPABASE_AVAILABLE:
        return []
    
    supabase = get_supabase_client()
    
    response = supabase.table("user_projects").select("*").eq("user_id", user_id).order("updated_at", desc=True).execute()
    
    return response.data


@router.get("/{project_id}", response_model=Project)
async def get_project(project_id: str, user_id: str = Depends(get_current_user)):
    """Get a specific project"""
    if not SUPABASE_AVAILABLE:
        raise HTTPException(status_code=503, detail="Supabase not configured")
    
    supabase = get_supabase_client()
    
    response = supabase.table("user_projects").select("*").eq("id", project_id).eq("user_id", user_id).single().execute()
    
    if not response.data:
        raise HTTPException(status_code=404, detail="Project not found")
    
    return response.data


@router.patch("/{project_id}", response_model=Project)
async def update_project(
    project_id: str,
    updates: ProjectUpdate,
    user_id: str = Depends(get_current_user)
):
    """Update a project"""
    if not SUPABASE_AVAILABLE:
        raise HTTPException(status_code=503, detail="Supabase not configured")
    
    supabase = get_supabase_client()
    
    # Build update dict (only include non-None values)
    update_data = {k: v for k, v in updates.model_dump().items() if v is not None}
    
    response = supabase.table("user_projects").update(update_data).eq("id", project_id).eq("user_id", user_id).execute()
    
    if not response.data:
        raise HTTPException(status_code=404, detail="Project not found")
    
    return response.data[0]


@router.delete("/{project_id}")
async def delete_project(project_id: str, user_id: str = Depends(get_current_user)):
    """Delete a project"""
    if not SUPABASE_AVAILABLE:
        raise HTTPException(status_code=503, detail="Supabase not configured")
    
    supabase = get_supabase_client()
    
    response = supabase.table("user_projects").delete().eq("id", project_id).eq("user_id", user_id).execute()
    
    if not response.data:
        raise HTTPException(status_code=404, detail="Project not found")
    
    return {"message": "Project deleted successfully"}

