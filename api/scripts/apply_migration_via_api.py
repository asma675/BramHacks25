#!/usr/bin/env python3
"""
Apply migration by executing SQL statements one by one via Supabase
"""
import sys
import os
from pathlib import Path
from dotenv import load_dotenv
import requests

sys.path.append(str(Path(__file__).parent.parent))
load_dotenv()

def apply_migration():
    """Apply migration using Supabase REST API"""
    
    supabase_url = os.getenv("SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_SERVICE_KEY")
    
    if not supabase_url or not supabase_key:
        print("Error: SUPABASE_URL and SUPABASE_SERVICE_KEY must be set")
        return False
    
    migration_file = Path(__file__).parent.parent / "supabase_migrations" / "20240107_ghgrp_historical_schema.sql"
    
    print(f"Reading migration file: {migration_file}")
    with open(migration_file, 'r') as f:
        sql = f.read()
    
    # Split into individual statements
    statements = [s.strip() for s in sql.split(';') if s.strip() and not s.strip().startswith('--')]
    
    print(f"\nFound {len(statements)} SQL statements to execute")
    
    # Try using PostgREST's rpc endpoint if available
    # Note: This requires a stored procedure to execute arbitrary SQL
    # which typically isn't available for security reasons
    
    print("\n" + "="*70)
    print("IMPORTANT: Manual Migration Required")
    print("="*70)
    print("\nFor security reasons, Supabase doesn't allow arbitrary SQL execution")
    print("from the REST API. Please apply the migration manually:\n")
    
    print("1. Go to: https://app.supabase.com/project/_/sql")
    print("2. Copy and paste the following SQL:\n")
    print("="*70)
    print(sql)
    print("="*70)
    print("\n3. Click 'Run' to execute the migration")
    print("\nOr use the Supabase CLI:")
    print("  $ supabase db push")
    
    return False

if __name__ == "__main__":
    apply_migration()

