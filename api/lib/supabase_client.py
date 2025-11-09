"""
Supabase client for backend API
"""
import os
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_KEY")  # Service role for backend

# Global client instance
_supabase_client: Client = None

def get_supabase_client() -> Client:
    """Get the Supabase client instance"""
    global _supabase_client
    
    if _supabase_client is None:
        print(f"Creating Supabase client")
        try:
            # Create client - use positional args only for compatibility
            _supabase_client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)
            print(f"✅ Supabase client created successfully")
        except Exception as e:
            print(f"❌ Failed to create Supabase client: {e}")
    
    return _supabase_client

# Export for convenience - will be None initially
supabase = get_supabase_client()

