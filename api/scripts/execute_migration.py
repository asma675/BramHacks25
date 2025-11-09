#!/usr/bin/env python3
"""
Execute a SQL migration directly using Supabase client
"""
import os
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from lib.supabase_client import get_supabase_client

def execute_migration(migration_file: str):
    """Execute a SQL migration file"""
    supabase = get_supabase_client()
    
    if supabase is None:
        print("❌ Error: Supabase client not available")
        return False
    
    migration_path = Path(__file__).parent.parent / "supabase_migrations" / migration_file
    
    if not migration_path.exists():
        print(f"❌ Migration file not found: {migration_path}")
        return False
    
    print(f"📄 Reading migration: {migration_file}")
    with open(migration_path, 'r') as f:
        sql = f.read()
    
    print("🚀 Executing migration...")
    
    try:
        # Execute using the RPC endpoint
        result = supabase.rpc('exec_sql', {'sql': sql}).execute()
        print("✅ Migration executed successfully!")
        return True
    except Exception as e:
        # If exec_sql doesn't exist, try using postgrest directly
        print(f"⚠️  RPC method not available, trying direct execution...")
        
        try:
            # Use the postgrest client directly
            response = supabase.postgrest.session.post(
                f"{supabase.supabase_url}/rest/v1/rpc/exec_sql",
                json={"sql": sql},
                headers=supabase.postgrest.session.headers
            )
            
            if response.status_code == 200:
                print("✅ Migration executed successfully!")
                return True
            else:
                print(f"❌ Error executing migration: {response.text}")
                print("\n📋 Manual execution required:")
                print(f"   Copy contents of: {migration_path}")
                print("   Paste into Supabase Dashboard > SQL Editor > Run")
                return False
        except Exception as e2:
            print(f"❌ Error: {e2}")
            print("\n📋 Manual execution required:")
            print(f"   Copy contents of: {migration_path}")
            print("   Paste into Supabase Dashboard > SQL Editor > Run")
            return False

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python execute_migration.py <migration_file>")
        print("Example: python execute_migration.py 20240106_fix_province_column.sql")
        sys.exit(1)
    
    migration_file = sys.argv[1]
    success = execute_migration(migration_file)
    sys.exit(0 if success else 1)

