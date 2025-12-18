"""
Simple test for ticket submission.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent.parent))
load_dotenv()

from app.graph import create_graph
from app.state import GlobalState

graph = create_graph()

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

messages = ["Hii", "My laptop is not working", "my laptop is not working", "yess"]

for i, msg in enumerate(messages, 1):
    print(f"\n=== TURN {i}: '{msg}' ===")
    state["last_user_message"] = msg
    result = graph.invoke(state)
    state = result
    
    print(f"Intent: {result.get('current_intent')}")
    print(f"Routing: {result.get('routing_decision')}")
    print(f"Ticket ID: {result.get('ticket_id')}")
    
    if result.get('ticket_id'):
        print("\n*** SUCCESS! Ticket was submitted! ***")
        break

print(f"\n=== FINAL ===")
print(f"Ticket ID: {state.get('ticket_id')}")
print(f"Form: {state.get('form_values')}")
