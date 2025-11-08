from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import facilities_router, suitability_router

# Try to import projects router (requires Supabase)
try:
    from routers.projects import router as projects_router
    PROJECTS_AVAILABLE = True
except:
    PROJECTS_AVAILABLE = False
    print("⚠️  Projects router not available (Supabase not configured)")

app = FastAPI(
    title="Lythos API",
    description="Carbon offset feasibility assessment API for industrial facilities",
    version="1.0.0",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)

# Include routers
app.include_router(facilities_router)
app.include_router(suitability_router)

if PROJECTS_AVAILABLE:
    app.include_router(projects_router)
    print("✅ Projects API enabled")


@app.get("/health")
def health():
    return {"ok": True, "service": "Lythos API"}


@app.get("/")
def root():
    return {
        "message": "Lythos API - Carbon Offset Feasibility Assessment",
        "docs": "/docs",
        "health": "/health",
    }
