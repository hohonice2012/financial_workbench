#!/usr/bin/env python
"""
Database initialization script.

Run this script to create all database tables.

Usage:
    python init_db.py
"""

from app.core.database import init_db

if __name__ == "__main__":
    print("Initializing database...")
    try:
        init_db()
        print("✓ Database initialized successfully!")
        print("✓ All tables created")
        print("\nYou can now start the server with:")
        print("  uvicorn app.main:app --reload")
    except Exception as e:
        print(f"✗ Failed to initialize database: {e}")
        print("\nPlease check:")
        print("1. PostgreSQL is running (docker-compose ps)")
        print("2. DATABASE_URL in .env is correct")
