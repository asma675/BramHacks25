#!/usr/bin/env python3
"""
Execute migration directly using PostgreSQL connection
"""
import sys
import os
from pathlib import Path
from dotenv import load_dotenv

sys.path.append(str(Path(__file__).parent.parent))
load_dotenv()

def execute_migration():
    """Execute the migration SQL directly"""
    
    try:
        import psycopg2
    except ImportError:
        print("Error: psycopg2 not installed")
        print("Install with: pip install psycopg2-binary")
        return False
    
    # Build connection string from Supabase credentials
    supabase_url = os.getenv("SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_SERVICE_KEY")
    
    if not supabase_url:
        print("Error: SUPABASE_URL not set")
        return False
    
    # Extract project ref from URL
    # Format: https://<project-ref>.supabase.co
    project_ref = supabase_url.replace("https://", "").replace(".supabase.co", "")
    
    # Supabase PostgreSQL connection (you need the database password from Supabase dashboard)
    # Format: postgresql://postgres:[YOUR-PASSWORD]@db.<project-ref>.supabase.co:5432/postgres
    
    print("To execute the migration directly, you need the database password.")
    print("Get it from: Supabase Dashboard > Project Settings > Database")
    print()
    db_password = input("Enter database password (or press Enter to skip): ").strip()
    
    if not db_password:
        print("\nSkipping direct execution.")
        print("Please run the migration manually using the Supabase Dashboard SQL Editor.")
        return False
    
    conn_string = f"postgresql://postgres:{db_password}@db.{project_ref}.supabase.co:5432/postgres"
    
    migration_file = Path(__file__).parent.parent / "supabase_migrations" / "20240107_ghgrp_historical_schema.sql"
    
    try:
        print(f"\nConnecting to database...")
        conn = psycopg2.connect(conn_string)
        cursor = conn.cursor()
        
        print(f"Reading migration file...")
        with open(migration_file, 'r') as f:
            sql = f.read()
        
        print(f"Executing migration...")
        cursor.execute(sql)
        conn.commit()
        
        print("✅ Migration executed successfully!")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"Error executing migration: {e}")
        return False

if __name__ == "__main__":
    success = execute_migration()
    sys.exit(0 if success else 1)

