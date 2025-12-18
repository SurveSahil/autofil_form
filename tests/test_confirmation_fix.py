"""
Test confirmation detection with the exact user scenario.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Load environment
load_dotenv()

from app.graph import create_graph
from app.state import GlobalState

def test_user_scenario():
    """Test the exact scenario user reported."""
    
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
    
    # Test messages matching user's scenario
    test_messages = [
        "Hii",                                          # Turn 1: Greeting
        "My laptop is not working",                    # Turn 2: Description
        "my laptop is not working",                    # Turn 3: Repeat
        "yess",                                         # Turn 4: Confirmation attempt
    ]
    
    for i, message in enumerate(test_messages, 1):
        print(f"\n{'='*70}")
        print(f"TURN {i}: User says: '{message}'")
        print(f"{'='*70}")
        
        state["last_user_message"] = message
        
        # Run graph
        result = graph.invoke(state)
        
        # Update state for next iteration
        state = result
        
        # Print state after this turn
        print(f"\nIntent: {result.get('current_intent')}")
        print(f"Routing: {result.get('routing_decision')}")
        print(f"Form Complete: {result.get('is_form_complete')}")
        print(f"\nExtracted Fields: {result.get('form_values', {})}")
        
        assistant_msg = result.get('assistant_message', '')
        try:
            print(f"Response: {assistant_msg}")
        except (UnicodeEncodeError, UnicodeDecodeError):
            print(f"Response: [encoding error in message]")
        
        # Check if ticket was submitted
        ticket_id = result.get('ticket_id')
        if ticket_id:
            print(f"\n🎉 TICKET SUBMITTED: {ticket_id}")
            print(f"✅ SUCCESS - User said 'yess' and ticket was created!")
            break
    
    # Final summary
    print(f"\n{'='*70}")
    print("FINAL STATE")
    print(f"{'='*70}")
    print(f"Form values: {state.get('form_values')}")
    print(f"Form complete: {state.get('is_form_complete')}")
    print(f"Ticket ID: {state.get('ticket_id')}")
    
    from app.ticket_schema import get_missing_required_fields
    missing = get_missing_required_fields(state.get('form_values', {}))
    print(f"Missing fields: {missing}")

if __name__ == "__main__":
    test_user_scenario()
