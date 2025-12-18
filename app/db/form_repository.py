"""
Form Repository - Database-Driven Form Storage

STATE-OF-THE-ART: Dynamic form retrieval based on topic detection.

This module provides database-driven form storage, allowing the system
to be domain-agnostic. Forms are stored by topic and retrieved dynamically.

Design:
- Forms stored in database (SQLite for now, can be upgraded to PostgreSQL/MongoDB)
- Topic-based retrieval
- Schema versioning support
- Multi-domain support (ITAM, HR, Finance, etc.)
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import sqlite3
import json
import os
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


# ============================================================================
# DATABASE SETUP
# ============================================================================

DB_PATH = os.environ.get("FORM_DB_PATH", "./forms.db")


def _get_db_connection() -> sqlite3.Connection:
    """Get database connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Return rows as dict-like objects
    return conn


def _init_database():
    """Initialize database schema if it doesn't exist."""
    conn = _get_db_connection()
    cursor = conn.cursor()
    
    # Forms table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS forms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            topic_id TEXT UNIQUE NOT NULL,
            topic_name TEXT NOT NULL,
            topic_keywords TEXT,  -- JSON array of keywords
            form_schema TEXT NOT NULL,  -- JSON schema definition
            kb_topics TEXT,  -- JSON array of related KB topics
            is_active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            version INTEGER DEFAULT 1
        )
    """)
    
    # Form versions table (for schema versioning)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS form_versions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            topic_id TEXT NOT NULL,
            version INTEGER NOT NULL,
            form_schema TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(topic_id, version)
        )
    """)
    
    conn.commit()
    conn.close()
    logger.info(f"Form database initialized at {DB_PATH}")


# Initialize database on import
_init_database()


# ============================================================================
# FORM REPOSITORY CLASS
# ============================================================================

class FormRepository:
    """
    Repository for managing form schemas in database.
    
    Provides CRUD operations and topic-based retrieval.
    """
    
    def __init__(self, db_path: str = DB_PATH):
        """
        Initialize form repository.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
    
    def create_form(
        self,
        topic_id: str,
        topic_name: str,
        form_schema: Dict[str, Any],
        topic_keywords: Optional[List[str]] = None,
        kb_topics: Optional[List[str]] = None
    ) -> bool:
        """
        Create or update a form schema in the database.
        
        Args:
            topic_id: Unique identifier for the topic (e.g., "it_support", "hr_payroll")
            topic_name: Human-readable topic name
            form_schema: Form schema definition (dict with required_fields, optional_fields, etc.)
            topic_keywords: Keywords for topic detection (e.g., ["laptop", "computer", "hardware"])
            kb_topics: Related KB topics for troubleshooting
            
        Returns:
            True if successful
        """
        conn = _get_db_connection()
        cursor = conn.cursor()
        
        try:
            keywords_json = json.dumps(topic_keywords or [])
            kb_topics_json = json.dumps(kb_topics or [])
            schema_json = json.dumps(form_schema)
            
            cursor.execute("""
                INSERT OR REPLACE INTO forms 
                (topic_id, topic_name, topic_keywords, form_schema, kb_topics, updated_at)
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (topic_id, topic_name, keywords_json, schema_json, kb_topics_json))
            
            conn.commit()
            logger.info(f"Form created/updated: {topic_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error creating form {topic_id}: {e}")
            conn.rollback()
            return False
        finally:
            conn.close()
    
    def get_form_by_topic(self, topic_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve form schema by topic ID.
        
        Args:
            topic_id: Topic identifier
            
        Returns:
            Form schema dict or None if not found
        """
        conn = _get_db_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT topic_id, topic_name, topic_keywords, form_schema, kb_topics, version
                FROM forms
                WHERE topic_id = ? AND is_active = 1
            """, (topic_id,))
            
            row = cursor.fetchone()
            if not row:
                return None
            
            return {
                "topic_id": row["topic_id"],
                "topic_name": row["topic_name"],
                "topic_keywords": json.loads(row["topic_keywords"] or "[]"),
                "form_schema": json.loads(row["form_schema"]),
                "kb_topics": json.loads(row["kb_topics"] or "[]"),
                "version": row["version"],
            }
            
        except Exception as e:
            logger.error(f"Error retrieving form {topic_id}: {e}")
            return None
        finally:
            conn.close()
    
    def search_forms_by_keywords(self, keywords: List[str]) -> List[Dict[str, Any]]:
        """
        Search forms by keywords (for topic detection).
        
        Args:
            keywords: List of keywords from user message
            
        Returns:
            List of matching form schemas, sorted by relevance
        """
        conn = _get_db_connection()
        cursor = conn.cursor()
        
        try:
            # Get all active forms
            cursor.execute("""
                SELECT topic_id, topic_name, topic_keywords, form_schema, kb_topics
                FROM forms
                WHERE is_active = 1
            """)
            
            forms = []
            keywords_lower = [k.lower() for k in keywords]
            
            for row in cursor.fetchall():
                form_keywords = json.loads(row["topic_keywords"] or "[]")
                form_keywords_lower = [k.lower() for k in form_keywords]
                
                # Calculate relevance score (simple keyword matching)
                matches = sum(1 for kw in keywords_lower if any(fk in kw or kw in fk for fk in form_keywords_lower))
                relevance = matches / len(keywords_lower) if keywords_lower else 0
                
                if relevance > 0:
                    forms.append({
                        "topic_id": row["topic_id"],
                        "topic_name": row["topic_name"],
                        "topic_keywords": form_keywords,
                        "form_schema": json.loads(row["form_schema"]),
                        "kb_topics": json.loads(row["kb_topics"] or "[]"),
                        "relevance": relevance,
                    })
            
            # Sort by relevance descending
            forms.sort(key=lambda x: x["relevance"], reverse=True)
            return forms
            
        except Exception as e:
            logger.error(f"Error searching forms: {e}")
            return []
        finally:
            conn.close()
    
    def list_all_topics(self) -> List[Dict[str, Any]]:
        """
        List all available form topics.
        
        Returns:
            List of topic info dicts
        """
        conn = _get_db_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT topic_id, topic_name, topic_keywords
                FROM forms
                WHERE is_active = 1
                ORDER BY topic_name
            """)
            
            topics = []
            for row in cursor.fetchall():
                topics.append({
                    "topic_id": row["topic_id"],
                    "topic_name": row["topic_name"],
                    "topic_keywords": json.loads(row["topic_keywords"] or "[]"),
                })
            
            return topics
            
        except Exception as e:
            logger.error(f"Error listing topics: {e}")
            return []
        finally:
            conn.close()
    
    def delete_form(self, topic_id: str) -> bool:
        """
        Soft delete a form (mark as inactive).
        
        Args:
            topic_id: Topic identifier
            
        Returns:
            True if successful
        """
        conn = _get_db_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                UPDATE forms
                SET is_active = 0, updated_at = CURRENT_TIMESTAMP
                WHERE topic_id = ?
            """, (topic_id,))
            
            conn.commit()
            logger.info(f"Form deleted: {topic_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting form {topic_id}: {e}")
            conn.rollback()
            return False
        finally:
            conn.close()


# ============================================================================
# SINGLETON INSTANCE
# ============================================================================

_form_repo_instance: Optional[FormRepository] = None


def get_form_repository() -> FormRepository:
    """Get singleton form repository instance."""
    global _form_repo_instance
    if _form_repo_instance is None:
        _form_repo_instance = FormRepository()
    return _form_repo_instance

