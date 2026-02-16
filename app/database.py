from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from .config import settings

# Create the Async Engine
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=True, # Logs SQL queries to console (good for debugging)
)

# Create the Sync Engine (for Celery)
sync_engine = create_engine(
    settings.DATABASE_URL_SYNC,
    echo=True
)

# Create the Session factory
AsyncSessionLocal = sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)

SyncSessionLocal = sessionmaker(
    sync_engine, expire_on_commit=False
)

# Base class for our models
Base = declarative_base()

# Dependency for FastAPI to get a database session
async def get_db():
    async with engine.begin() as conn:
        # Create tables if they don't exist (primitive migration)
        # In production, use Alembic!
        await conn.run_sync(Base.metadata.create_all)
        
    db = AsyncSessionLocal()
    try:
        yield db
    finally:
        await db.close()
