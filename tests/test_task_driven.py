"""
Test script for TASK-DRIVEN ticket system.

This tests that:
1. System is deterministic, not chatty
2. Only asks for required fields
3. "File the ticket" immediately submits
4. No repeated questions
5. KB is used for questions (no hallucination)
"""

import os
import sys
from pathlib import Path

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.graph import graph
from app.state import GlobalState

def create_initial_state() -> GlobalState:
    """Create a fresh initial state."""
    return GlobalState(
        messages=[],
        last_user_message="",
        assistant_message="",
        form_values={},
        form_schema={
            "required_fields": [
                {"field_id": "category", "label": "Category", "type": "select", "constraints": {"options": ["hardware", "software", "network", "access", "general"]}},
                {"field_id": "description", "label": "Description", "type": "textarea", "constraints": {"min_length": 10}},
                {"field_id": "priority", "label": "Priority", "type": "select", "constraints": {"options": ["critical", "high", "medium", "low"]}},
            ],
            "optional_fields": [
                {"field_id": "device_id", "label": "Device ID", "type": "text"},
                {"field_id": "location", "label": "Location", "type": "text"},
                {"field_id": "name", "label": "Name", "type": "text"},
                {"field_id": "email", "label": "Email", "type": "email"},
                {"field_id": "phone", "label": "Phone", "type": "phone"},
            ]
        },
        required_field_ids=["category", "description", "priority"],
        optional_field_ids=["device_id", "location", "name", "email", "phone"],
        submission_state="idle",
        is_form_valid=False,
        missing_required_fields=["category", "description", "priority"],
        validation_errors={},
    )


def test_conversation(messages: list[str], test_name: str):
    """Run a test conversation and print results."""
    print(f"\n{'='*60}")
    print(f"TEST: {test_name}")
    print(f"{'='*60}")
    
    state = create_initial_state()
    
    for i, msg in enumerate(messages, 1):
        print(f"\n[USER {i}]: {msg}")
        
        # Update state with message
        state["last_user_message"] = msg
        state["messages"] = state.get("messages", []) + [{"role": "user", "content": msg}]
        
        # Run through graph
        result = graph.invoke(state)
        
        # Get response
        response = result.get("assistant_message", "")
        print(f"[BOT]: {response}")
        
        # Show form state
        form_values = result.get("form_values", {})
        if form_values:
            print(f"[FORM]: {form_values}")
        
        # Show submission state
        sub_state = result.get("submission_state", "idle")
        if sub_state != "idle":
            print(f"[SUBMISSION]: {sub_state}")
            if sub_state == "submitted":
                ticket_id = result.get("ticket_id", "N/A")
                print(f"[TICKET ID]: {ticket_id}")
        
        # Update state for next turn
        state = result
    
    print(f"\n{'='*60}")
    return state


def main():
    print("="*60)
    print("TASK-DRIVEN TICKET SYSTEM TEST")
    print("="*60)
    
    # Test 1: Simple ticket creation
    test_conversation([
        "My laptop won't turn on",
        "It's a hardware issue, critical priority",
    ], "Simple ticket (should ask for remaining fields)")
    
    # Test 2: Providing all info at once
    test_conversation([
        "I need help with a software issue. My Outlook keeps crashing when I try to open attachments. This is high priority.",
    ], "All required info in one message")
    
    # Test 3: File ticket command
    test_conversation([
        "My printer is broken, it's a hardware issue",
        "File the ticket",
    ], "File ticket command (should submit immediately)")
    
    # Test 4: Question (should use KB)
    test_conversation([
        "How do I reset my password?",
    ], "Question (should use KB, not hallucinate)")
    
    # Test 5: Direct submit command
    test_conversation([
        "Network is down in Building A, high priority",
        "Submit it now",
    ], "Submit command")
    
    print("\n" + "="*60)
    print("ALL TESTS COMPLETE")
    print("="*60)


if __name__ == "__main__":
    main()
