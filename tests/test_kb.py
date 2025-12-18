"""Quick test script to verify KB is working."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from kb.vector_store import get_kb_store

# Get KB store
kb = get_kb_store()

# Check stats
stats = kb.get_stats()
print("KB Stats:", stats)
print()

# Test search
if kb.is_available():
    print("Testing search for 'password reset'...")
    results = kb.search("password reset", top_k=3)
    
    print(f"\nFound {len(results)} results:\n")
    for article, score in results:
        print(f"Score: {score:.3f}")
        print(f"Title: {article['title']}")
        print(f"Section: {article.get('section_path', 'N/A')}")
        print(f"Content preview: {article['content'][:150]}...")
        print("-" * 80)
else:
    print("KB is not available. Make sure you've run: python ingest_kb.py")

