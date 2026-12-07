"""
Safe manual integration verification script for Supabase Auth.
Loads credentials strictly from environment variables without printing access tokens or secrets.
"""
import os
import sys
from pathlib import Path

# Ensure backend root is on sys.path
_SCRIPT_DIR = Path(__file__).resolve().parent
_BACKEND_DIR = _SCRIPT_DIR.parent
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from app.core.supabase import supabase


def verify_supabase_connection():
    email = os.getenv("SUPABASE_TEST_EMAIL")
    password = os.getenv("SUPABASE_TEST_PASSWORD")

    if not email or not password:
        print("[INFO] SUPABASE_TEST_EMAIL or SUPABASE_TEST_PASSWORD not set in environment.")
        print("[INFO] Set these environment variables to manually verify live Supabase authentication.")
        return

    try:
        response = supabase.auth.sign_in_with_password(
            {
                "email": email,
                "password": password,
            }
        )

        session = response.session
        if session is None:
            print("[STATUS] Login failed: No active session returned.")
        else:
            print("[STATUS] Live Supabase authentication verified successfully.")
            print(f"[STATUS] Authenticated user email: {session.user.email}")
            print(f"[STATUS] Token received (length: {len(session.access_token)} chars). Secret token suppressed.")

    except Exception as exc:
        print(f"[ERROR] Supabase authentication failed: {type(exc).__name__}")


if __name__ == "__main__":
    verify_supabase_connection()

