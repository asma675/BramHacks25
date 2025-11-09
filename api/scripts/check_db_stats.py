#!/usr/bin/env python3
"""
Quick database statistics check
"""
import sys
from pathlib import Path
from collections import Counter

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from lib.supabase_client import get_supabase_client

def main():
    supabase = get_supabase_client()
    
    if supabase is None:
        print("ERROR: Supabase client not available")
        return
    
    print("Database Statistics")
    print("=" * 50)
    
    # Count facilities
    facilities_result = supabase.table("facilities").select("id", count="exact").execute()
    print(f"Total Facilities: {facilities_result.count}")
    
    # Count emissions
    emissions_result = supabase.table("emissions").select("id", count="exact").execute()
    print(f"Total Emission Records: {emissions_result.count}")
    
    # Province distribution
    provinces_result = supabase.table("facilities").select("province").execute()
    province_counts = Counter([f['province'] for f in provinces_result.data])
    
    print("\nFacilities by Province:")
    for province, count in sorted(province_counts.items(), key=lambda x: x[1], reverse=True):
        print(f"  {province}: {count}")
    
    print("\nData load successful!")

if __name__ == "__main__":
    main()

