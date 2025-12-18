"""
Debug the user's reported issue
"""

import os
import sys

from dotenv import load_dotenv
load_dotenv()

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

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
                {"field_id": "category", "label": "Issue Category", "type": "select", "constraints": {"options": ["hardware", "software", "network", "access", "general"]}},
                {"field_id": "description", "label": "Description", "type": "textarea", "constraints": {"min_length": 10}},
                {"field_id": "priority", "label": "Priority", "type": "select", "constraints": {"options": ["critical", "high", "medium", "low"]}},
            ],
            "optional_fields": []
        },
        required_field_ids=["category", "description", "priority"],
        optional_field_ids=[],
        submission_state="idle",
        is_form_valid=False,
        missing_required_fields=["category", "description", "priority"],
        validation_errors={},
    )


def test_conversation():
    state = create_initial_state()
    
    messages = [
        "Hii",
        "My laptop is not working",
        "my laptop is not working",
        "yess"
    ]
    
    for i, msg in enumerate(messages, 1):
        print(f"\n{'='*60}")
        print(f"TURN {i}: {msg}")
        print('='*60)
        
        state["last_user_message"] = msg
        state["messages"] = state.get("messages", []) + [{"role": "user", "content": msg}]
        
        result = graph.invoke(state)
        
        print(f"Response: {result.get('assistant_message')}")
        print(f"Intent: {result.get('current_intent')}")
        print(f"Routing: {result.get('routing_decision')}")
        print(f"Form values: {result.get('form_values')}")
        print(f"Is form valid: {result.get('is_form_valid')}")
        print(f"Missing fields: {result.get('missing_required_fields')}")
        print(f"Submission state: {result.get('submission_state')}")
        
        state = result
        state["messages"] = state.get("messages", []) + [{"role": "assistant", "content": result.get('assistant_message')}]


if __name__ == "__main__":
    test_conversation()
