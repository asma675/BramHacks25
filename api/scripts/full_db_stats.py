#!/usr/bin/env python3
"""
Complete database statistics with pagination
"""
import sys
from pathlib import Path
from collections import Counter

sys.path.append(str(Path(__file__).parent.parent))
from lib.supabase_client import get_supabase_client

def get_all_provinces():
    """Get all provinces with pagination"""
    supabase = get_supabase_client()
    all_facilities = []
    page_size = 1000
    offset = 0
    
    while True:
        result = supabase.table("facilities").select("province").range(offset, offset + page_size - 1).execute()
        
        if not result.data:
            break
        
        all_facilities.extend(result.data)
        
        if len(result.data) < page_size:
            break
        
        offset += page_size
    
    return all_facilities

def main():
    supabase = get_supabase_client()
    
    print("Complete Database Statistics")
    print("=" * 60)
    
    # Count facilities
    facilities_result = supabase.table("facilities").select("id", count="exact").execute()
    total_facilities = facilities_result.count
    print(f"Total Facilities: {total_facilities}")
    
    # Count emissions
    emissions_result = supabase.table("emissions").select("id", count="exact").execute()
    print(f"Total Emission Records: {emissions_result.count}")
    
    # Get all provinces
    print("\nFetching all facility data...")
    all_facilities = get_all_provinces()
    print(f"Retrieved {len(all_facilities)} facilities")
    
    # Province distribution
    province_counts = Counter([f['province'] for f in all_facilities])
    
    print("\nFacilities by Province/Territory:")
    for province, count in sorted(province_counts.items(), key=lambda x: x[1], reverse=True):
        percentage = (count / total_facilities) * 100
        print(f"  {province:3s}: {count:4d} ({percentage:5.1f}%)")
    
    print(f"\nTotal Provinces/Territories: {len(province_counts)}")
    print("\nData successfully loaded into Supabase!")

if __name__ == "__main__":
    main()

