"""
User Projects Router - Save and manage offset project analyses
"""
from fastapi import APIRouter, HTTPException, Depends, Header
from typing import List, Optional, Dict, Any
from pydantic import BaseModel
from datetime import datetime
import os
from models.suitability import ProjectType
from lib.supabase_client import get_supabase_client

# Import Gemini AI
try:
    import google.generativeai as genai
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
    if GOOGLE_API_KEY:
        genai.configure(api_key=GOOGLE_API_KEY)
        GEMINI_AVAILABLE = True
    else:
        GEMINI_AVAILABLE = False
except ImportError:
    GEMINI_AVAILABLE = False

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


class BriefRequest(BaseModel):
    facility_id: str
    project_type: str
    selected_polygon_ids: List[str]
    all_polygons: List[Dict[str, Any]]
    buffer_km: float


async def get_current_user(authorization: str = Header(None)) -> str:
    """
    Extract user ID from Supabase JWT token
    For MVP, we'll use a mock user ID if auth not configured
    """
    if not authorization:
        # Return mock user for testing when no auth header provided
        return "mock-user-id"
    
    try:
        supabase = get_supabase_client()
        token = authorization.replace("Bearer ", "")
        
        # Verify JWT
        user = supabase.auth.get_user(token)
        return user.user.id
    except Exception:
        # Fallback to mock user on auth error
        return "mock-user-id"


@router.post("", response_model=Project)
async def create_project(
    project: ProjectCreate,
    user_id: str = Depends(get_current_user)
):
    """Create a new offset project"""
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
    supabase = get_supabase_client()
    
    response = supabase.table("user_projects").select("*").eq("user_id", user_id).order("updated_at", desc=True).execute()
    
    return response.data


@router.get("/{project_id}", response_model=Project)
async def get_project(project_id: str, user_id: str = Depends(get_current_user)):
    """Get a specific project"""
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
    supabase = get_supabase_client()
    
    response = supabase.table("user_projects").delete().eq("id", project_id).eq("user_id", user_id).execute()
    
    if not response.data:
        raise HTTPException(status_code=404, detail="Project not found")
    
    return {"message": "Project deleted successfully"}


def calculate_project_impacts(total_area_ha: float, credits_annual: float, project_type: str, facility_emissions: float):
    """Calculate comprehensive project impacts"""
    
    # Employment (rough estimates)
    jobs_construction = int(total_area_ha / 50)  # 1 job per 50 ha
    jobs_maintenance = int(total_area_ha / 200)  # 1 job per 200 ha ongoing
    
    # Health benefits ($50-100 per tonne CO2 equivalent in health benefits)
    health_benefit = credits_annual * 75  # Mid estimate
    
    # Air quality (reforestation reduces PM2.5 by ~1-3%)
    air_quality_improvement = min(3.0, (total_area_ha / 1000) * 2)
    
    # Biodiversity
    habitat_area = total_area_ha * 0.85  # 85% becomes habitat
    native_species = int(total_area_ha * 400)  # ~400 trees/ha
    
    # Water benefits
    watershed_protection = total_area_ha
    runoff_reduction_percent = min(30, (total_area_ha / 500) * 15)
    
    # Soil carbon
    soil_carbon_annual = credits_annual * 0.15  # 15% of total is soil carbon
    
    return {
        "human_impact": {
            "jobs_construction": jobs_construction,
            "jobs_maintenance_annual": jobs_maintenance,
            "total_employment_20yr": jobs_construction + (jobs_maintenance * 20),
            "health_benefit_usd_annual": health_benefit,
            "air_quality_improvement_percent": air_quality_improvement,
            "community_investment_usd": total_area_ha * 2500,  # ~$2500/ha
        },
        "biodiversity": {
            "habitat_area_ha": habitat_area,
            "native_trees_planted": native_species,
            "wildlife_corridors_km": total_area_ha / 100,  # 1km per 100ha
            "pollinator_support_index": min(100, (total_area_ha / 10)),
            "ecosystem_services_usd_annual": total_area_ha * 500,  # $500/ha/yr
        },
        "emissions_detail": [
            {
                "year": 2024 + i,
                "facility_emissions": facility_emissions,
                "offset_credits": credits_annual,
                "net_emissions": facility_emissions - credits_annual,
                "cumulative_offset": credits_annual * (i + 1),
                "progress_to_net_zero": min(100, (credits_annual * (i + 1) / (facility_emissions * 20)) * 100)
            }
            for i in range(20)
        ],
        "co_benefits": {
            "pm25_reduction_percent": air_quality_improvement * 0.6,
            "no2_reduction_percent": air_quality_improvement * 0.4,
            "watershed_protection_ha": watershed_protection,
            "runoff_reduction_percent": runoff_reduction_percent,
            "soil_carbon_tonnes_annual": soil_carbon_annual,
            "erosion_prevention_tonnes_annual": total_area_ha * 5,  # ~5 tonnes/ha
            "local_cooling_celsius": min(2.0, (total_area_ha / 500)),
            "species_richness_increase_percent": min(50, (total_area_ha / 100) * 10),
        }
    }


