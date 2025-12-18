"""
KB Package Initialization

Knowledge Base integration for answer-first, ticket-fallback behavior.
"""

from kb.vector_store import KBVectorStore, get_kb_store, reset_kb_store

__all__ = ["KBVectorStore", "get_kb_store", "reset_kb_store"]
