"""
Markdown Knowledge Base Ingestion Script

Processes markdown files and ingests them into ChromaDB with OpenAI embeddings.

Usage:
    python -m kb.ingest_markdown ITAM_ITSM_KB_v2.md
"""

import os
import re
import sys
from typing import List, Dict, Any, Optional
from pathlib import Path
import logging

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()  # Load .env file if it exists
except ImportError:
    pass  # dotenv not installed, that's okay

logger = logging.getLogger(__name__)

# OpenAI imports
try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logger.warning("OpenAI not available. Install with: pip install openai")

# ChromaDB imports
try:
    import chromadb
    from chromadb.config import Settings
    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False
    logger.warning("ChromaDB not available. Install with: pip install chromadb")


# ============================================================================
# MARKDOWN PARSING
# ============================================================================

def parse_markdown_sections(content: str) -> List[Dict[str, Any]]:
    """
    Parse markdown file into logical sections based on headers.
    
    Sections are split by:
    - Level 1 headers (# Title)
    - Level 2 headers (## Section)
    - Level 3 headers (### Subsection)
    
    Each section becomes a chunk with metadata.
    
    Args:
        content: Full markdown content
        
    Returns:
        List of section dictionaries with:
        - id: Unique identifier
        - title: Section title
        - content: Section text
        - section_path: Hierarchical path (e.g., "ITAM Fundamentals > Asset Lifecycle")
        - level: Header level (1, 2, 3)
    """
    lines = content.split('\n')
    sections = []
    current_section = None
    current_path = []
    section_counter = 0
    
    for line in lines:
        # Check for headers
        header_match = re.match(r'^(#{1,3})\s+(.+)$', line)
        
        if header_match:
            # Save previous section if exists
            if current_section and current_section['content'].strip():
                sections.append(current_section)
            
            # Parse header level and title
            level = len(header_match.group(1))
            title = header_match.group(2).strip()
            
            # Update path based on level
            # Level 1: Reset path
            # Level 2: Keep level 1, add level 2
            # Level 3: Keep level 1-2, add level 3
            if level == 1:
                current_path = [title]
            elif level == 2:
                if len(current_path) > 1:
                    current_path = current_path[:1] + [title]
                else:
                    current_path.append(title)
            elif level == 3:
                if len(current_path) > 2:
                    current_path = current_path[:2] + [title]
                else:
                    current_path.append(title)
            
            # Create new section
            section_counter += 1
            section_id = f"kb-{section_counter:05d}"
            section_path = " > ".join(current_path)
            
            current_section = {
                'id': section_id,
                'title': title,
                'content': '',
                'section_path': section_path,
                'level': level,
                'metadata': {
                    'section_path': section_path,
                    'level': level,
                    'parent_sections': current_path[:-1] if len(current_path) > 1 else []
                }
            }
        else:
            # Add line to current section content
            if current_section is not None:
                current_section['content'] += line + '\n'
            else:
                # Content before first header - create intro section
                if not sections or sections[-1].get('id') != 'kb-intro':
                    section_counter += 1
                    current_section = {
                        'id': 'kb-intro',
                        'title': 'Introduction',
                        'content': line + '\n',
                        'section_path': 'Introduction',
                        'level': 0,
                        'metadata': {
                            'section_path': 'Introduction',
                            'level': 0,
                            'parent_sections': []
                        }
                    }
                else:
                    sections[-1]['content'] += line + '\n'
    
    # Save last section
    if current_section and current_section['content'].strip():
        sections.append(current_section)
    
    return sections


