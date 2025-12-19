"""Test edit flow directly"""
from app.agents import TicketAgent
from app.ticket_schema import build_form_schema
import logging

logging.basicConfig(level=logging.INFO, format='%(message)s')

t = TicketAgent()

# Simulate: priority is low, user is in edit mode and says "High"
form_values = {'priority': {'value': 'low'}, 'name': {'value': 'Alice'}, 'email': {'value': 'alice@example.com'}, 'category': {'value': 'software'}, 'description': {'value': 'Create a ticket'}}
last_question = 'edit_field_selection'
user_msg = 'High'

print("=" * 70)
print("TEST 1: _process_user_response")
print("=" * 70)
result = t._process_user_response(form_values, last_question, user_msg, None, 0, [], {})

print(f"\nResult:")
print(f"  new_last_question: {result[1]}")
print(f"  priority in form_values: {result[0].get('priority')}")
print(f"  Expected: priority should be 'high', last_question should be None")

print("\n" + "=" * 70)
print("TEST 2: _ask_next_field with override")
print("=" * 70)

# Now test _ask_next_field with the updated form values
updated_form_values = result[0]
new_last_question = result[1]

state = {
    'last_question': 'edit_field_selection',  # Old state
    'form_schema': build_form_schema()
}

result2 = t._ask_next_field(updated_form_values, 0, state, state['form_schema'], None, new_last_question)

print(f"\nResult:")
print(f"  returned last_question: {result2.get('last_question')}")
print(f"  ticket_collection_complete: {result2.get('ticket_collection_complete')}")
print(f"  Expected: last_question should be None, ticket_collection_complete should be True")
