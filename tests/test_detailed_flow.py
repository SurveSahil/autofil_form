"""
Very detailed test to trace execution flow.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import logging

# Set up detailed logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Load environment
load_dotenv()

from app.graph import create_graph
from app.state import GlobalState

def test_detailed_flow():
    """Test with extremely detailed output."""
    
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
    
    message = "My laptop is not working"
    print(f"\n{'='*70}")
    print(f"INPUT: '{message}'")
    print(f"{'='*70}")
    
    state["last_user_message"] = message
    
    # Run graph
    result = graph.invoke(state)
    
    # Print all important keys
    print(f"\n{'='*70}")
    print("STATE AFTER EXECUTION")
    print(f"{'='*70}")
    print(f"\n1. Routing:")
    print(f"   - current_intent: {result.get('current_intent')}")
    print(f"   - routing_decision: {result.get('routing_decision')}")
    
    print(f"\n2. Messages:")
    for msg in result.get('messages', []):
        print(f"   - {msg.get('role')}: {msg.get('content')}")
    
    print(f"\n3. Extracted Fields:")
    for field, data in result.get('extracted_fields', {}).items():
        print(f"   - {field}:")
        print(f"     value: {data.get('value')}")
        print(f"     confidence: {data.get('confidence')}")
        print(f"     source: {data.get('source')}")
    
    print(f"\n4. Form Schema:")
    form_schema = result.get('form_schema', {})
    print(f"   - required_fields: {[f.get('field_id') for f in form_schema.get('required_fields', [])]}")
    print(f"   - optional_fields: {[f.get('field_id') for f in form_schema.get('optional_fields', [])]}")
    
    print(f"\n5. Form Values:")
    for field, data in result.get('form_values', {}).items():
        if isinstance(data, dict):
            print(f"   - {field}:")
            print(f"     value: {data.get('value')}")
            print(f"     confidence: {data.get('confidence')}")
        else:
            print(f"   - {field}: {data}")
    
    print(f"\n6. Extraction Results:")
    extraction_results = result.get('extraction_results', {})
    print(f"   - extracted_fields: {extraction_results.get('extracted_fields', {})}")
    print(f"   - fields_applied: {extraction_results.get('fields_applied', [])}")
    print(f"   - fields_skipped: {extraction_results.get('fields_skipped', [])}")
    
    print(f"\n7. Merge Audit (last entry):")
    merge_audit = result.get('merge_audit', [])
    if merge_audit:
        last_audit = merge_audit[-1]
        print(f"   - fields_applied: {last_audit.get('fields_applied', [])}")
        print(f"   - fields_skipped: {last_audit.get('fields_skipped', [])}")
        for entry in last_audit.get('audit_entries', []):
            print(f"   - {entry.get('field_id')}: {entry.get('decision')} - {entry.get('reason')}")
    
    print(f"\n8. Response:")
    print(f"   {result.get('assistant_message')}")
    
    print(f"\n{'='*70}")

if __name__ == "__main__":
    test_detailed_flow()
