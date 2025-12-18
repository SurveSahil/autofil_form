"""
Quick test script to verify chatbot is working.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.graph import graph
from app.state import GlobalState
from app.ticket_schema import build_form_schema

def test_basic_flow():
    """Test basic chatbot flow."""
    print("Testing chatbot basic flow...")
    print("=" * 70)
    
    # Create initial state
    state: GlobalState = {
        "conversation_id": "test-session",
        "messages": [],
        "form_schema": build_form_schema(),
        "form_data": {},
        "form_values": {},
        "extracted_fields": {},
        "extraction_history": [],
        "is_form_valid": False,
        "validation_errors": {},
        "missing_fields": [],
        "missing_required_fields": [],
        "required_field_ids": ["name", "email", "category", "description", "priority"],
        "optional_field_ids": ["device_id", "location", "phone"],
        "submission_state": "idle",
        "last_user_message": "",
        "user_message": "",
        "assistant_message": "",
        "intent_classification": {},
        "routing_decision": "",
        "extraction_results": {},
        "kb_results": {},
        "kb_query_history": [],
        "kb_resolved": False,
        "pending_escalation_confirmation": False,
        "escalation_confirmed": False,
        "resolution_confirmed": False,
        "escalation_attempts": 0,
        "merge_audit": [],
        "validation_summary": {},
        "pending_question": None,
        "inquiry_history": {},
        "submission_summary": {},
        "last_command": None,
        "safety_command": "",
        "current_intent": "",
        "active_form_type": "",
        "topic_change_detected": False,
    }
    
    # Test 1: Greeting
    print("\nTest 1: Greeting")
    print("-" * 70)
    state["last_user_message"] = "Hi"
    state["user_message"] = "Hi"
    try:
        result = graph.invoke(state)
        print(f"Response: {result.get('assistant_message', 'No response')[:200]}")
        print("[PASS] Greeting handled")
    except Exception as e:
        print(f"[FAIL] Error: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Test 2: Problem statement
    print("\nTest 2: Problem Statement")
    print("-" * 70)
    state["last_user_message"] = "My laptop is not working"
    state["user_message"] = "My laptop is not working"
    try:
        result = graph.invoke(state)
        print(f"Response: {result.get('assistant_message', 'No response')[:200]}")
        print("[PASS] Problem statement handled")
    except Exception as e:
        print(f"[FAIL] Error: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    print("\n" + "=" * 70)
    print("Basic tests complete!")
    print("=" * 70)
    return True

if __name__ == "__main__":
    success = test_basic_flow()
    sys.exit(0 if success else 1)

