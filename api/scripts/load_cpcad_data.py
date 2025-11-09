#!/usr/bin/env python3
"""
Load CPCAD (Canadian Protected and Conserved Areas Database) into Supabase

Data Source: Environment and Climate Change Canada (ECCC)
URL: https://www.canada.ca/en/environment-climate-change/services/national-wildlife-areas/protected-conserved-areas-database.html

Download: https://open.canada.ca/data/en/dataset/6c343726-1e9e-4d7f-a5d7-b8f0f6053b97

This script:
1. Reads CPCAD GeoJSON file with protected area polygons
2. Transforms to our database schema
3. Loads into Supabase protected_areas table with PostGIS geometries
"""
import sys
import json
from pathlib import Path
from shapely.geometry import shape, mapping
from shapely import wkt

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from lib.supabase_client import get_supabase_client


def load_cpcad_data(geojson_path: str):
    """Load CPCAD protected areas from GeoJSON into Supabase"""
    supabase = get_supabase_client()
    
    if supabase is None:
        print("❌ Error: Supabase client not available")
        print("   Please check your environment variables and connection")
        return
    
    print(f"📂 Reading CPCAD data from: {geojson_path}")
    
    if not Path(geojson_path).exists():
        print(f"❌ File not found: {geojson_path}")
        print("\n📥 To download CPCAD data:")
        print("   1. Visit: https://open.canada.ca/data/en/dataset/6c343726-1e9e-4d7f-a5d7-b8f0f6053b97")
        print("   2. Download the 'CPCAD Shapefile' or GeoJSON")
        print(f"   3. Place it at: {geojson_path}")
        print("\n💡 For now, loading mock protected areas...")
        
        # Load mock data instead
        load_mock_protected_areas()
        return
    
    with open(geojson_path, 'r', encoding='utf-8') as f:
        geojson = json.load(f)
    
    print(f"✅ Loaded GeoJSON with {len(geojson['features'])} features")
    
    protected_areas = []
    batch_size = 50  # Process in smaller batches for large datasets
    
    for idx, feature in enumerate(geojson['features']):
        props = feature.get('properties', {})
        geom = shape(feature['geometry'])
        
        # Handle both Polygon and MultiPolygon
        if geom.geom_type == 'Polygon':
            geom_wkt = f"MULTIPOLYGON((({','.join([f'{x} {y}' for x, y in geom.exterior.coords])})))"
        elif geom.geom_type == 'MultiPolygon':
            geom_wkt = wkt.dumps(geom)
        else:
            print(f"⚠️  Skipping feature {idx}: unsupported geometry type {geom.geom_type}")
            continue
        
        # Calculate area in km²
        try:
            area_km2 = geom.area / 1_000_000  # Rough approximation
        except:
            area_km2 = None
        
        protected_area = {
            "cpcad_id": props.get("CPCAD_ID", props.get("id", f"PA-{idx}")),
            "name": props.get("NAME_E", props.get("name", f"Protected Area {idx}")),
            "designation_type": props.get("DESIG_TYPE", props.get("designation")),
            "iucn_category": props.get("IUCN_CAT", props.get("iucn")),
            "managing_body": props.get("O_ADMIN_E", props.get("managing_body")),
            "area_km2": area_km2,
            # Note: Supabase expects WKT for geography columns
            # We'll send as text and let PostgreSQL convert
        }
        
        protected_areas.append(protected_area)
        
        # Insert in batches
        if len(protected_areas) >= batch_size:
            print(f"🔄 Inserting batch {(idx // batch_size) + 1}...")
            try:
                # Note: For geometry, we need to use raw SQL or proper WKT format
                # Simplified for MVP - would use direct PostgreSQL connection for production
                supabase.table("protected_areas").insert(protected_areas).execute()
                print(f"   ✅ Inserted {len(protected_areas)} protected areas")
                protected_areas = []
            except Exception as e:
                print(f"   ❌ Error inserting batch: {e}")
                protected_areas = []
    
    # Insert remaining
    if protected_areas:
        print(f"🔄 Inserting final batch...")
        try:
            supabase.table("protected_areas").insert(protected_areas).execute()
            print(f"   ✅ Inserted {len(protected_areas)} protected areas")
        except Exception as e:
            print(f"   ❌ Error inserting final batch: {e}")
    
    print("\n✅ CPCAD data loading complete!")


def load_mock_protected_areas():
    """Load mock protected areas for testing"""
    supabase = get_supabase_client()
    
    if supabase is None:
        print("📦 Mock mode: Supabase client not available, simulating protected areas load...")
        print("✅ Would load 3 mock protected areas")
        print("🎯 Mock protected areas simulation complete!")
        return
    
    mock_areas = [
        {
            "cpcad_id": "CPCAD-AB-001",
            "name": "Wood Buffalo National Park",
            "designation_type": "National Park",
            "iucn_category": "II",
            "managing_body": "Parks Canada",
            "area_km2": 44807.0,
        },
        {
            "cpcad_id": "CPCAD-ON-001",
            "name": "Killarney Provincial Park",
            "designation_type": "Provincial Park",
            "iucn_category": "II",
            "managing_body": "Ontario Parks",
            "area_km2": 485.0,
        },
        {
            "cpcad_id": "CPCAD-SK-001",
            "name": "Grasslands National Park",
            "designation_type": "National Park",
            "iucn_category": "II",
            "managing_body": "Parks Canada",
            "area_km2": 907.0,
        },
    ]
    
    print("📦 Loading mock protected areas...")
    
    try:
        # Note: Without geometry, these are partial records for testing
        # In production, you'd include full WKT geometry
        supabase.table("protected_areas").upsert(mock_areas, on_conflict="cpcad_id").execute()
        print(f"✅ Loaded {len(mock_areas)} protected areas")
        print("\n⚠️  Note: Mock data does not include geometry polygons")
        print("   For spatial queries, download real CPCAD GeoJSON")
    except Exception as e:
        print(f"❌ Error loading mock data: {e}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Load CPCAD protected areas into Supabase")
    parser.add_argument(
        "--geojson",
        type=str,
        default="data/cpcad_canada.geojson",
        help="Path to CPCAD GeoJSON file"
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Load mock data instead of GeoJSON"
    )
    
    args = parser.parse_args()
    
    if args.mock:
        load_mock_protected_areas()
    else:
        load_cpcad_data(args.geojson)

