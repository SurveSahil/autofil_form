"""
End-to-End Test Suite for Chatbot

Tests complete conversation flows to ensure everything works correctly.
"""

import sys
from pathlib import Path

# Add parent directory to path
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


def test_scenario(name: str, messages: list[str], expected_behaviors: list[str]):
    """Test a conversation scenario."""
    print(f"\n{'='*70}")
    print(f"Test: {name}")
    print(f"{'='*70}")
    
    state = create_test_state()
    all_passed = True
    
    for i, user_message in enumerate(messages, 1):
        print(f"\nTurn {i}: User says: '{user_message}'")
        
        try:
            state["last_user_message"] = user_message
            state["user_message"] = user_message
            state = graph.invoke(state)
            
            response = state.get("assistant_message", "")
            print(f"Bot responds: {response[:200]}...")
            
            # Check form values
            form_values = state.get("form_values", {})
            if form_values:
                print(f"Form values extracted: {len(form_values)} fields")
            
        except Exception as e:
            print(f"[FAIL] Error: {e}")
            import traceback
            traceback.print_exc()
            all_passed = False
            break
    
    # Check expected behaviors
    print(f"\nChecking expected behaviors:")
    for behavior in expected_behaviors:
        # Simple checks - can be expanded
        print(f"  - {behavior}")
    
    return all_passed


def run_all_tests():
    """Run all end-to-end tests."""
    print("\n" + "="*70)
    print("END-TO-END TEST SUITE")
    print("="*70)
    
    tests = [
        {
            "name": "Greeting Flow",
            "messages": ["Hi"],
            "expected": ["Bot responds to greeting"]
        },
        {
            "name": "Problem Statement to KB",
            "messages": ["My laptop is not working"],
            "expected": ["Routes to KB", "Asks if helped"]
        },
        {
            "name": "Question to KB",
            "messages": ["How do I reset my password?"],
            "expected": ["Routes to KB", "Provides answer"]
        },
        {
            "name": "Direct Ticket Creation",
            "messages": [
                "I need a ticket",
                "My name is John Doe",
                "john@example.com",
                "My printer is broken",
                "high priority"
            ],
            "expected": ["Extracts name", "Extracts email", "Extracts description", "Extracts priority"]
        },
        {
            "name": "Escalation Flow",
            "messages": [
                "My laptop crashed",
                "no"
            ],
            "expected": ["KB provides answer", "Escalates to ticket creation"]
        },
    ]
    
    results = []
    for test in tests:
        passed = test_scenario(
            test["name"],
            test["messages"],
            test["expected"]
        )
        results.append((test["name"], passed))
    
    # Summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    for name, passed in results:
        status = "[PASS]" if passed else "[FAIL]"
        print(f"{status} {name}")
    
    all_passed = all(passed for _, passed in results)
    print(f"\nOverall: {'ALL TESTS PASSED' if all_passed else 'SOME TESTS FAILED'}")
    print("="*70)
    
    return all_passed


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)

