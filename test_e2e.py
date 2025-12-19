"""
End-to-End Test Script for the New Reference Architecture System

Tests the complete flow:
1. Greeting
2. Problem statement -> KB search
3. KB response -> ticket confirmation
4. Ticket collection (all fields)
5. Preview -> Confirmation -> Submission
"""

import sys
from datetime import datetime
from dotenv import load_dotenv
load_dotenv()

from app.graph import get_graph
from app.state import GlobalState
from langgraph.checkpoint.memory import MemorySaver
import uuid

def create_initial_state() -> GlobalState:
    """Create initial state for testing"""
    from app.ticket_schema import build_form_schema
    it_support_schema = build_form_schema()
    
    return {
        "conversation_id": f"test-{uuid.uuid4().hex[:8]}",
        "messages": [],
        "form_schema": it_support_schema,
        "form_data": {},
        "form_values": {},
        "is_form_valid": False,
        "validation_errors": {},
        "missing_fields": ["name", "email", "category", "description", "priority"],
        "missing_required_fields": ["name", "email", "category", "description", "priority"],
        "required_field_ids": ["name", "email", "category", "description", "priority"],
        "optional_field_ids": ["device_id", "location", "phone"],
        "submission_state": "idle",
        "last_user_message": "",
        "user_message": "",
        "assistant_message": "",
        "intent_classification": {},
        "extraction_results": {},
        "kb_results": {},
        "kb_query_history": [],
        "kb_resolved": False,
        "pending_escalation_confirmation": False,
        "escalation_confirmed": False,
        "resolution_confirmed": False,
        "escalation_attempts": 0,
        "conversation_mode": True,
        "ticket_filing_requested": False,
        "last_question": None,
        "awaiting_confirmation": False,
        "awaiting_ticket_confirmation": False,
        "confirmation_action": None,
        "ticket_collection_complete": False,
        "current_extra_field_index": 0,
        "current_agent": "chatbot",
        "ticket_preview_shown": False,
        "validation_summary": {},
        "pending_question": None,
        "inquiry_history": {},
        "submission_summary": {},
        "last_command": None,
    }


def test_scenario(name: str, user_inputs: list, expected_contains: list = None, check_form_values: bool = False):
    """Test a scenario with multiple user inputs"""
    print(f"\n{'='*70}")
    print(f"TEST SCENARIO: {name}")
    print(f"{'='*70}\n")
    
    app = get_graph()
    state = create_initial_state()
    thread_id = state["conversation_id"]
    config = {"configurable": {"thread_id": thread_id}}
    
    all_passed = True
    
    for i, user_input in enumerate(user_inputs, 1):
        print(f"\n[Turn {i}] User: {user_input}")
        print("-" * 70)
        
        # Update state with user input
        state["last_user_message"] = user_input
        state["user_message"] = user_input
        
        # Add user message to messages
        messages = state.get("messages", [])
        messages.append({
            "role": "user",
            "content": user_input,
            "timestamp": datetime.now().isoformat()
        })
        state["messages"] = messages
        
        # First turn: include initial state
        if i == 1:
            input_message = state.copy()
        else:
            input_message = {"last_user_message": user_input, "user_message": user_input}
        
        try:
            # Stream through graph
            for event in app.stream(input_message, config=config):
                for node_name, state_update in event.items():
                    if state_update:
                        state = {**state, **state_update}
            
            # Get response
            messages = state.get("messages", [])
            response = state.get("assistant_message", "")
            
            if not response and messages:
                last_msg = messages[-1]
                if isinstance(last_msg, dict) and last_msg.get("role") == "assistant":
                    content = last_msg.get("content", "")
                    if "HANDOFF_TO_TICKET_AGENT" not in content and "handoff_to_ticket" not in content.lower():
                        response = content
            
            if response:
                # Remove emojis and special characters for Windows console
                import re
                response_clean = re.sub(r'[^\x00-\x7F]+', '', response)
                print(f"Bot: {response_clean[:300]}..." if len(response_clean) > 300 else f"Bot: {response_clean}")
            
            # Show state info
            print(f"\n[State] conversation_mode: {state.get('conversation_mode')}")
            print(f"[State] ticket_filing_requested: {state.get('ticket_filing_requested')}")
            print(f"[State] last_question: {state.get('last_question')}")
            print(f"[State] awaiting_confirmation: {state.get('awaiting_confirmation')}")
            print(f"[State] awaiting_ticket_confirmation: {state.get('awaiting_ticket_confirmation')}")
            print(f"[State] ticket_collection_complete: {state.get('ticket_collection_complete')}")
            
            # Show form values if requested
            if check_form_values:
                form_values = state.get("form_values", {})
                if form_values:
                    print(f"\n[Form Values]")
                    for field_id, value in form_values.items():
                        if isinstance(value, dict):
                            val = value.get("value", value)
                        else:
                            val = value
                        print(f"  - {field_id}: {val}")
            
            # Check expected content
            if expected_contains and i <= len(expected_contains):
                expected = expected_contains[i-1]
                if expected:
                    if isinstance(expected, str):
                        expected_list = [expected]
                    else:
                        expected_list = expected
                    
                    found = any(exp.lower() in response.lower() for exp in expected_list if exp)
                    if found:
                        print(f"[OK] Expected content found: {expected_list}")
                    else:
                        print(f"[WARN] Expected content not found: {expected_list}")
                        all_passed = False
            
        except Exception as e:
            print(f"[ERROR] {e}")
            import traceback
            traceback.print_exc()
            all_passed = False
            return False
    
    # Final state check
    if check_form_values:
        form_values = state.get("form_values", {})
        missing_required = state.get("missing_required_fields", [])
        print(f"\n[Final State]")
        print(f"  - Form values collected: {len(form_values)}")
        print(f"  - Missing required fields: {missing_required}")
        print(f"  - Ticket collection complete: {state.get('ticket_collection_complete')}")
        print(f"  - Submission state: {state.get('submission_state')}")
    
    print(f"\n{'='*70}")
    print(f"SCENARIO COMPLETE: {name} - {'PASSED' if all_passed else 'FAILED'}")
    print(f"{'='*70}\n")
    return all_passed


