"""
Initialize Mega7 database tables.

Run this script to create the mega7_reports and mega7_config tables.
"""

from app.core.database import engine, Base
from app.models import Mega7Report, Mega7Config

def init_mega7_tables():
    """Create Mega7 tables if they don't exist."""
    print("Creating Mega7 database tables...")
    
    # Create only Mega7 tables
    Mega7Report.__table__.create(bind=engine, checkfirst=True)
    Mega7Config.__table__.create(bind=engine, checkfirst=True)
    
    print("✅ Mega7 tables created successfully!")
    print("   - mega7_reports")
    print("   - mega7_config")

if __name__ == "__main__":
    init_mega7_tables()
