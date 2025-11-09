from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import facilities_router, suitability_router, projects_router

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
app.include_router(projects_router)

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