@router.post("/generate-brief")
async def generate_project_brief(request: BriefRequest):
    """Generate AI-powered carbon offset project brief using Gemini 2.5 Pro"""
    
    # Get facility data
    from services.facilities_service import FacilitiesService
    from services.geospatial_service import GeospatialService
    
    facilities_service = FacilitiesService()
    geo_service = GeospatialService()
    
    facility = facilities_service.get_facility_by_id(request.facility_id)
    if not facility:
        raise HTTPException(status_code=404, detail="Facility not found")
    
    # Filter selected sites
    selected_sites = [p for p in request.all_polygons if p["id"] in request.selected_polygon_ids]
    
    if not selected_sites:
        raise HTTPException(status_code=400, detail="No sites selected")
    
    # Calculate metrics
    total_area_ha = sum(p["area_ha"] for p in selected_sites)
    total_credits_mid = sum(p["est_credits_mid"] for p in selected_sites)
    total_credits_low = sum(p["est_credits_low"] for p in selected_sites)
    total_credits_high = sum(p["est_credits_high"] for p in selected_sites)
    avg_suitability = sum(p["suitability_score"] for p in selected_sites) / len(selected_sites)
    
    # 20-year projection
    credits_20yr = total_credits_mid * 20
    offset_percentage = (total_credits_mid / facility.co2e_2023) * 100 if facility.co2e_2023 > 0 else 0
    
    # Financial estimates ($25-45 per tCO₂e)
    value_low = total_credits_mid * 25
    value_high = total_credits_mid * 45
    
    # Extract warnings
    all_warnings = []
    for site in selected_sites:
        all_warnings.extend(site.get("constraints_warnings", []))
    
    unique_warnings = list(set(all_warnings))
    
    # Check CPCAD proximity
    try:
        protected_areas = geo_service.get_protected_areas_in_buffer(
            facility.latitude, facility.longitude, request.buffer_km
        )
        cpcad_status = f"{len(protected_areas)} protected areas within {request.buffer_km}km" if protected_areas else "No conflicts"
    except:
        cpcad_status = "Assessment pending"
    
    # Build context for Gemini
    ai_prompt = f"""You are an expert carbon offset consultant. Generate a professional, comprehensive carbon offset project brief for regulatory submission.

FACILITY INFORMATION:
- Name: {facility.name}
- Location: {facility.province}, Canada
- Industry: {facility.naics_description} (NAICS: {facility.naics_code})
- 2023 Emissions: {facility.co2e_2023:,.0f} tCO₂e annually
- OBPS Status: {"Covered under Output-Based Pricing System" if facility.obps_covered else "Voluntary Carbon Market"}

PROJECT DETAILS:
- Project Type: {request.project_type.capitalize()} Offset Project
- Number of Sites Selected: {len(selected_sites)}
- Total Project Area: {total_area_ha:,.1f} hectares
- Average Site Suitability: {avg_suitability:.2f}/1.0

CARBON CREDIT ESTIMATES:
- Annual Credits (Mid Estimate): {total_credits_mid:,.0f} tCO₂e/year
- Annual Range: {total_credits_low:,.0f} - {total_credits_high:,.0f} tCO₂e/year
- 20-Year Total: {credits_20yr:,.0f} tCO₂e
- Facility Emissions Offset: {offset_percentage:.1f}% of annual emissions
- Estimated Annual Value: ${value_low:,.0f} - ${value_high:,.0f} CAD

REGULATORY & COMPLIANCE:
- CPCAD Protected Areas: {cpcad_status}
- Site Constraints: {', '.join(unique_warnings) if unique_warnings else 'All sites meet baseline criteria'}

Generate a comprehensive brief with these sections:

1. EXECUTIVE SUMMARY - Compelling 2-3 paragraph overview of the project opportunity

2. FACILITY EMISSIONS PROFILE - Analysis of current emissions and OBPS implications

3. SITE SELECTION METHODOLOGY - Explain spatial analysis approach and suitability scoring

4. CARBON CREDIT CALCULATIONS - Detailed methodology using Canada Afforestation Protocol v2.1
   - Include realistic variance in estimates (±10-15% range based on site conditions)
   - Explain factors affecting variance (soil quality, climate zone, tree species mix)

5. 20-YEAR IMPACT PROJECTION - Environmental and economic impact over project lifetime
   - Show realistic year-over-year variance in sequestration rates
   - Account for establishment period (years 1-5) with lower rates
   - Peak sequestration period (years 10-20)

6. REGULATORY COMPLIANCE PATHWAY - CPCAD considerations, indigenous consultation (if needed), OBPS integration

7. ECOSYSTEM CO-BENEFITS - Biodiversity, watershed, air quality improvements beyond carbon

8. CORPORATE & REPUTATIONAL BENEFITS - Specific to the facility's industry sector:
   - Brand enhancement and ESG reporting advantages
   - Stakeholder relations and social license to operate
   - Competitive positioning in the industry
   - Alignment with corporate sustainability commitments
   - Positive media opportunities and community relations
   - Employee engagement and recruitment benefits
   - Regulatory goodwill and relationship building

9. RISK ASSESSMENT - Address identified constraints, mitigation strategies, success factors

10. IMPLEMENTATION TIMELINE - Phased approach from due diligence to verification

11. FINANCIAL ANALYSIS - Cost estimates, revenue potential, ROI considerations

12. NEXT STEPS - Specific actionable items with timeline

FORMATTING REQUIREMENTS:
- Use proper markdown hierarchy: # for main sections, ## for subsections, ### for sub-subsections
- Add blank lines between sections for readability
- Use **bold** for emphasis on key metrics and terms
- Use bullet points and numbered lists where appropriate
- Include data tables in markdown format where relevant
- Keep paragraphs concise (3-5 sentences each)
- Add horizontal rules (---) between major sections
- Use > blockquotes for important notes or warnings

Use professional tone, cite Canadian regulations, include data-driven insights.
"""

    # Generate brief with Gemini
    if not GEMINI_AVAILABLE:
        raise HTTPException(status_code=503, detail="Gemini AI not configured. Set GOOGLE_API_KEY in environment.")
    
    try:
        model = genai.GenerativeModel('gemini-2.0-flash-exp')
        response = model.generate_content(ai_prompt)
        brief_markdown = response.text
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI generation failed: {str(e)}")
    
    # Generate chart data
    credit_projection = [
        {
            "year": 2024 + i,
            "annual": total_credits_mid,
            "cumulative": total_credits_mid * (i + 1)
        }
        for i in range(20)
    ]
    
    charts = {
        "credit_projection": credit_projection,
        "emissions_comparison": {
            "facility_emissions": facility.co2e_2023,
            "annual_offset": total_credits_mid,
            "offset_percentage": offset_percentage
        },
        "site_distribution": [
            {
                "id": s["id"],
                "area_ha": s["area_ha"],
                "credits": s["est_credits_mid"],
                "suitability": s["suitability_score"]
            }
            for s in selected_sites
        ]
    }
    
    # Calculate impact data
    impact_data = calculate_project_impacts(
        total_area_ha,
        total_credits_mid,
        request.project_type,
        facility.co2e_2023
    )
    
    return {
        "success": True,
        "brief_markdown": brief_markdown,
        "charts": charts,
        "metadata": {
            "facility_id": facility.id,
            "facility_name": facility.name,
            "facility_industry": facility.naics_description or "Industrial Facility",
            "facility_emissions_2023": facility.co2e_2023,
            "facility_latitude": facility.latitude,
            "facility_longitude": facility.longitude,
            "project_type": request.project_type,
            "sites_count": len(selected_sites),
            "total_area_ha": total_area_ha,
            "total_credits_annual": total_credits_mid,
            "total_credits_20yr": credits_20yr,
            "offset_percentage": offset_percentage,
            "generated_at": datetime.now().isoformat()
        },
        "impact_data": impact_data
    }

