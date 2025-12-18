"""
Quick script to ingest the ITAM/ITSM knowledge base markdown file.

Usage:
    python ingest_kb.py
    
Or directly:
    python -m kb.ingest_markdown ITAM_ITSM_KB_v2.md --reset
"""

import sys
import os
from pathlib import Path
from kb.ingest_markdown import ingest_markdown_file
import logging

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()  # Load .env file if it exists
except ImportError:
    pass  # dotenv not installed, that's okay

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

if __name__ == "__main__":
    # Find the markdown file
    kb_file = Path("ITAM_ITSM_KB_v2.md")
    
    if not kb_file.exists():
        print(f"Error: {kb_file} not found!")
        print("Please ensure ITAM_ITSM_KB_v2.md is in the project root.")
        sys.exit(1)
    
    print(f"Ingesting {kb_file} into ChromaDB...")
    print("This may take a few minutes depending on file size.")
    print()
    
    # Ingest the file
    ingest_markdown_file(
        file_path=str(kb_file),
        collection_name="itam_itsm_kb",
        persist_directory="./chroma_db",
        reset=True,  # Reset to ensure fresh ingestion
        max_chunk_size=1000
    )
    
    print()
    print("Success! Knowledge base ingestion complete!")
    print("You can now use the KB in your chatbot.")

