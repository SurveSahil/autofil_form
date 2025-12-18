"""
Manual Flow Test - Simulates real user interactions
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.graph import graph
from app.state import GlobalState
from app.ticket_schema import build_form_schema


def create_test_state() -> GlobalState:
    """Create initial test state."""
    return {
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


def test_conversation(messages):
    """Test a conversation flow."""
    print("\n" + "="*70)
    print("CONVERSATION TEST")
    print("="*70)
    
    state = create_test_state()
    
    for i, user_msg in enumerate(messages, 1):
        print(f"\n[Turn {i}] User: {user_msg}")
        print("-" * 70)
        
        try:
            state["last_user_message"] = user_msg
            state["user_message"] = user_msg
            state = graph.invoke(state)
            
            response = state.get("assistant_message", "")
            print(f"Bot: {response}")
            
            # Show form status
            form_values = state.get("form_values", {})
            missing = state.get("missing_required_fields", [])
            
            if form_values or missing:
                print("\n[Form Status]")
                if form_values:
                    print("Filled:", list(form_values.keys()))
                if missing:
                    print("Missing:", missing)
            
        except Exception as e:
            print(f"[ERROR] {e}")
            import traceback
            traceback.print_exc()
            return False
    
    print("\n" + "="*70)
    print("Test completed successfully!")
    print("="*70)
    return True


if __name__ == "__main__":
    # Test 1: Simple greeting
    print("\nTEST 1: Greeting")
    test_conversation(["Hi"])
    
    # Test 2: Problem statement
    print("\n\nTEST 2: Problem Statement")
    test_conversation(["My laptop is not working"])
    
    # Test 3: Direct ticket info
    print("\n\nTEST 3: Direct Ticket Info")
    test_conversation([
        "I need a ticket for a broken printer",
        "My name is John Doe",
        "john@example.com",
        "high priority"
    ])

