"""
Seed Forms Database - Initialize with IT Support Form

This script seeds the form database with the default IT support form schema.
Run this once to initialize the database.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.db.form_repository import get_form_repository
from app.ticket_schema import REQUIRED_FIELDS, OPTIONAL_FIELDS, build_form_schema
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def seed_it_support_form():
    """Seed the IT support form into the database."""
    form_repo = get_form_repository()
    
    # Build form schema
    form_schema = build_form_schema()
    
    # Define topic keywords for detection
    topic_keywords = [
        "laptop", "computer", "hardware", "software", "printer", "monitor",
        "keyboard", "mouse", "wifi", "internet", "network", "email",
        "password", "login", "access", "account", "it", "support", "ticket",
        "issue", "problem", "broken", "not working", "error", "crash"
    ]
    
    # Define related KB topics
    kb_topics = [
        "hardware_troubleshooting",
        "software_issues",
        "network_connectivity",
        "password_reset",
        "account_access"
    ]
    
    # Create form in database
    success = form_repo.create_form(
        topic_id="it_support",
        topic_name="IT Support Request",
        form_schema=form_schema,
        topic_keywords=topic_keywords,
        kb_topics=kb_topics
    )
    
    if success:
        logger.info("[SUCCESS] IT Support form seeded successfully!")
        logger.info(f"   Topic ID: it_support")
        logger.info(f"   Required fields: {len(REQUIRED_FIELDS)}")
        logger.info(f"   Optional fields: {len(OPTIONAL_FIELDS)}")
    else:
        logger.error("[ERROR] Failed to seed IT Support form")
        return False
    
    return True


if __name__ == "__main__":
    print("Seeding Forms Database...")
    print("=" * 50)
    
    if seed_it_support_form():
        print("\n[SUCCESS] Database seeding complete!")
        print("\nYou can now use topic detection and dynamic form retrieval.")
    else:
        print("\n[ERROR] Database seeding failed!")
        sys.exit(1)

