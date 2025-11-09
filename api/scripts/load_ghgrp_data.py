#!/usr/bin/env python3
"""
Load GHGRP (Greenhouse Gas Reporting Program) facility data into Supabase

Data Source: Environment and Climate Change Canada (ECCC)
URL: https://open.canada.ca/data/en/dataset/a8ba14b7-7f23-462a-bdbb-83b0ef629823

This script:
1. Reads GHGRP CSV file with facility emissions data
2. Transforms to our database schema
3. Loads into Supabase facilities and emissions tables
"""
import sys
import pandas as pd
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from lib.supabase_client import get_supabase_client


# Canadian province name to 2-letter code mapping
PROVINCE_CODES = {
    "Alberta": "AB",
    "British Columbia": "BC",
    "Manitoba": "MB",
    "New Brunswick": "NB",
    "Newfoundland and Labrador": "NL",
    "Northwest Territories": "NT",
    "Nova Scotia": "NS",
    "Nunavut": "NU",
    "Ontario": "ON",
    "Prince Edward Island": "PE",
    "Quebec": "QC",
    "Saskatchewan": "SK",
    "Yukon": "YT",
}

# OBPS-covered facilities (from regulations)
# In production, this would be loaded from a CSV or official source
OBPS_FACILITIES = {
    "AB-001",  # Syncrude Canada Ltd
    "AB-002",  # Canadian Natural Resources
    "ON-001",  # Vale Canada Limited  
    "SK-001",  # SaskPower
    "QC-001",  # Rio Tinto Alcan
}


def check_obps_status(facility_id: str) -> bool:
    """Check if facility is covered under OBPS"""
    return facility_id in OBPS_FACILITIES


def calculate_yoy_change(current: float, previous: float | None) -> float | None:
    """Calculate year-over-year percentage change"""
    if previous is None or previous == 0:
        return None
    return ((current - previous) / previous) * 100


def inspect_csv_file(csv_path: str) -> bool:
    """Inspect CSV file structure to help diagnose parsing issues
    
    Returns:
        bool: True if file appears to be a valid CSV, False otherwise
    """
    try:
        print("🔍 Inspecting CSV file structure...")
        with open(csv_path, 'r', encoding='utf-8') as f:
            lines = [f.readline().strip() for _ in range(10)]
        
        print(f"📄 First 10 lines of the file:")
        for i, line in enumerate(lines, 1):
            if line:
                print(f"   Line {i}: {line[:100]}{'...' if len(line) > 100 else ''}")
        
        # Check if this is actually an HTML file
        if lines and any(line.strip().startswith(('<html', '<!DOCTYPE', '<head', '<title')) for line in lines):
            print("\n❌ ERROR: This appears to be an HTML file, not a CSV file!")
            print("🔍 This usually means:")
            print("   1. You downloaded a webpage instead of the actual CSV file")
            print("   2. The download link redirected to an error or login page")
            print("   3. The file was corrupted during download")
            print("\n📥 To fix this:")
            print("   1. Go to: https://open.canada.ca/data/en/dataset/a8ba14b7-7f23-462a-bdbb-83b0ef629823")
            print("   2. Look for 'CSV' or 'Download' links")
            print("   3. Right-click and 'Save As' to download the actual CSV file")
            print("   4. Make sure the downloaded file has a .csv extension")
            return False
        
        # Check for common issues
        if lines:
            first_line = lines[0]
            comma_count = first_line.count(',')
            semicolon_count = first_line.count(';')
            tab_count = first_line.count('\t')
            
            print(f"\n📊 Delimiter analysis:")
            print(f"   Commas: {comma_count}")
            print(f"   Semicolons: {semicolon_count}")
            print(f"   Tabs: {tab_count}")
            
            if semicolon_count > comma_count:
                print("   💡 Suggestion: File might use semicolon (;) as delimiter")
            elif tab_count > comma_count:
                print("   💡 Suggestion: File might use tab as delimiter")
        
        return True
                
    except Exception as e:
        print(f"⚠️  Could not inspect file: {e}")
        return False