def main():
    """Run all test scenarios"""
    print("\n" + "="*70)
    print("END-TO-END TESTING - Reference Architecture System")
    print("="*70)
    
    results = []
    
    # Test 1: Simple greeting
    passed = test_scenario(
        "Simple Greeting",
        ["Hi"],
        [["hi", "hello", "help"]]
    )
    results.append(("Simple Greeting", passed))
    
    # Test 2: Problem statement -> KB search
    passed = test_scenario(
        "Problem Statement to KB Search",
        ["My laptop is not working"],
        [["laptop", "working", "help", "troubleshoot"]]
    )
    results.append(("Problem Statement to KB Search", passed))
    
    # Test 3: KB response -> Ticket confirmation
    passed = test_scenario(
        "KB Response to Ticket Confirmation",
        ["My laptop is not working", "No, it didn't help"],
        [["laptop"], ["ticket", "create"]]
    )
    results.append(("KB Response to Ticket Confirmation", passed))
    
    # Test 4: Full ticket flow (with description auto-filled)
    passed = test_scenario(
        "Full Ticket Flow (Auto-filled Description)",
        [
            "My laptop is not working",
            "No, it didn't help",
            "Yes, create a ticket",
            "Hardware",
            "John Doe",
            "john.doe@example.com",
            "High",
        ],
        [
            ["laptop"],
            ["ticket"],
            ["category"],
            ["name"],
            ["email"],
            ["priority"],
            ["preview", "ticket preview"]
        ],
        check_form_values=True
    )
    results.append(("Full Ticket Flow (Auto-filled Description)", passed))
    
    # Test 5: Direct ticket request (no KB)
    passed = test_scenario(
        "Direct Ticket Request",
        [
            "I need to create a ticket",
            "Hardware",
            "Jane Smith",
            "jane.smith@example.com",
            "Medium",
        ],
        [
            ["ticket", "category"],
            ["name"],
            ["email"],
            ["priority"],
            ["preview", "description"]
        ],
        check_form_values=True
    )
    results.append(("Direct Ticket Request", passed))
    
    # Test 6: Ticket submission flow
    passed = test_scenario(
        "Ticket Submission Flow",
        [
            "I need a ticket for a broken printer",
            "Hardware",
            "Bob Johnson",
            "bob@example.com",
            "High",
            "submit"
        ],
        [
            ["ticket", "category"],
            ["name"],
            ["email"],
            ["priority"],
            ["preview", "submit"],
            ["submitted", "ticket id", "created"]
        ],
        check_form_values=True
    )
    results.append(("Ticket Submission Flow", passed))
    
    # Test 7: Edit flow after preview
    passed = test_scenario(
        "Edit Flow After Preview",
        [
            "Create a ticket",
            "Software",
            "Alice Brown",
            "alice@example.com",
            "Low",
            "edit",
            "priority",  # Explicit field selection
            "High"       # New value
        ],
        [
            ["category"],
            ["name"],
            ["email"],
            ["priority"],
            ["preview"],
            ["change", "priority"],  # Correct expectation: menu shows "change" and lists "priority"
            ["priority"],            # System asks for priority
            ["preview"]              # Returns to preview with updated value
        ],
        check_form_values=True
    )
    results.append(("Edit Flow After Preview", passed))
    
    # Test 8: Question to KB (no ticket needed)
    passed = test_scenario(
        "Question to KB (No Ticket)",
        [
            "How do I reset my password?",
            "Yes, that helped"
        ],
        [
            ["password", "reset"],
            ["help", "glad"]
        ]
    )
    results.append(("Question to KB (No Ticket)", passed))
    
    # Summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    passed_count = sum(1 for _, p in results if p)
    total_count = len(results)
    
    for name, passed in results:
        status = "[PASS]" if passed else "[FAIL]"
        print(f"{status} {name}")
    
    print(f"\nOverall: {passed_count}/{total_count} tests passed")
    print("="*70 + "\n")
    
    return passed_count == total_count


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
