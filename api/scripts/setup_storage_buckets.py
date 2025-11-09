#!/usr/bin/env python3
"""
Set up Supabase Storage buckets for geospatial data
"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from lib.supabase_client import get_supabase_client


def setup_storage_buckets():
    """Create Supabase Storage buckets for the application"""
    supabase = get_supabase_client()
    
    if supabase is None:
        print("❌ Error: Supabase client not available")
        print("   Please check your environment variables and connection")
        return
    
    print("🪣 Setting up Supabase Storage buckets...")
    
    buckets_to_create = [
        {
            "name": "geospatial-data",
            "public": True,
            "file_size_limit": 52428800,  # 50MB
            "allowed_mime_types": [
                "application/json",
                "application/geo+json",
                "application/vnd.google-earth.kml+xml",
                "image/tiff",
                "image/geotiff",
            ]
        },
        {
            "name": "satellite-imagery",
            "public": True,
            "file_size_limit": 104857600,  # 100MB
            "allowed_mime_types": [
                "image/tiff",
                "image/geotiff",
                "image/png",
                "image/jpeg",
            ]
        },
        {
            "name": "project-exports",
            "public": False,
            "file_size_limit": 10485760,  # 10MB
            "allowed_mime_types": [
                "application/pdf",
                "application/json",
                "text/csv",
            ]
        },
    ]
    
    for bucket_config in buckets_to_create:
        bucket_name = bucket_config["name"]
        
        try:
            # Check if bucket exists
            existing = supabase.storage.list_buckets()
            bucket_exists = any(b.name == bucket_name for b in existing)
            
            if bucket_exists:
                print(f"   ✅ Bucket '{bucket_name}' already exists")
            else:
                # Create bucket
                supabase.storage.create_bucket(
                    bucket_name,
                    options={
                        "public": bucket_config["public"],
                        "fileSizeLimit": bucket_config["file_size_limit"],
                        "allowedMimeTypes": bucket_config["allowed_mime_types"],
                    }
                )
                print(f"   ✅ Created bucket '{bucket_name}'")
        
        except Exception as e:
            print(f"   ❌ Error with bucket '{bucket_name}': {e}")
    
    print("\n✅ Storage bucket setup complete!")
    print("\n📁 Available buckets:")
    print("   - geospatial-data: For CPCAD GeoJSON, DEM rasters, etc.")
    print("   - satellite-imagery: For Sentinel-2 imagery, NDVI maps")
    print("   - project-exports: For PDF briefs, CSV exports (private)")


def upload_sample_file():
    """Example of uploading a file to Supabase Storage"""
    supabase = get_supabase_client()
    
    if supabase is None:
        print("❌ Error: Supabase client not available for file upload")
        return
    
    # Example: Upload a sample GeoJSON
    sample_geojson = {
        "type": "FeatureCollection",
        "features": []
    }
    
    import json
    content = json.dumps(sample_geojson)
    
    try:
        supabase.storage.from_("geospatial-data").upload(
            "samples/example.geojson",
            content.encode('utf-8'),
            {"content-type": "application/json"}
        )
        print("✅ Uploaded sample file")
        
        # Get public URL
        url = supabase.storage.from_("geospatial-data").get_public_url("samples/example.geojson")
        print(f"   Public URL: {url}")
    except Exception as e:
        print(f"⚠️  Upload example: {e}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Set up Supabase Storage buckets")
    parser.add_argument(
        "--example",
        action="store_true",
        help="Upload a sample file to test storage"
    )
    
    args = parser.parse_args()
    
    setup_storage_buckets()
    
    if args.example:
        print("\n📤 Uploading sample file...")
        upload_sample_file()