def load_ghgrp_data(csv_path: str):
    """Load GHGRP facility data from CSV into Supabase"""
    from pathlib import Path
    import json
    from collections import Counter
    
    supabase = get_supabase_client()
    
    print(f"📂 Reading GHGRP data from: {csv_path}")
    
    if not Path(csv_path).exists():
        print(f"❌ File not found: {csv_path}")
        print("\n📥 To download GHGRP data:")
        print("   1. Visit: https://open.canada.ca/data/en/dataset/a8ba14b7-7f23-462a-bdbb-83b0ef629823")
        print("   2. Download the latest facility-level emissions CSV")
        print(f"   3. Place it at: {csv_path}")
        print("\n💡 For now, loading mock data...")
        
        # Load mock data instead
        load_mock_data()
        return
    
    try:
        # Inspect the file first to understand its structure
        if not inspect_csv_file(csv_path):
            print("\n💡 Loading mock data instead...")
            load_mock_data()
            return
        
        # Try reading with different parsing options to handle common CSV issues
        print("\n📄 Attempting to parse CSV file...")
        
        # First, try with default settings
        try:
            df = pd.read_csv(csv_path)
        except pd.errors.ParserError as e:
            print(f"⚠️  Default parsing failed: {e}")
            print("🔄 Trying with alternative parsing options...")
            
            # Try with different options to handle malformed CSV
            try:
                # Try with semicolon delimiter
                df = pd.read_csv(csv_path, 
                                sep=';',
                                on_bad_lines='skip',
                                encoding='utf-8')
                print("✅ Successfully parsed with semicolon delimiter")
            except:
                try:
                    # Try with tab delimiter
                    df = pd.read_csv(csv_path, 
                                    sep='\t',
                                    on_bad_lines='skip',
                                    encoding='utf-8')
                    print("✅ Successfully parsed with tab delimiter")
                except:
                    try:
                        # Try with different encoding
                        df = pd.read_csv(csv_path, 
                                        on_bad_lines='skip',
                                        encoding='latin-1')
                        print("✅ Successfully parsed with latin-1 encoding")
                    except:
                        # Last resort - try with quoting and escaping options
                        df = pd.read_csv(csv_path,
                                        on_bad_lines='skip',
                                        quoting=1,  # QUOTE_ALL
                                        escapechar='\\',
                                        encoding='utf-8')
                        print("✅ Successfully parsed with quote handling")
        
        print(f"✅ Successfully loaded {len(df)} rows from CSV")
        print(f"📊 Columns: {', '.join(df.columns[:5])}...")
        
    except Exception as e:
        print(f"❌ Failed to read CSV file: {e}")
        print("\n🔍 Troubleshooting tips:")
        print("   1. Check if the file exists and is readable")
        print("   2. Verify the CSV format is correct")
        print("   3. Try opening the file in a text editor to check for formatting issues")
        print("   4. Ensure the file encoding is UTF-8 or Latin-1")
        print("\n💡 Loading mock data instead...")
        load_mock_data()
        return
    
    # Transform to our schema
    # Group by facility since each row is an emission source
    print("\n🔄 Grouping data by facility...")
    
    # Map column names
    facility_id_col = "Facility GHGRP ID No. / Installation No d'identification du PDGES"
    facility_name_col = "Facility Name / Nom de l'installation"
    lat_col = "Latitude"
    lon_col = "Longitude"
    province_col = "Facility Province or Territory / Province ou territoire de l'installation"
    naics_col = "Facility NAICS Code / Code SCIAN de l'installation"
    naics_desc_col = "English Facility NAICS Code Description / Description du code SCIAN de l'installation en anglais"
    total_emissions_col = "Total Facility Emissions (tonnes CO2e) / Émissions totales de l'installation (tonnes éq. CO2)"
    year_col = "Reference Year / Année de référence"
    
    # Group by facility to get unique facilities
    facility_groups = df.groupby(facility_id_col).first()
    
    facilities = []
    emissions_dict = {}  # Use dict to aggregate emissions by facility and year
    
    print(f"✅ Found {len(facility_groups)} unique facilities")
    
    for facility_id, row in facility_groups.iterrows():
        # Get facility info
        province_name = str(row[province_col]) if pd.notna(row[province_col]) else ""
        province_code = PROVINCE_CODES.get(province_name, province_name[:2].upper())  # Fallback to first 2 letters
        
        # Check if facility has valid coordinates
        lat = float(row[lat_col]) if pd.notna(row[lat_col]) and row[lat_col] != 0 else None
        lon = float(row[lon_col]) if pd.notna(row[lon_col]) and row[lon_col] != 0 else None
        
        # Only process facilities with valid lat/lon
        if lat is None or lon is None:
            continue
        
        facility = {
            "id": str(facility_id),
            "name": str(row[facility_name_col]) if pd.notna(row[facility_name_col]) else "Unknown",
            "latitude": lat,
            "longitude": lon,
            "province": province_code,
            "naics_code": str(int(row[naics_col])) if pd.notna(row[naics_col]) else "",
            "naics_description": str(row[naics_desc_col]) if pd.notna(row[naics_desc_col]) else "",
            "obps_covered": check_obps_status(str(facility_id)),
        }
        
        facilities.append(facility)
        
        # Get emissions for this facility (aggregate all sources)
        # Only add emissions for facilities that will be loaded to avoid foreign key errors
        facility_rows = df[df[facility_id_col] == facility_id]
        
        # Get the total emissions (should be the same across all rows for this facility)
        total_co2e = facility_rows[total_emissions_col].iloc[0] if len(facility_rows) > 0 else 0
        year = int(facility_rows[year_col].iloc[0]) if len(facility_rows) > 0 else 2023
        
        if pd.notna(total_co2e) and total_co2e > 0:
            key = (str(facility_id), year)
            if key not in emissions_dict:
                emissions_dict[key] = {
                    "facility_id": str(facility_id),
                    "year": year,
                    "co2e_tonnes": float(total_co2e),
                    "yoy_change": None,  # Will calculate later
                    "is_anomaly": False,
                }
    
    emissions_list = list(emissions_dict.values())
    
    print(f"✅ Prepared {len(facilities)} facilities with coordinates")
    print(f"✅ Prepared {len(emissions_list)} emission records")
    
    # Check if Supabase client is available
    if supabase is None:
        print(f"\n⚠️  Supabase client not available - saving to JSON files instead...")
        
        # Save to JSON files
        output_dir = Path("data/processed")
        output_dir.mkdir(exist_ok=True)
        
        facilities_file = output_dir / "facilities.json"
        emissions_file = output_dir / "emissions.json"
        
        with open(facilities_file, 'w', encoding='utf-8') as f:
            json.dump(facilities, f, indent=2, ensure_ascii=False)
        
        with open(emissions_file, 'w', encoding='utf-8') as f:
            json.dump(emissions_list, f, indent=2, ensure_ascii=False)
        
        print(f"✅ Saved {len(facilities)} facilities to {facilities_file}")
        print(f"✅ Saved {len(emissions_list)} emission records to {emissions_file}")
        
        # Print summary statistics
        print(f"\n📊 Data Summary:")
        print(f"   Total facilities: {len(facilities)}")
        print(f"   Total emissions: {len(emissions_list)}")
        
        # Province breakdown
        province_counts = Counter(f['province'] for f in facilities)
        print(f"\n📍 Top 5 Provinces by Facility Count:")
        for province, count in province_counts.most_common(5):
            print(f"   {province}: {count} facilities")
        
        # Top emitters
        facilities_with_emissions = []
        for facility in facilities:
            matching_emissions = [e for e in emissions_list if e['facility_id'] == facility['id']]
            if matching_emissions:
                facility_copy = facility.copy()
                facility_copy['co2e_2023'] = matching_emissions[0]['co2e_tonnes']
                facilities_with_emissions.append(facility_copy)
        
        facilities_with_emissions.sort(key=lambda x: x['co2e_2023'], reverse=True)
        
        print(f"\n🏭 Top 5 Emitters:")
        for i, fac in enumerate(facilities_with_emissions[:5], 1):
            print(f"   {i}. {fac['name']} ({fac['province']}): {fac['co2e_2023']:,.0f} tonnes CO2e")
        
        print(f"\n💡 To load this data into Supabase:")
        print(f"   1. Configure your Supabase credentials in .env")
        print(f"   2. Run this script again with the --csv parameter")
        print(f"   3. Or use the JSON files in {output_dir}")
        
        return
    
    print(f"\n🔄 Upserting {len(facilities)} facilities...")
    
    # Batch upsert facilities
    try:
        supabase.table("facilities").upsert(facilities, on_conflict="id").execute()
        print(f"✅ Loaded {len(facilities)} facilities")
    except Exception as e:
        print(f"❌ Error loading facilities: {e}")
        return
    
    print(f"\n🔄 Upserting {len(emissions_list)} emission records...")
    
    # Batch upsert emissions (in chunks of 100 to avoid timeout)
    chunk_size = 100
    successful_chunks = 0
    failed_chunks = 0
    
    for i in range(0, len(emissions_list), chunk_size):
        chunk = emissions_list[i:i + chunk_size]
        chunk_num = i//chunk_size + 1
        total_chunks = (len(emissions_list)-1)//chunk_size + 1
        
        try:
            supabase.table("emissions").upsert(chunk, on_conflict="facility_id,year").execute()
            successful_chunks += 1
            print(f"   ✅ Loaded chunk {chunk_num}/{total_chunks}")
        except Exception as e:
            failed_chunks += 1
            print(f"   ❌ Error loading emissions chunk {chunk_num}/{total_chunks}: {e}")
            # Log first few failed records for debugging
            if failed_chunks == 1:
                print(f"      First few records in failed chunk:")
                for j, record in enumerate(chunk[:3], 1):
                    print(f"        {j}. Facility: {record['facility_id']}, Year: {record['year']}")
    
    print(f"\n✅ Data loading complete!")
    print(f"   📊 {len(facilities)} facilities")
    print(f"   📈 {len(emissions_list)} emission records prepared")
    print(f"   ✅ {successful_chunks} emission chunks loaded successfully")
    if failed_chunks > 0:
        print(f"   ❌ {failed_chunks} emission chunks failed")


