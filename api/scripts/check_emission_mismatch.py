#!/usr/bin/env python3
"""
Check why emission records are missing from database
"""
import sys
import pandas as pd
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))
from lib.supabase_client import get_supabase_client

def check_emission_mismatch(csv_path: str):
    """Check which emissions aren't being loaded"""
    
    print("Checking emission record mismatch...")
    print("=" * 70)
    
    # Read the CSV
    df = pd.read_csv(csv_path)
    
    # Column names
    facility_id_col = "Facility GHGRP ID No. / Installation No d'identification du PDGES"
    facility_name_col = "Facility Name / Nom de l'installation"
    lat_col = "Latitude"
    lon_col = "Longitude"
    total_emissions_col = "Total Facility Emissions (tonnes CO2e) / Émissions totales de l'installation (tonnes éq. CO2)"
    year_col = "Reference Year / Année de référence"
    
    # Get facilities from DB
    supabase = get_supabase_client()
    db_facilities_result = supabase.table("facilities").select("id").limit(10000).execute()
    
    # Paginate to get all facilities
    all_db_facilities = []
    offset = 0
    page_size = 1000
    while True:
        result = supabase.table("facilities").select("id").range(offset, offset + page_size - 1).execute()
        if not result.data:
            break
        all_db_facilities.extend([f['id'] for f in result.data])
        if len(result.data) < page_size:
            break
        offset += page_size
    
    db_facility_ids = set(all_db_facilities)
    print(f"Facilities in DB: {len(db_facility_ids)}")
    
    # Get emissions from DB
    all_db_emissions = []
    offset = 0
    while True:
        result = supabase.table("emissions").select("facility_id, year").range(offset, offset + page_size - 1).execute()
        if not result.data:
            break
        all_db_emissions.extend(result.data)
        if len(result.data) < page_size:
            break
        offset += page_size
    
    db_emission_keys = set((e['facility_id'], e['year']) for e in all_db_emissions)
    print(f"Emission records in DB: {len(db_emission_keys)}")
    
    # Group by facility in CSV
    facility_groups = df.groupby(facility_id_col).first()
    
    # Check which facilities have valid coordinates
    facilities_with_coords = 0
    facilities_without_coords = []
    
    for facility_id, row in facility_groups.iterrows():
        lat = row[lat_col]
        lon = row[lon_col]
        
        if pd.notna(lat) and lat != 0 and pd.notna(lon) and lon != 0:
            facilities_with_coords += 1
        else:
            facilities_without_coords.append(facility_id)
    
    print(f"Facilities with valid coordinates in CSV: {facilities_with_coords}")
    print(f"Facilities without valid coordinates: {len(facilities_without_coords)}")
    
    # Now check emissions
    csv_emissions = {}  # (facility_id, year) -> co2e
    
    for facility_id, row in facility_groups.iterrows():
        facility_rows = df[df[facility_id_col] == facility_id]
        total_co2e = facility_rows[total_emissions_col].iloc[0] if len(facility_rows) > 0 else 0
        year = int(facility_rows[year_col].iloc[0]) if len(facility_rows) > 0 else 2023
        
        if pd.notna(total_co2e) and total_co2e > 0:
            csv_emissions[(str(facility_id), year)] = total_co2e
    
    print(f"\nValid emission records in CSV: {len(csv_emissions)}")
    
    # Find emissions that should be in DB but aren't
    missing_emissions = []
    for (facility_id, year), co2e in csv_emissions.items():
        # Check if facility is in DB
        if facility_id in db_facility_ids:
            # Check if emission record is in DB
            if (facility_id, year) not in db_emission_keys:
                missing_emissions.append({
                    'facility_id': facility_id,
                    'year': year,
                    'co2e': co2e
                })
    
    print(f"Missing emission records (facility in DB, emission not in DB): {len(missing_emissions)}")
    
    if missing_emissions:
        print("\n📋 Sample of missing emissions:")
        for i, emission in enumerate(missing_emissions[:10], 1):
            # Get facility name
            facility_row = facility_groups.loc[emission['facility_id']]
            name = facility_row[facility_name_col]
            print(f"  {i}. {emission['facility_id']}: {name}")
            print(f"     Year: {emission['year']}, CO2e: {emission['co2e']:,.0f} tonnes")
    
    # Check emissions in DB that reference non-existent facilities
    print(f"\n" + "=" * 70)
    emissions_without_facility = []
    for facility_id, year in db_emission_keys:
        if facility_id not in db_facility_ids:
            emissions_without_facility.append((facility_id, year))
    
    if emissions_without_facility:
        print(f"⚠️  Found {len(emissions_without_facility)} emission records in DB referencing non-existent facilities!")
        print("   This shouldn't happen due to foreign key constraints.")
    
    print(f"\n" + "=" * 70)
    print("SUMMARY:")
    print("=" * 70)
    print(f"Expected emissions in DB: {len([k for k in csv_emissions.keys() if k[0] in db_facility_ids])}")
    print(f"Actual emissions in DB: {len(db_emission_keys)}")
    print(f"Missing emissions: {len(missing_emissions)}")
    
    if len(missing_emissions) > 0:
        print(f"\n⚠️  Action needed: {len(missing_emissions)} emission records need to be loaded")
        return False
    else:
        print(f"\n✅ All expected emissions are loaded!")
        return True

if __name__ == "__main__":
    csv_path = "data/GHGRP_FacilityData2023.csv"
    check_emission_mismatch(csv_path)

