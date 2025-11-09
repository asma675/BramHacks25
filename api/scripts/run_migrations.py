#!/usr/bin/env python3
"""
Run Supabase database migrations
"""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

load_dotenv()

def run_migrations():
    """Run SQL migrations against Supabase database"""
    from lib.supabase_client import get_supabase_client
    
    supabase_url = os.getenv("SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_SERVICE_KEY")
    
    if not supabase_url or not supabase_key:
        print("❌ Error: SUPABASE_URL and SUPABASE_SERVICE_KEY must be set in .env")
        print("   Please follow SUPABASE_SETUP.md instructions first")
        sys.exit(1)
    
    print(f"🔗 Connecting to Supabase at {supabase_url}...")
    
    try:
        supabase = get_supabase_client()
        if supabase is None:
            print("❌ Failed to connect to Supabase: Client initialization failed")
            sys.exit(1)
        print("✅ Connected to Supabase")
    except Exception as e:
        print(f"❌ Failed to connect to Supabase: {e}")
        sys.exit(1)
    
    # Read migration file
    migrations_dir = Path(__file__).parent.parent / "supabase_migrations"
    migration_file = migrations_dir / "20240101_initial_schema.sql"
    
    if not migration_file.exists():
        print(f"❌ Migration file not found: {migration_file}")
        sys.exit(1)
    
    print(f"📄 Reading migration: {migration_file.name}")
    
    with open(migration_file, 'r') as f:
        sql = f.read()
    
    print("🚀 Running migration...")
    print("   This may take a minute...")
    
    try:
        # Supabase Python client doesn't have direct SQL execution
        # You need to run this via SQL Editor in Supabase dashboard
        # OR use psycopg2 with DATABASE_URL
        print("\n⚠️  MANUAL STEP REQUIRED:")
        print("   The Supabase Python client doesn't support direct SQL execution.")
        print("   Please do ONE of the following:\n")
        print("   Option 1 (Recommended):")
        print("   1. Go to Supabase Dashboard > SQL Editor")
        print(f"   2. Copy the contents of: {migration_file}")
        print("   3. Paste and click 'Run'\n")
        print("   Option 2 (CLI):")
        print("   If you have Supabase CLI installed:")
        print(f"   $ supabase db push\n")
        print("   Option 3 (Direct PostgreSQL):")
        print("   $ psql $DATABASE_URL < supabase_migrations/20240101_initial_schema.sql")
        print("\n✅ Migration file is ready at:")
        print(f"   {migration_file.absolute()}")
        
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    run_migrations()

