#!/usr/bin/env python3
"""
Run GHGRP Historical Data Migration

Note: The Supabase Python client doesn't support direct SQL execution.
This script provides instructions for running the migration manually.
"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from lib.supabase_client import get_supabase_client

def run_migration():
    """Run the GHGRP historical data migration"""
    
    supabase = get_supabase_client()
    
    if supabase is None:
        print("Error: Supabase client not available")
        print("   Please check your environment variables and connection")
        return False
    
    print("Supabase connection verified")
    
    migration_file = Path(__file__).parent.parent / "supabase_migrations" / "20240107_ghgrp_historical_schema.sql"
    
    if not migration_file.exists():
        print(f"Error: Migration file not found: {migration_file}")
        return False
    
    print(f"\nMigration file: {migration_file}")
    print("\n" + "="*70)
    print("MANUAL MIGRATION REQUIRED")
    print("="*70)
    print("\nThe Supabase Python client doesn't support direct SQL execution.")
    print("Please run the migration manually using ONE of these methods:\n")
    
    print("Option 1 (Recommended) - Supabase Dashboard:")
    print("  1. Go to: https://supabase.com/dashboard")
    print("  2. Select your project")
    print("  3. Go to SQL Editor")
    print(f"  4. Copy the contents of: {migration_file}")
    print("  5. Paste and click 'Run'\n")
    
    print("Option 2 - Supabase CLI:")
    print("  If you have Supabase CLI installed:")
    print(f"  $ supabase db push\n")
    
    print("Option 3 - Direct PostgreSQL:")
    print("  If you have psql installed:")
    print(f"  $ psql $DATABASE_URL < {migration_file}\n")
    
    print("="*70)
    print("\nAfter running the migration, you can proceed with data loading.")
    print("Run: python scripts/load_ghgrp_historical.py --csv data/GHGRP.csv")
    print("="*70)
    
    # Try to verify if tables exist (this will work after migration is run manually)
    try:
        # Check if emission_sources table exists by trying to query it
        result = supabase.table("emission_sources").select("id").limit(1).execute()
        print("\n✅ Migration appears to be already applied (emission_sources table exists)")
        return True
    except Exception as e:
        if "relation" in str(e).lower() and "does not exist" in str(e).lower():
            print("\n⚠️  Migration not yet applied (tables don't exist)")
            print("   Please run the migration manually using one of the options above")
            return False
        else:
            print(f"\n⚠️  Could not verify migration status: {e}")
            return False

if __name__ == "__main__":
    success = run_migration()
    sys.exit(0 if success else 1)

