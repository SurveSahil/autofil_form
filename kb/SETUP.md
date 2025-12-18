# Knowledge Base Setup Guide

This guide explains how to set up and use the ChromaDB-based knowledge base with OpenAI embeddings.

## Prerequisites

1. **Install dependencies:**
   ```bash
   pip install chromadb openai
   ```

2. **Set OpenAI API key:**
   ```bash
   export OPENAI_API_KEY="your-api-key-here"
   ```
   
   Or add it to your `.env` file:
   ```
   OPENAI_API_KEY=your-api-key-here
   ```

## Ingestion

### Quick Start

To ingest the ITAM/ITSM knowledge base markdown file:

```bash
python ingest_kb.py
```

This will:
1. Parse the `ITAM_ITSM_KB_v2.md` file into logical sections
2. Chunk large sections into smaller pieces (max 1000 characters)
3. Generate OpenAI embeddings for each chunk
4. Store everything in ChromaDB at `./chroma_db/`

### Advanced Usage

For more control, use the ingestion module directly:

```bash
python -m kb.ingest_markdown ITAM_ITSM_KB_v2.md --reset --chunk-size 1500
```

**Options:**
- `--collection`: ChromaDB collection name (default: `itam_itsm_kb`)
- `--persist-dir`: Directory to store ChromaDB data (default: `./chroma_db`)
- `--reset`: Delete existing collection and recreate (default: False)
- `--chunk-size`: Maximum characters per chunk (default: 1000)

### How Chunking Works

The ingestion script:
1. **Parses markdown sections** based on headers (#, ##, ###)
2. **Preserves hierarchy** - tracks section paths (e.g., "ITAM Fundamentals > Asset Lifecycle")
3. **Splits large sections** - chunks sections larger than `max_chunk_size` by paragraphs
4. **Adds metadata** - includes title, section path, level, chunk number

## Usage in Code

### Basic Usage

```python
from kb.vector_store import get_kb_store

# Get KB store instance
kb = get_kb_store()

# Check if KB is available
if kb.is_available():
    # Search for relevant articles
    results = kb.search("How do I reset my password?", top_k=3)
    
    for article, score in results:
        print(f"Score: {score:.2f}")
        print(f"Title: {article['title']}")
        print(f"Content: {article['content'][:200]}...")
        print()
```

### Advanced Usage

```python
from kb.vector_store import get_kb_store

# Custom collection and directory
kb = get_kb_store(
    collection_name="custom_kb",
    persist_directory="./custom_chroma_db"
)

# Search with minimum confidence threshold
results = kb.search(
    query="laptop won't turn on",
    top_k=5,
    min_confidence=0.5  # Only return results with >50% similarity
)

# Get specific article by ID
article = kb.get_by_id("kb-00001")
if article:
    print(article['title'])
    print(article['content'])

# Get KB statistics
stats = kb.get_stats()
print(f"KB has {stats['document_count']} documents")
```

## How It Works

### Embedding Model

- **Default:** `text-embedding-3-small` (cost-effective, good quality)
- **Override:** Set `OPENAI_EMBEDDING_MODEL` environment variable
- **Alternative:** `text-embedding-3-large` (better quality, higher cost)

### Search Process

1. User query is converted to an embedding using OpenAI
2. ChromaDB performs cosine similarity search
3. Results are ranked by similarity score (0-1)
4. Results below `min_confidence` threshold are filtered out
5. Top `top_k` results are returned

### Confidence Scores

- **High (≥0.7):** Very relevant, likely answers the question
- **Medium (0.4-0.7):** Somewhat relevant, may be helpful
- **Low (<0.4):** Not very relevant, probably not helpful

## Troubleshooting

### "Collection not found" Error

Run the ingestion script first:
```bash
python ingest_kb.py
```

### "OPENAI_API_KEY not set" Error

Set your OpenAI API key:
```bash
export OPENAI_API_KEY="your-key-here"
```

Or add to `.env` file and load with `python-dotenv`.

### Empty Search Results

1. Check if KB is initialized: `kb.is_available()`
2. Lower the `min_confidence` threshold
3. Try a more general query
4. Verify embeddings were generated during ingestion

### ChromaDB Directory Permissions

Ensure the `chroma_db` directory is writable:
```bash
chmod 755 chroma_db
```

## File Structure

```
kb/
├── __init__.py
├── vector_store.py      # ChromaDB implementation
├── ingest_markdown.py   # Ingestion script
├── README.md            # Original README
└── SETUP.md            # This file

chroma_db/              # ChromaDB data (created after ingestion)
└── ...

ITAM_ITSM_KB_v2.md      # Source knowledge base file
ingest_kb.py            # Quick ingestion script
```

## Cost Considerations

- **Embedding Generation:** ~$0.02 per 1M tokens (text-embedding-3-small)
- **Ingestion:** One-time cost when ingesting the KB
- **Search:** Each search query generates one embedding (~$0.00002 per query)

For a 2000-page KB:
- Ingestion: ~$0.10-0.50 (one-time)
- Per query: ~$0.00002

## Next Steps

1. Ingest your knowledge base: `python ingest_kb.py`
2. Test the KB: Use the examples above
3. Integrate with chatbot: The `kb_handler.py` node already uses this
4. Monitor performance: Adjust `min_confidence` and `top_k` as needed

