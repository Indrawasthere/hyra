"""
Database connection module for HRIS
Provides database instance for other modules
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

# Load environment variables
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

# MongoDB configuration
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "hris_ai_database")

# Global database client and instance
_client = None
_db = None


def get_client():
    """Get MongoDB client"""
    global _client
    if _client is None:
        _client = AsyncIOMotorClient(MONGO_URL)
    return _client


def get_database():
    """Get database instance"""
    global _db
    if _db is None:
        client = get_client()
        _db = client[DB_NAME]
    return _db


# Dependency for FastAPI
async def get_db():
    """
    FastAPI dependency to get database connection
    Usage: db = Depends(get_db)
    """
    return get_database()


def close_connection():
    """Close database connection"""
    global _client, _db
    if _client:
        _client.close()
        _client = None
        _db = None
