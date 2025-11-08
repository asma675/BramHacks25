"""
Supabase client for backend API
"""
import os
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_KEY")  # Service role for backend

# Global client instance
_supabase_client: Client = None

def get_supabase_client() -> Client:
    """Get the Supabase client instance"""
    global _supabase_client
    
    if _supabase_client is None:
        if not SUPABASE_URL or not SUPABASE_KEY:
            # For mock mode, return None or create a mock client
            print("Warning: SUPABASE_URL and SUPABASE_SERVICE_KEY not set. Using mock mode.")
            return None
        
        try:
            _supabase_client = create_client(SUPABASE_URL, SUPABASE_KEY)
        except Exception as e:
            print(f"Warning: Failed to create Supabase client: {e}")
            return None
    
    return _supabase_client

# Export for convenience - will be None initially
supabase = None

def get_supabase():
    """Get supabase client, creating it if needed"""
    global supabase
    if supabase is None:
        supabase = get_supabase_client()
    return supabase

