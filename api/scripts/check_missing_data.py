#!/usr/bin/env python3
"""
Check for facilities with missing/empty fields that weren't loaded
"""
import sys
import pandas as pd
from pathlib import Path
from collections import defaultdict

sys.path.append(str(Path(__file__).parent.parent))
from lib.supabase_client import get_supabase_client

def check_missing_data(csv_path: str):
    """Check what data wasn't loaded and why"""
    
    print("Analyzing missing/empty fields in GHGRP data...")
    print("=" * 70)
    
    # Read the CSV
    try:
        df = pd.read_csv(csv_path)
        print(f"Total rows in CSV: {len(df)}")
    except Exception as e:
        print(f"Error reading CSV: {e}")
        return
    
    # Column names
    facility_id_col = "Facility GHGRP ID No. / Installation No d'identification du PDGES"
    facility_name_col = "Facility Name / Nom de l'installation"
    lat_col = "Latitude"
    lon_col = "Longitude"
    province_col = "Facility Province or Territory / Province ou territoire de l'installation"
    naics_col = "Facility NAICS Code / Code SCIAN de l'installation"
    total_emissions_col = "Total Facility Emissions (tonnes CO2e) / Émissions totales de l'installation (tonnes éq. CO2)"
    
    # Group by facility
    facility_groups = df.groupby(facility_id_col).first()
    total_facilities = len(facility_groups)
    
    print(f"Unique facilities in CSV: {total_facilities}")
    
    # Check what's in the database
    supabase = get_supabase_client()
    if supabase:
        db_facilities = supabase.table("facilities").select("id", count="exact").execute()
        db_count = db_facilities.count
        print(f"Facilities loaded to DB: {db_count}")
        print(f"Missing from DB: {total_facilities - db_count}")
    else:
        print("Warning: Cannot connect to Supabase to check DB")
        db_count = 0
    
    print("\n" + "=" * 70)
    print("Analyzing missing/invalid fields...")
    print("=" * 70)
    
    # Track issues
    issues = defaultdict(list)
    valid_facilities = 0
    
    for facility_id, row in facility_groups.iterrows():
        facility_issues = []
        
        # Check latitude/longitude
        lat = row[lat_col]
        lon = row[lon_col]
        
        if pd.isna(lat) or lat == 0:
            facility_issues.append("missing/invalid latitude")
        if pd.isna(lon) or lon == 0:
            facility_issues.append("missing/invalid longitude")
        
        # Check name
        if pd.isna(row[facility_name_col]) or str(row[facility_name_col]).strip() == "":
            facility_issues.append("missing name")
        
        # Check province
        if pd.isna(row[province_col]) or str(row[province_col]).strip() == "":
            facility_issues.append("missing province")
        
        # Check NAICS code
        if pd.isna(row[naics_col]):
            facility_issues.append("missing NAICS code")
        
        if facility_issues:
            issues[tuple(facility_issues)].append({
                'id': facility_id,
                'name': str(row[facility_name_col])[:50] if pd.notna(row[facility_name_col]) else "N/A",
                'lat': lat,
                'lon': lon,
                'province': str(row[province_col]) if pd.notna(row[province_col]) else "N/A"
            })
        else:
            valid_facilities += 1
    
    print(f"\nFacilities with valid coordinates and data: {valid_facilities}")
    print(f"Facilities with issues: {len(facility_groups) - valid_facilities}")
    
    # Display issues by category
    print("\n" + "=" * 70)
    print("BREAKDOWN OF ISSUES:")
    print("=" * 70)
    
    for issue_types, facilities in sorted(issues.items(), key=lambda x: len(x[1]), reverse=True):
        print(f"\n📋 Issue: {', '.join(issue_types)}")
        print(f"   Count: {len(facilities)} facilities")
        print(f"   Examples:")
        for i, facility in enumerate(facilities[:5], 1):
            print(f"     {i}. {facility['id']}: {facility['name']}")
            print(f"        Province: {facility['province']}, Lat: {facility['lat']}, Lon: {facility['lon']}")
        
        if len(facilities) > 5:
            print(f"     ... and {len(facilities) - 5} more")
    
    # Check emissions data
    print("\n" + "=" * 70)
    print("EMISSIONS DATA ANALYSIS:")
    print("=" * 70)
    
    # Get all facility rows and check emissions
    facilities_with_emissions = df.groupby(facility_id_col)[total_emissions_col].first()
    
    missing_emissions = facilities_with_emissions.isna().sum()
    zero_emissions = (facilities_with_emissions == 0).sum()
    valid_emissions = len(facilities_with_emissions) - missing_emissions - zero_emissions
    
    print(f"Facilities with valid emissions: {valid_emissions}")
    print(f"Facilities with zero emissions: {zero_emissions}")
    print(f"Facilities with missing emissions: {missing_emissions}")
    
    # Check if DB has fewer emission records than expected
    if supabase:
        db_emissions = supabase.table("emissions").select("id", count="exact").execute()
        db_emissions_count = db_emissions.count
        print(f"\nEmission records in DB: {db_emissions_count}")
        print(f"Expected (valid emissions): {valid_emissions}")
        
        if db_emissions_count < valid_emissions:
            diff = valid_emissions - db_emissions_count
            print(f"\n⚠️  Missing {diff} emission records")
            print(f"   This is likely due to facilities without valid coordinates")
            print(f"   (Foreign key constraint requires facility to exist in facilities table)")
    
    print("\n" + "=" * 70)
    print("SUMMARY:")
    print("=" * 70)
    print(f"✅ Loaded successfully: {db_count} facilities")
    print(f"❌ Not loaded (missing lat/lon): {total_facilities - valid_facilities} facilities")
    print(f"📊 Data quality: {(valid_facilities/total_facilities)*100:.1f}% of facilities have complete data")

if __name__ == "__main__":
    csv_path = "data/GHGRP_FacilityData2023.csv"
    check_missing_data(csv_path)

