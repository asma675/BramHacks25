#!/usr/bin/env python3
"""
Test Supabase integration and PostGIS spatial queries
"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from lib.supabase_client import get_supabase_client


def test_connection():
    """Test basic Supabase connection"""
    print("\n🔗 Testing Supabase connection...")
    
    try:
        supabase = get_supabase_client()
        
        if supabase is None:
            print("❌ Connection failed: Supabase client not available")
            return False
        
        # Try a simple query
        response = supabase.table("facilities").select("id", count="exact").limit(1).execute()
        
        print(f"✅ Connected to Supabase")
        print(f"   Total facilities in database: {response.count}")
        return True
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        return False


def test_postgis_extension():
    """Test if PostGIS is enabled"""
    print("\n🌍 Testing PostGIS extension...")
    
    try:
        supabase = get_supabase_client()
        
        if supabase is None:
            print("❌ PostGIS test failed: Supabase client not available")
            return False
        
        # Check PostGIS version (requires RPC or raw SQL)
        # For now, just test a spatial function exists
        response = supabase.rpc("calculate_distance_km", {
            "lat1": 57.04,
            "lng1": -111.64,
            "lat2": 57.05,
            "lng2": -111.65
        }).execute()
        
        distance = response.data
        print(f"✅ PostGIS functions working")
        print(f"   Test distance calculation: {distance:.2f} km")
        return True
    except Exception as e:
        print(f"❌ PostGIS test failed: {e}")
        print(f"   Make sure to run the spatial functions migration:")
        print(f"   api/supabase_migrations/20240102_spatial_functions.sql")
        return False


def test_facility_queries():
    """Test facility data queries"""
    print("\n🏭 Testing facility queries...")
    
    try:
        supabase = get_supabase_client()
        
        if supabase is None:
            print("❌ Facility queries failed: Supabase client not available")
            return False
        
        # Test 1: Get all facilities
        response = supabase.table("facilities").select("id, name", count="exact").limit(5).execute()
        print(f"✅ Query all facilities: {response.count} total")
        for f in response.data[:3]:
            print(f"   - {f['id']}: {f['name']}")
        
        # Test 2: Get facility with emissions
        response = supabase.table("facilities").select(
            "id, name, emissions(year, co2e_tonnes)"
        ).limit(1).single().execute()
        
        if response.data:
            facility = response.data
            print(f"✅ Query with emissions join")
            print(f"   {facility['name']}: {len(facility.get('emissions', []))} emission records")
        
        return True
    except Exception as e:
        print(f"❌ Facility queries failed: {e}")
        return False


def test_spatial_queries():
    """Test PostGIS spatial queries"""
    print("\n📍 Testing PostGIS spatial queries...")
    
    try:
        supabase = get_supabase_client()
        
        if supabase is None:
            print("❌ Spatial queries failed: Supabase client not available")
            return False
        
        # Test protected area intersection check
        response = supabase.rpc("check_cpcad_intersection", {
            "center_lat": 57.04,
            "center_lng": -111.64,
            "buffer_km": 50.0
        }).execute()
        
        print(f"✅ CPCAD intersection check")
        print(f"   Found {len(response.data)} protected areas within 50km")
        
        for pa in response.data[:3]:
            print(f"   - {pa['name']}: {pa['distance_km']:.1f} km away")
        
        return True
    except Exception as e:
        print(f"❌ Spatial queries failed: {e}")
        print(f"   Make sure protected areas are loaded and spatial functions exist")
        return False


def test_suitability_generation():
    """Test suitability polygon generation"""
    print("\n🎯 Testing suitability polygon generation...")
    
    try:
        supabase = get_supabase_client()
        
        if supabase is None:
            print("❌ Suitability generation failed: Supabase client not available")
            return False
        
        # First, check if we have any facilities
        facilities = supabase.table("facilities").select("id, name, latitude, longitude").limit(1).execute()
        
        if not facilities.data:
            print(f"⚠️  No facilities in database. Run load_ghgrp_data.py first")
            return False
        
        facility = facilities.data[0]
        print(f"   Testing with facility: {facility['name']}")
        
        # Call suitability generation function
        response = supabase.rpc("generate_suitable_sites", {
            "p_facility_id": facility["id"],
            "p_buffer_km": 20.0,
            "p_project_type": "reforestation",
            "p_exclude_cpcad": True,
            "p_num_sites": 5
        }).execute()
        
        print(f"✅ Generated {len(response.data)} suitable sites")
        
        for site in response.data[:3]:
            print(f"   - {site['site_id']}: {site['area_ha']:.1f} ha, score: {site['suitability_score']:.2f}")
        
        return True
    except Exception as e:
        print(f"❌ Suitability generation failed: {e}")
        print(f"   Make sure to run: api/supabase_migrations/20240103_suitability_functions.sql")
        return False


def run_all_tests():
    """Run all integration tests"""
    print("="*60)
    print("Lythos Supabase Integration Tests")
    print("="*60)
    
    results = {
        "Connection": test_connection(),
        "PostGIS Extension": test_postgis_extension(),
        "Facility Queries": test_facility_queries(),
        "Spatial Queries": test_spatial_queries(),
        "Suitability Generation": test_suitability_generation(),
    }
    
    print("\n" + "="*60)
    print("Test Results Summary")
    print("="*60)
    
    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status:10} {test_name}")
    
    total = len(results)
    passed = sum(results.values())
    
    print(f"\n{passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed! Supabase integration is working correctly.")
    else:
        print("\n⚠️  Some tests failed. Check the error messages above.")
        print("   Make sure you've:")
        print("   1. Created Supabase project and set environment variables")
        print("   2. Run all database migrations")
        print("   3. Loaded facility data with: python scripts/load_ghgrp_data.py --mock")
    
    return passed == total


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)