def chunk_large_sections(sections: List[Dict[str, Any]], max_chunk_size: int = 1000) -> List[Dict[str, Any]]:
    """
    Split large sections into smaller chunks for better retrieval.
    
    Args:
        sections: List of section dictionaries
        max_chunk_size: Maximum characters per chunk
        
    Returns:
        List of chunked sections
    """
    chunked_sections = []
    
    for section in sections:
        content = section['content'].strip()
        
        if len(content) <= max_chunk_size:
            # Section is small enough, keep as-is
            chunked_sections.append(section)
        else:
            # Split into smaller chunks
            # Try to split by paragraphs first, then by sentences
            paragraphs = content.split('\n\n')
            
            current_chunk = ''
            chunk_num = 0
            
            for para in paragraphs:
                if len(current_chunk) + len(para) + 2 <= max_chunk_size:
                    # Add paragraph to current chunk
                    current_chunk += para + '\n\n'
                else:
                    # Save current chunk if it has content
                    if current_chunk.strip():
                        chunk_num += 1
                        chunk_id = f"{section['id']}-chunk{chunk_num}"
                        chunked_sections.append({
                            'id': chunk_id,
                            'title': section['title'],
                            'content': current_chunk.strip(),
                            'section_path': section['section_path'],
                            'level': section['level'],
                            'metadata': {
                                **section['metadata'],
                                'chunk_number': chunk_num,
                                'total_chunks': None  # Will be updated later
                            }
                        })
                    
                    # Start new chunk with current paragraph
                    current_chunk = para + '\n\n'
            
            # Save last chunk
            if current_chunk.strip():
                chunk_num += 1
                chunk_id = f"{section['id']}-chunk{chunk_num}"
                chunked_sections.append({
                    'id': chunk_id,
                    'title': section['title'],
                    'content': current_chunk.strip(),
                    'section_path': section['section_path'],
                    'level': section['level'],
                    'metadata': {
                        **section['metadata'],
                        'chunk_number': chunk_num,
                        'total_chunks': chunk_num
                    }
                })
            
            # Update total_chunks for all chunks of this section
            for chunk in chunked_sections:
                if chunk['id'].startswith(section['id']):
                    chunk['metadata']['total_chunks'] = chunk_num
    
    return chunked_sections


# ============================================================================
# EMBEDDING GENERATION
# ============================================================================

