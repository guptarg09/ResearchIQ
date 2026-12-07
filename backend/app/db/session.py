from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

# database engine -> The engine manages communication with PostgreSQL.
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
)
# session maker for creating sessions
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)


# Conceptually:

# .env
#   ↓
# DATABASE_URL
#   ↓
# Settings
#   ↓
# create_engine()
#   ↓
# engine
#   ↓
# SessionLocal