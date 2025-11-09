#!/usr/bin/env python3
"""
Verify GHGRP Historical Data Load

This script verifies that the GHGRP historical data was loaded correctly:
- Checks record counts in each table
- Verifies years 2021-2023 are present
- Validates emission source types
- Reports data completeness
"""
import sys
from pathlib import Path
from collections import Counter

sys.path.append(str(Path(__file__).parent.parent))

from lib.supabase_client import get_supabase_client


def verify_ghgrp_load():
    """Verify GHGRP historical data load"""
    
    supabase = get_supabase_client()
    
    if supabase is None:
        print("Error: Supabase client not available")
        return False
    
    print("GHGRP Historical Data Verification")
    print("=" * 70)
    
    all_passed = True
    
    # 1. Check facilities table
    print("\n1. Facilities Table")
    print("-" * 70)
    try:
        facilities_result = supabase.table("facilities").select("id, company_legal_name", count="exact").execute()
        facility_count = facilities_result.count
        
        # Check how many have contact info
        with_contact = len([f for f in facilities_result.data if f.get('company_legal_name')])
        
        print(f"   Total facilities: {facility_count}")
        print(f"   With company info: {with_contact}")
        
        if facility_count > 0:
            print("   ✅ Facilities table populated")
        else:
            print("   ❌ Facilities table is empty")
            all_passed = False
    except Exception as e:
        print(f"   ❌ Error querying facilities: {e}")
        all_passed = False
    
    # 2. Check emissions table
    print("\n2. Emissions Table (Historical)")
    print("-" * 70)
    try:
        emissions_result = supabase.table("emissions").select("id, year", count="exact").execute()
        emissions_count = emissions_result.count
        
        # Get year distribution
        years = [e['year'] for e in emissions_result.data]
        year_counts = Counter(years)
        
        print(f"   Total emission records: {emissions_count}")
        print(f"   Years present: {sorted(year_counts.keys())}")
        for year in sorted(year_counts.keys()):
            print(f"     {year}: {year_counts[year]} records")
        
        # Check for 2021-2023
        expected_years = {2021, 2022, 2023}
        present_years = set(year_counts.keys())
        
        if expected_years.issubset(present_years):
            print("   ✅ All expected years (2021-2023) are present")
        else:
            missing = expected_years - present_years
            print(f"   ⚠️  Missing years: {missing}")
        
        if emissions_count > 0:
            print("   ✅ Emissions table populated")
        else:
            print("   ❌ Emissions table is empty")
            all_passed = False
    except Exception as e:
        print(f"   ❌ Error querying emissions: {e}")
        all_passed = False
    
    # 3. Check emission_sources table
    print("\n3. Emission Sources Table")
    print("-" * 70)
    try:
        sources_result = supabase.table("emission_sources").select("id, source_type", count="exact").limit(10000).execute()
        sources_count = sources_result.count
        
        # Get source type distribution
        source_types = [s['source_type'] for s in sources_result.data]
        type_counts = Counter(source_types)
        
        print(f"   Total source records: {sources_count}")
        print(f"   Unique source types: {len(type_counts)}")
        print(f"   Top 10 source types:")
        for source_type, count in type_counts.most_common(10):
            print(f"     {source_type}: {count}")
        
        if sources_count > 0:
            print("   ✅ Emission sources table populated")
        else:
            print("   ❌ Emission sources table is empty")
            all_passed = False
    except Exception as e:
        print(f"   ❌ Error querying emission sources: {e}")
        print(f"      This table may not exist - run migration first")
        all_passed = False
    
    # 4. Check ghg_details table
    print("\n4. GHG Details Table")
    print("-" * 70)
    try:
        ghg_result = supabase.table("ghg_details").select("id, co2_tonnes, ch4_tonnes", count="exact").limit(1000).execute()
        ghg_count = ghg_result.count
        
        # Calculate statistics
        if ghg_result.data:
            co2_values = [float(g['co2_tonnes']) for g in ghg_result.data if g.get('co2_tonnes')]
            ch4_values = [float(g['ch4_tonnes']) for g in ghg_result.data if g.get('ch4_tonnes')]
            
            print(f"   Total GHG detail records: {ghg_count}")
            if co2_values:
                print(f"   CO2 statistics:")
                print(f"     Min: {min(co2_values):,.2f} tonnes")
                print(f"     Max: {max(co2_values):,.2f} tonnes")
                print(f"     Avg: {sum(co2_values)/len(co2_values):,.2f} tonnes")
            if ch4_values:
                print(f"   CH4 statistics:")
                print(f"     Min: {min(ch4_values):,.6f} tonnes")
                print(f"     Max: {max(ch4_values):,.6f} tonnes")
                print(f"     Avg: {sum(ch4_values)/len(ch4_values):,.6f} tonnes")
        
        if ghg_count > 0:
            print("   ✅ GHG details table populated")
        else:
            print("   ❌ GHG details table is empty")
            all_passed = False
    except Exception as e:
        print(f"   ❌ Error querying GHG details: {e}")
        print(f"      This table may not exist - run migration first")
        all_passed = False
    
    # 5. Data consistency checks
    print("\n5. Data Consistency")
    print("-" * 70)
    try:
        # Check that emission totals match across tables
        # Get a sample facility-year combo
        if emissions_result.data:
            sample = emissions_result.data[0]
            facility_id = sample['facility_id'] if 'facility_id' in sample else None
            year = sample['year']
            
            if facility_id:
                # Get emission total
                emission_total = supabase.table("emissions").select("co2e_tonnes").eq("facility_id", facility_id).eq("year", year).execute()
                
                # Get sum of sources
                sources_sum = supabase.table("emission_sources").select("total_co2e_tonnes").eq("facility_id", facility_id).eq("year", year).execute()
                
                if emission_total.data and sources_sum.data:
                    total = float(emission_total.data[0]['co2e_tonnes'])
                    sources_total = sum(float(s['total_co2e_tonnes']) for s in sources_sum.data)
                    
                    diff_pct = abs(total - sources_total) / total * 100 if total > 0 else 0
                    
                    print(f"   Sample consistency check ({facility_id}, {year}):")
                    print(f"     Emissions total: {total:,.2f} tonnes CO2e")
                    print(f"     Sources sum: {sources_total:,.2f} tonnes CO2e")
                    print(f"     Difference: {diff_pct:.2f}%")
                    
                    if diff_pct < 1:  # Allow 1% tolerance for rounding
                        print("   ✅ Data is consistent")
                    else:
                        print(f"   ⚠️  Data mismatch detected ({diff_pct:.2f}% difference)")
    except Exception as e:
        print(f"   ⚠️  Could not perform consistency check: {e}")
    
    # Final summary
    print("\n" + "=" * 70)
    print("VERIFICATION SUMMARY")
    print("=" * 70)
    
    if all_passed:
        print("✅ All checks passed - GHGRP historical data loaded successfully!")
        return True
    else:
        print("❌ Some checks failed - please review the errors above")
        print("\nCommon issues:")
        print("  - Migration not applied: Run migration first (see MIGRATION_INSTRUCTIONS.md)")
        print("  - Data not loaded: Run load_ghgrp_historical.py")
        print("  - Empty tables: Check that GHGRP.csv exists and has data")
        return False


if __name__ == "__main__":
    success = verify_ghgrp_load()
    sys.exit(0 if success else 1)

