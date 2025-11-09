# Lythos - Carbon Offset Platform

Carbon offset feasibility assessment for industrial facilities. Find high-emission sites, analyze emissions, and generate ranked offset polygons with credit estimates.

## Tech Stack

- **Frontend**: Next.js 16, TypeScript, Tailwind CSS
- **UI**: shadcn/ui components
- **Maps**: Mapbox GL JS
- **Charts**: Recharts
- **Backend**: FastAPI (Python)
- **Database**: Supabase PostgreSQL + PostGIS
- **Auth**: Supabase Auth
- **Storage**: Supabase Storage
- **Geospatial**: PostGIS, GeoPandas

## Features

- **Map Discovery**: Interactive map with facility markers sized by emissions
- **Facility Analysis**: 5-year emissions trends, co-pollutants, compliance status
- **Credit Builder**: Generate ranked offset sites with credit estimates
- **Project Types**: Reforestation, wetland, grassland restoration
- **Suitability Scoring**: Spatial analysis with protected area constraints
- **User Projects**: Authentication and project management

## Project Structure

```
├── api/          # FastAPI backend
├── web/          # Next.js frontend
├── scripts/      # Data processing
└── extra/        # Additional resources
```
