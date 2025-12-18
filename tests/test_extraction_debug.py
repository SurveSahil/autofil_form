"""
Test with debug output to see what's happening in the extraction pipeline.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Load environment
load_dotenv()

from app.graph import create_graph
from app.state import GlobalState

def test_with_debug():
    """Test with debug output."""
    
    graph = create_graph()
    
    # Initial state
    state = GlobalState(
        conversation_history=[],
        last_user_message="",
        last_assistant_message="",
        form_values={},
        field_extraction_history=[],
        intent_history=[],
        kb_interaction_count=0,
        current_intent="",
        routing_decision="",
        is_form_complete=False,
        kb_active=False,
        safety_command="",
        extracted_fields={},
    )
    
    # Test just the laptop message
    message = "My laptop is not working"
    
    print(f"Testing message: '{message}'")
    print("="*70)
    
    state["last_user_message"] = message
    
    # Run graph
    result = graph.invoke(state)
    
    # Debug output
    print(f"\nMessages array: {result.get('messages', [])}")
    print(f"\nExtracted fields: {result.get('extracted_fields', {})}")
    print(f"\nForm values: {result.get('form_values', {})}")
    print(f"\nExtraction results: {result.get('extraction_results', {})}")
    print(f"\nResponse: {result.get('assistant_message')}")

if __name__ == "__main__":
    test_with_debug()