def load_mock_data():
    """Load mock facility data for testing"""
    supabase = get_supabase_client()
    
    if supabase is None:
        print("📦 Mock mode: Supabase client not available, simulating data load...")
        print("✅ Would load 3 mock facilities")
        print("✅ Would load 15 mock emission records")
        print("🎯 Mock data simulation complete!")
        return
    
    mock_facilities = [
        {
            "id": "AB-001",
            "name": "Syncrude Canada Ltd - Mildred Lake",
            "latitude": 57.0403,
            "longitude": -111.6425,
            "province": "AB",
            "naics_code": "211",
            "naics_description": "Oil and Gas Extraction",
            "obps_covered": True,
        },
        {
            "id": "ON-001",
            "name": "Vale Canada Limited - Copper Cliff",
            "latitude": 46.4667,
            "longitude": -81.0833,
            "province": "ON",
            "naics_code": "212",
            "naics_description": "Mining (except Oil and Gas)",
            "obps_covered": True,
        },
        {
            "id": "SK-001",
            "name": "SaskPower - Boundary Dam",
            "latitude": 49.0667,
            "longitude": -103.2333,
            "province": "SK",
            "naics_code": "221",
            "naics_description": "Utilities",
            "obps_covered": True,
        },
        {
            "id": "QC-001",
            "name": "Rio Tinto Alcan - Arvida",
            "latitude": 48.4333,
            "longitude": -71.1833,
            "province": "QC",
            "naics_code": "331",
            "naics_description": "Primary Metal Manufacturing",
            "obps_covered": True,
        },
        {
            "id": "AB-002",
            "name": "Canadian Natural Resources - Horizon",
            "latitude": 57.4333,
            "longitude": -111.5333,
            "province": "AB",
            "naics_code": "211",
            "naics_description": "Oil and Gas Extraction",
            "obps_covered": True,
        },
    ]
    
    mock_emissions = [
        # Syncrude
        {"facility_id": "AB-001", "year": 2019, "co2e_tonnes": 19800000, "yoy_change": None},
        {"facility_id": "AB-001", "year": 2020, "co2e_tonnes": 20100000, "yoy_change": 1.52},
        {"facility_id": "AB-001", "year": 2021, "co2e_tonnes": 20800000, "yoy_change": 3.48},
        {"facility_id": "AB-001", "year": 2022, "co2e_tonnes": 21200000, "yoy_change": 1.92},
        {"facility_id": "AB-001", "year": 2023, "co2e_tonnes": 21500000, "yoy_change": 1.42},
        # Vale
        {"facility_id": "ON-001", "year": 2019, "co2e_tonnes": 3500000, "yoy_change": None},
        {"facility_id": "ON-001", "year": 2020, "co2e_tonnes": 3400000, "yoy_change": -2.86},
        {"facility_id": "ON-001", "year": 2021, "co2e_tonnes": 3300000, "yoy_change": -2.94},
        {"facility_id": "ON-001", "year": 2022, "co2e_tonnes": 3250000, "yoy_change": -1.52},
        {"facility_id": "ON-001", "year": 2023, "co2e_tonnes": 3200000, "yoy_change": -1.54},
        # SaskPower
        {"facility_id": "SK-001", "year": 2019, "co2e_tonnes": 5200000, "yoy_change": None},
        {"facility_id": "SK-001", "year": 2020, "co2e_tonnes": 5100000, "yoy_change": -1.92},
        {"facility_id": "SK-001", "year": 2021, "co2e_tonnes": 5000000, "yoy_change": -1.96},
        {"facility_id": "SK-001", "year": 2022, "co2e_tonnes": 4900000, "yoy_change": -2.00},
        {"facility_id": "SK-001", "year": 2023, "co2e_tonnes": 4800000, "yoy_change": -2.04},
        # Rio Tinto
        {"facility_id": "QC-001", "year": 2019, "co2e_tonnes": 2200000, "yoy_change": None},
        {"facility_id": "QC-001", "year": 2020, "co2e_tonnes": 2150000, "yoy_change": -2.27},
        {"facility_id": "QC-001", "year": 2021, "co2e_tonnes": 2100000, "yoy_change": -2.33},
        {"facility_id": "QC-001", "year": 2022, "co2e_tonnes": 2080000, "yoy_change": -0.95},
        {"facility_id": "QC-001", "year": 2023, "co2e_tonnes": 2100000, "yoy_change": 0.96},
        # Canadian Natural
        {"facility_id": "AB-002", "year": 2019, "co2e_tonnes": 16500000, "yoy_change": None},
        {"facility_id": "AB-002", "year": 2020, "co2e_tonnes": 17000000, "yoy_change": 3.03},
        {"facility_id": "AB-002", "year": 2021, "co2e_tonnes": 17500000, "yoy_change": 2.94},
        {"facility_id": "AB-002", "year": 2022, "co2e_tonnes": 17900000, "yoy_change": 2.29},
        {"facility_id": "AB-002", "year": 2023, "co2e_tonnes": 18200000, "yoy_change": 1.68},
    ]
    
    print("📦 Loading mock facility data...")
    
    try:
        supabase.table("facilities").upsert(mock_facilities, on_conflict="id").execute()
        print(f"✅ Loaded {len(mock_facilities)} facilities")
        
        supabase.table("emissions").upsert(mock_emissions, on_conflict="facility_id,year").execute()
        print(f"✅ Loaded {len(mock_emissions)} emission records")
        
        print("\n✨ Mock data loaded successfully!")
    except Exception as e:
        print(f"❌ Error loading mock data: {e}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Load GHGRP facility data into Supabase")
    parser.add_argument(
        "--csv",
        type=str,
        default="data/ghgrp_facilities.csv",
        help="Path to GHGRP CSV file"
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Load mock data instead of CSV"
    )
    
    args = parser.parse_args()
    
    if args.mock:
        load_mock_data()
    else:
        load_ghgrp_data(args.csv)