def generate_embeddings(texts: List[str], client: Optional[Any] = None) -> List[List[float]]:
    """
    Generate OpenAI embeddings for a list of texts.
    
    Args:
        texts: List of text strings to embed
        client: OpenAI client instance
        
    Returns:
        List of embedding vectors
    """
    if not OPENAI_AVAILABLE:
        raise ImportError("OpenAI package not installed")
    
    if client is None:
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise ValueError(
                "OPENAI_API_KEY environment variable not set.\n"
                "Please set it in one of these ways:\n"
                "  1. Export in shell: export OPENAI_API_KEY='your-key'\n"
                "  2. Add to .env file: OPENAI_API_KEY=your-key\n"
                "  3. Set in Python: os.environ['OPENAI_API_KEY'] = 'your-key'"
            )
        client = OpenAI(api_key=api_key)
    
    # Use text-embedding-3-small for cost-effectiveness
    # Can switch to text-embedding-3-large for better quality
    model = os.environ.get("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
    
    try:
        response = client.embeddings.create(
            model=model,
            input=texts
        )
        
        return [item.embedding for item in response.data]
    except Exception as e:
        logger.error(f"Error generating embeddings: {e}")
        raise


# ============================================================================
# CHROMADB INGESTION
# ============================================================================

def ingest_to_chromadb(
    sections: List[Dict[str, Any]],
    collection_name: str = "itam_itsm_kb",
    persist_directory: str = "./chroma_db",
    reset: bool = False
) -> None:
    """
    Ingest sections into ChromaDB with embeddings.
    
    Args:
        sections: List of section dictionaries
        collection_name: Name of ChromaDB collection
        persist_directory: Directory to persist ChromaDB data
        reset: If True, delete existing collection and recreate
    """
    if not CHROMADB_AVAILABLE:
        raise ImportError("ChromaDB package not installed")
    
    if not OPENAI_AVAILABLE:
        raise ImportError("OpenAI package not installed")
    
    # Initialize ChromaDB client
    client = chromadb.PersistentClient(path=persist_directory)
    
    # Delete collection if reset requested
    if reset:
        try:
            client.delete_collection(collection_name)
            logger.info(f"Deleted existing collection: {collection_name}")
        except Exception:
            pass  # Collection doesn't exist, that's fine
    
    # Get or create collection
    collection = client.get_or_create_collection(
        name=collection_name,
        metadata={"description": "ITAM & ITSM Knowledge Base"}
    )
    
    # Check if collection already has data
    if collection.count() > 0 and not reset:
        logger.warning(f"Collection {collection_name} already has {collection.count()} documents.")
        logger.warning("Use --reset flag to recreate the collection.")
        return
    
    # Prepare texts for embedding
    texts = []
    metadatas = []
    ids = []
    
    def sanitize_metadata(value):
        """Convert metadata values to ChromaDB-compatible types."""
        if value is None:
            return None
        elif isinstance(value, (str, int, float, bool)):
            return value
        elif isinstance(value, list):
            # Convert lists to comma-separated strings
            return ", ".join(str(v) for v in value) if value else None
        else:
            # Convert other types to string
            return str(value)
    
    for section in sections:
        # Create searchable text (title + content)
        searchable_text = f"{section['title']}\n\n{section['content']}"
        texts.append(searchable_text)
        
        # Prepare metadata - ensure all values are ChromaDB-compatible
        raw_metadata = {
            'title': section['title'],
            'section_path': section['section_path'],
            'level': str(section['level']),
            **section.get('metadata', {})
        }
        
        # Sanitize all metadata values
        metadata = {k: sanitize_metadata(v) for k, v in raw_metadata.items()}
        
        # Remove None values (optional, but cleaner)
        metadata = {k: v for k, v in metadata.items() if v is not None}
        
        metadatas.append(metadata)
        ids.append(section['id'])
    
    logger.info(f"Generating embeddings for {len(texts)} sections...")
    
    # Generate embeddings in batches
    batch_size = 100  # OpenAI allows up to 2048 inputs per request
    embeddings = []
    
    for i in range(0, len(texts), batch_size):
        batch_texts = texts[i:i+batch_size]
        batch_embeddings = generate_embeddings(batch_texts)
        embeddings.extend(batch_embeddings)
        logger.info(f"Generated embeddings for batch {i//batch_size + 1}/{(len(texts)-1)//batch_size + 1}")
    
    # Add to ChromaDB
    logger.info(f"Adding {len(ids)} documents to ChromaDB...")
    collection.add(
        embeddings=embeddings,
        documents=texts,
        metadatas=metadatas,
        ids=ids
    )
    
    logger.info(f"Successfully ingested {len(ids)} documents into ChromaDB collection '{collection_name}'")


# ============================================================================
# MAIN INGESTION FUNCTION
# ============================================================================

def ingest_markdown_file(
    file_path: str,
    collection_name: str = "itam_itsm_kb",
    persist_directory: str = "./chroma_db",
    reset: bool = False,
    max_chunk_size: int = 1000
) -> None:
    """
    Main function to ingest a markdown file into ChromaDB.
    
    Args:
        file_path: Path to markdown file
        collection_name: ChromaDB collection name
        persist_directory: Directory to persist ChromaDB
        reset: Whether to reset existing collection
        max_chunk_size: Maximum characters per chunk
    """
    # Read markdown file
    logger.info(f"Reading markdown file: {file_path}")
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Parse into sections
    logger.info("Parsing markdown into sections...")
    sections = parse_markdown_sections(content)
    logger.info(f"Parsed {len(sections)} sections")
    
    # Chunk large sections
    logger.info(f"Chunking sections (max size: {max_chunk_size} chars)...")
    chunked_sections = chunk_large_sections(sections, max_chunk_size)
    logger.info(f"Created {len(chunked_sections)} chunks from {len(sections)} sections")
    
    # Ingest into ChromaDB
    ingest_to_chromadb(
        sections=chunked_sections,
        collection_name=collection_name,
        persist_directory=persist_directory,
        reset=reset
    )
    
    logger.info("Ingestion complete!")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Ingest markdown file into ChromaDB")
    parser.add_argument("file", help="Path to markdown file")
    parser.add_argument("--collection", default="itam_itsm_kb", help="ChromaDB collection name")
    parser.add_argument("--persist-dir", default="./chroma_db", help="ChromaDB persist directory")
    parser.add_argument("--reset", action="store_true", help="Reset existing collection")
    parser.add_argument("--chunk-size", type=int, default=1000, help="Maximum chunk size in characters")
    
    args = parser.parse_args()
    
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Run ingestion
    ingest_markdown_file(
        file_path=args.file,
        collection_name=args.collection,
        persist_directory=args.persist_dir,
        reset=args.reset,
        max_chunk_size=args.chunk_size
    )

