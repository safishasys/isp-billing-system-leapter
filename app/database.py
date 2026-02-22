"""
Async Database Engine for FastAPI (SQLAlchemy 2.0)
Uses 'asyncmy' driver — the recommended async MySQL driver for SQLAlchemy 2.0.
"""
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from app.config import Config

# Resolve the sync URI from Config
DATABASE_URI = Config.SQLALCHEMY_DATABASE_URI or "sqlite:///dev.db"

# Convert sync driver to async driver
if "mysql+pymysql://" in DATABASE_URI:
    ASYNC_DATABASE_URI = DATABASE_URI.replace("mysql+pymysql://", "mysql+asyncmy://")
elif "mysql://" in DATABASE_URI:
    ASYNC_DATABASE_URI = DATABASE_URI.replace("mysql://", "mysql+asyncmy://")
elif "sqlite:///" in DATABASE_URI:
    ASYNC_DATABASE_URI = DATABASE_URI.replace("sqlite:///", "sqlite+aiosqlite:///")
else:
    # Fallback to SQLite for dev safety
    ASYNC_DATABASE_URI = "sqlite+aiosqlite:///dev.db"

engine = create_async_engine(ASYNC_DATABASE_URI, echo=False)

AsyncSessionLocal = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
