
from supabase import Client, create_client

from app.core.config import settings


# Initialize Supabase client
supabase: Client = create_client(
    settings.SUPABASE_URL,
    settings.SUPABASE_KEY,
)


# What this file does

# .env
#  │
#  ├── SUPABASE_URL
#  └── SUPABASE_KEY
#           │
#           ▼
#      Settings
#           │
#           ▼
#    create_client()
#           │
#           ▼
#     Supabase client