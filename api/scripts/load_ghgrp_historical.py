#!/usr/bin/env python3
"""
Load GHGRP Historical Data (2021-2023) into Supabase

This script loads comprehensive emission data from GHGRP.csv including:
- Detailed emission breakdowns by source type
- Individual greenhouse gas quantities
- Company contact information
- Historical data across multiple years

Data Source: Environment and Climate Change Canada (ECCC)
"""
import sys
import pandas as pd
import json
from pathlib import Path
from collections import defaultdict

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

# OBPS-covered facilities
OBPS_FACILITIES = {
    "AB-001", "AB-002", "ON-001", "SK-001", "QC-001",
}


def check_obps_status(facility_id: str) -> bool:
    """Check if facility is covered under OBPS"""
    return facility_id in OBPS_FACILITIES


def load_ghgrp_historical(csv_path: str):
    """Load GHGRP historical data from CSV into Supabase"""
    supabase = get_supabase_client()
    
    if supabase is None:
        print("Error: Supabase client not available")
        print("   Please check your environment variables and connection")
        return
    
    print(f"Reading GHGRP historical data from: {csv_path}")
    
    if not Path(csv_path).exists():
        print(f"Error: File not found: {csv_path}")
        return
    
    try:
        # Read CSV
        df = pd.read_csv(csv_path)
        print(f"Successfully loaded {len(df)} rows from CSV")
        
        # Column names
        facility_id_col = "GHGRP ID No. / No d'identification du PDGES"
        year_col = "Reference Year / Année de référence"
        facility_name_col = "Facility Name / Nom de l'installation"
        lat_col = "Latitude"
        lon_col = "Longitude"
        province_col = "Facility Province or Territory / Province ou territoire de l'installation"
        naics_col = "Facility NAICS Code / Code SCIAN de l'installation"
        naics_desc_col = "English Facility NAICS Code Description / Description du code SCIAN de l'installation en anglais"
        npri_id_col = "Facility NPRI ID / Numéro d'identification de l'INRP"
        
        # Company info
        company_legal_col = "Reporting Company Legal Name / Dénomination sociale de la société déclarante"
        company_trade_col = "Reporting Company Trade Name / Nom commercial de la société déclarante"
        contact_name_col = "Public Contact Name / Nom du responsable des renseignements au public"
        contact_position_col = "Public Contact Position / Poste ou Titre du responsable des renseignements au public"
        contact_phone_col = "Public Contact Telephone / Numéro de téléphone du responsable des renseignements au public"
        contact_email_col = "Public Contact Email / Adresse électronique du responsable des renseignements au public"
        
        # Emission source (only in detailed files, not in aggregated GHGRP.csv)
        source_col = "Emission Source / Source d'emission" if "Emission Source / Source d'emission" in df.columns else None
        
        # GHG columns
        co2_col = "CO2 (tonnes)"
        ch4_col = "CH4 (tonnes)"
        ch4_co2e_col = "CH4 (tonnes CO2e / tonnes éq. CO2)"
        n2o_col = "N2O (tonnes)"
        n2o_co2e_col = "N2O (tonnes CO2e / tonnes éq. CO2)"
        hfcs_co2e_col = "HFC Total (tonnes CO2e / tonnes éq. CO2)"
        pfcs_co2e_col = "PFC Total (tonnes CO2e / tonnes éq. CO2)"
        sf6_co2e_col = "SF6 (tonnes CO2e / tonnes éq. CO2)"
        total_co2e_col = "Total Emissions (tonnes CO2e) / Émissions totales (tonnes éq. CO2)"
        
        # Individual HFC/PFC columns for detailed analysis
        hfc23_col = "HFC-23 (tonnes)"
        hfc32_col = "HFC-32 (tonnes)"
        hfc125_col = "HFC-125 (tonnes)"
        hfc134a_col = "HFC-134a (tonnes)"
        cf4_col = "CF4 (tonnes)"
        c2f6_col = "C2F6 (tonnes)"
        sf6_col = "SF6 (tonnes)"
        
        print(f"\nYears in data: {sorted(df[year_col].unique())}")
        print(f"Total facilities: {df[facility_id_col].nunique()}")
        
        # Process facilities
        facilities_dict = {}
        emissions_by_facility_year = defaultdict(lambda: defaultdict(float))
        emission_sources_list = []
        ghg_details_dict = {}
        
        print("\nProcessing data...")
        
        for idx, row in df.iterrows():
            facility_id = str(row[facility_id_col])
            year = int(row[year_col])
            
            # Check coordinates
            lat = row[lat_col] if pd.notna(row[lat_col]) and row[lat_col] != 0 else None
            lon = row[lon_col] if pd.notna(row[lon_col]) and row[lon_col] != 0 else None
            
            # Only process facilities with valid coordinates
            if lat is None or lon is None:
                continue
            
            # Store facility info (will update with latest)
            if facility_id not in facilities_dict:
                province_name = str(row[province_col]) if pd.notna(row[province_col]) else ""
                province_code = PROVINCE_CODES.get(province_name, province_name[:2].upper())
                
                facilities_dict[facility_id] = {
                    "id": facility_id,
                    "name": str(row[facility_name_col]) if pd.notna(row[facility_name_col]) else "Unknown",
                    "latitude": float(lat),
                    "longitude": float(lon),
                    "province": province_code,
                    "naics_code": str(int(row[naics_col])) if pd.notna(row[naics_col]) else "",
                    "naics_description": str(row[naics_desc_col]) if pd.notna(row[naics_desc_col]) else "",
                    "obps_covered": check_obps_status(facility_id),
                    "npri_id": int(row[npri_id_col]) if pd.notna(row[npri_id_col]) and row[npri_id_col] != '' else None,
                    "company_legal_name": str(row[company_legal_col]) if pd.notna(row[company_legal_col]) else None,
                    "company_trade_name": str(row[company_trade_col]) if pd.notna(row[company_trade_col]) else None,
                    "contact_name": str(row[contact_name_col]) if pd.notna(row[contact_name_col]) else None,
                    "contact_position": str(row[contact_position_col]) if pd.notna(row[contact_position_col]) else None,
                    "contact_email": str(row[contact_email_col]) if pd.notna(row[contact_email_col]) else None,
                    "contact_phone": str(row[contact_phone_col]) if pd.notna(row[contact_phone_col]) else None,
                }
            
            # Aggregate emissions by facility-year
            total_co2e = float(row[total_co2e_col]) if pd.notna(row[total_co2e_col]) else 0
            emissions_by_facility_year[facility_id][year] += total_co2e
            
            # Store emission source (only if source column exists)
            if source_col and source_col in df.columns:
                source_type = str(row[source_col]) if pd.notna(row[source_col]) else "Unknown"
                
                emission_source = {
                    "facility_id": facility_id,
                    "year": year,
                    "source_type": source_type,
                    "co2_tonnes": float(row[co2_col]) if pd.notna(row[co2_col]) else None,
                    "ch4_tonnes": float(row[ch4_col]) if pd.notna(row[ch4_col]) else None,
                    "ch4_co2e_tonnes": float(row[ch4_co2e_col]) if pd.notna(row[ch4_co2e_col]) else None,
                    "n2o_tonnes": float(row[n2o_col]) if pd.notna(row[n2o_col]) else None,
                    "n2o_co2e_tonnes": float(row[n2o_co2e_col]) if pd.notna(row[n2o_co2e_col]) else None,
                    "hfcs_co2e_tonnes": float(row[hfcs_co2e_col]) if pd.notna(row[hfcs_co2e_col]) else None,
                    "pfcs_co2e_tonnes": float(row[pfcs_co2e_col]) if pd.notna(row[pfcs_co2e_col]) else None,
                    "sf6_co2e_tonnes": float(row[sf6_co2e_col]) if pd.notna(row[sf6_co2e_col]) else None,
                    "total_co2e_tonnes": total_co2e,
                }
                
                emission_sources_list.append(emission_source)
            
            # Aggregate GHG details by facility-year
            key = (facility_id, year)
            if key not in ghg_details_dict:
                ghg_details_dict[key] = {
                    "facility_id": facility_id,
                    "year": year,
                    "co2_tonnes": 0,
                    "ch4_tonnes": 0,
                    "n2o_tonnes": 0,
                    "hfc23_tonnes": 0,
                    "hfc32_tonnes": 0,
                    "hfc125_tonnes": 0,
                    "hfc134a_tonnes": 0,
                    "cf4_tonnes": 0,
                    "c2f6_tonnes": 0,
                    "sf6_tonnes": 0,
                }
            
            # Sum up individual gases
            if pd.notna(row[co2_col]):
                ghg_details_dict[key]["co2_tonnes"] += float(row[co2_col])
            if pd.notna(row[ch4_col]):
                ghg_details_dict[key]["ch4_tonnes"] += float(row[ch4_col])
            if pd.notna(row[n2o_col]):
                ghg_details_dict[key]["n2o_tonnes"] += float(row[n2o_col])
            if pd.notna(row[hfc23_col]):
                ghg_details_dict[key]["hfc23_tonnes"] += float(row[hfc23_col])
            if pd.notna(row[hfc32_col]):
                ghg_details_dict[key]["hfc32_tonnes"] += float(row[hfc32_col])
            if pd.notna(row[hfc125_col]):
                ghg_details_dict[key]["hfc125_tonnes"] += float(row[hfc125_col])
            if pd.notna(row[hfc134a_col]):
                ghg_details_dict[key]["hfc134a_tonnes"] += float(row[hfc134a_col])
            if pd.notna(row[cf4_col]):
                ghg_details_dict[key]["cf4_tonnes"] += float(row[cf4_col])
            if pd.notna(row[c2f6_col]):
                ghg_details_dict[key]["c2f6_tonnes"] += float(row[c2f6_col])
            if pd.notna(row[sf6_col]):
                ghg_details_dict[key]["sf6_tonnes"] += float(row[sf6_col])
        
        # Convert to lists
        facilities_list = list(facilities_dict.values())
        ghg_details_list = list(ghg_details_dict.values())
        
        # Create emissions list
        emissions_list = []
        for facility_id, years_dict in emissions_by_facility_year.items():
            for year, total_co2e in years_dict.items():
                emissions_list.append({
                    "facility_id": facility_id,
                    "year": year,
                    "co2e_tonnes": total_co2e,
                    "yoy_change": None,
                    "is_anomaly": False,
                })
        
        print(f"\nData prepared:")
        print(f"  Facilities: {len(facilities_list)}")
        print(f"  Emissions records: {len(emissions_list)}")
        if emission_sources_list:
            print(f"  Emission sources: {len(emission_sources_list)}")
        else:
            print(f"  Emission sources: 0 (not available in this file)")
        print(f"  GHG details: {len(ghg_details_list)}")
        
        # Load facilities (upsert with new contact fields)
        print(f"\nUpserting {len(facilities_list)} facilities...")
        chunk_size = 100
        for i in range(0, len(facilities_list), chunk_size):
            chunk = facilities_list[i:i + chunk_size]
            try:
                supabase.table("facilities").upsert(chunk, on_conflict="id").execute()
                print(f"  Loaded chunk {i//chunk_size + 1}/{(len(facilities_list)-1)//chunk_size + 1}")
            except Exception as e:
                print(f"  Error loading facilities chunk: {e}")
        
        # Load emissions
        print(f"\nUpserting {len(emissions_list)} emission records...")
        for i in range(0, len(emissions_list), chunk_size):
            chunk = emissions_list[i:i + chunk_size]
            try:
                supabase.table("emissions").upsert(chunk, on_conflict="facility_id,year").execute()
                print(f"  Loaded chunk {i//chunk_size + 1}/{(len(emissions_list)-1)//chunk_size + 1}")
            except Exception as e:
                print(f"  Error loading emissions chunk: {e}")
        
        # Load emission sources (only if available)
        if emission_sources_list:
            print(f"\nUpserting {len(emission_sources_list)} emission source records...")
            for i in range(0, len(emission_sources_list), chunk_size):
                chunk = emission_sources_list[i:i + chunk_size]
                try:
                    supabase.table("emission_sources").upsert(chunk, on_conflict="facility_id,year,source_type").execute()
                    print(f"  Loaded chunk {i//chunk_size + 1}/{(len(emission_sources_list)-1)//chunk_size + 1}")
                except Exception as e:
                    print(f"  Error loading emission sources chunk: {e}")
        else:
            print(f"\nSkipping emission sources (not available in this file)")
        
        # Load GHG details
        print(f"\nUpserting {len(ghg_details_list)} GHG detail records...")
        for i in range(0, len(ghg_details_list), chunk_size):
            chunk = ghg_details_list[i:i + chunk_size]
            try:
                supabase.table("ghg_details").upsert(chunk, on_conflict="facility_id,year").execute()
                print(f"  Loaded chunk {i//chunk_size + 1}/{(len(ghg_details_list)-1)//chunk_size + 1}")
            except Exception as e:
                print(f"  Error loading GHG details chunk: {e}")
        
        print(f"\nData loading complete!")
        print(f"  Facilities: {len(facilities_list)}")
        print(f"  Emissions: {len(emissions_list)}")
        print(f"  Emission sources: {len(emission_sources_list)}")
        print(f"  GHG details: {len(ghg_details_list)}")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Load GHGRP historical data")
    parser.add_argument("--csv", default="data/GHGRP.csv", help="Path to GHGRP CSV file")
    
    args = parser.parse_args()
    load_ghgrp_historical(args.csv)

