#!/usr/bin/env python3
"""
Verify that data was successfully loaded into Supabase
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from lib.supabase_client import get_supabase_client

def verify_data():
    """Verify data was loaded successfully"""
    supabase = get_supabase_client()
    
    if supabase is None:
        print("❌ Error: Supabase client not available")
        return
    
    print("🔍 Verifying data load...\n")
    
    # Count facilities
    try:
        facilities_result = supabase.table("facilities").select("id", count="exact").execute()
        facility_count = facilities_result.count
        print(f"✅ Facilities in database: {facility_count}")
    except Exception as e:
        print(f"❌ Error querying facilities: {e}")
        return
    
    # Count emissions
    try:
        emissions_result = supabase.table("emissions").select("id", count="exact").execute()
        emissions_count = emissions_result.count
        print(f"✅ Emission records in database: {emissions_count}")
    except Exception as e:
        print(f"❌ Error querying emissions: {e}")
        return
    
    # Get top 10 emitters
    try:
        top_emitters = supabase.table("facilities").select(
            "id, name, province, emissions(co2e_tonnes, year)"
        ).execute()
        
        # Find facilities with 2023 emissions and sort
        facilities_with_2023 = []
        for facility in top_emitters.data:
            for emission in facility.get("emissions", []):
                if emission["year"] == 2023:
                    facilities_with_2023.append({
                        "id": facility["id"],
                        "name": facility["name"],
                        "province": facility["province"],
                        "co2e_2023": emission["co2e_tonnes"]
                    })
                    break
        
        # Sort by emissions
        facilities_with_2023.sort(key=lambda x: x["co2e_2023"], reverse=True)
        
        print(f"\n📊 Top 10 Emitters (2023):")
        for i, facility in enumerate(facilities_with_2023[:10], 1):
            print(f"   {i}. {facility['name']} ({facility['province']})")
            print(f"      {facility['co2e_2023']:,.0f} tonnes CO₂e")
        
    except Exception as e:
        print(f"⚠️  Could not fetch top emitters: {e}")
    
    # Get province distribution
    try:
        provinces = supabase.table("facilities").select("province").execute()
        province_counts = {}
        for facility in provinces.data:
            prov = facility["province"]
            province_counts[prov] = province_counts.get(prov, 0) + 1
        
        print(f"\n🗺️  Facilities by Province:")
        for prov, count in sorted(province_counts.items(), key=lambda x: x[1], reverse=True):
            print(f"   {prov}: {count} facilities")
        
    except Exception as e:
        print(f"⚠️  Could not fetch province distribution: {e}")
    
    print(f"\n✅ Data verification complete!")

if __name__ == "__main__":
    verify_data()

