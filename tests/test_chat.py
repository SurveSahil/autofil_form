"""
Quick Chat Test - Shows current conversation mode
"""
import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

# Load environment variables from .env file
from dotenv import load_dotenv
load_dotenv()

from main import invoke_graph, create_initial_state, generate_session_id

# Check mode
openai_enabled = bool(os.environ.get("OPENAI_API_KEY"))
print("\n" + "="*70)
print(f"  MODE: {'🤖 LLM-POWERED' if openai_enabled else '📋 TEMPLATE FALLBACK'}")
print("="*70)

if not openai_enabled:
    print("\n⚠️  OpenAI API key not set. Using template responses.")
    print("   To enable LLM conversation:")
    print("   1. Get API key from https://platform.openai.com/api-keys")
    print("   2. Set environment variable: OPENAI_API_KEY=your-key")
    print("   3. Or create .env file with OPENAI_API_KEY=your-key")
    print()

# Create session
session_id = generate_session_id()
state = create_initial_state(session_id)

# Test conversation
test_messages = [
    "Hello",
    "My laptop screen is flickering",
    "It's a hardware issue and it's high urgency"
]

for msg in test_messages:
    print(f"\n👤 User: {msg}")
    state = invoke_graph(state, msg)
    response = state.get('assistant_message', 'No response')
    print(f"🤖 Assistant: {response}")
    
    # Show what's happening under the hood
    routing = state.get('routing_decision', 'unknown')
    intent = state.get('current_intent', 'unknown')
    print(f"   └─ [Debug: routing={routing}, intent={intent}]")

# Show final state
print("\n" + "="*70)
print("FORM STATE:")
form_values = state.get('form_values', {})
if form_values:
    for field_id, field_data in form_values.items():
        if isinstance(field_data, dict):
            val = field_data.get('value', '')
            print(f"  ✓ {field_id}: {val}")
else:
    print("  (No fields extracted)")

missing = state.get('missing_required_fields', [])
print(f"\nMissing: {missing}")
print(f"Valid: {state.get('is_form_valid', False)}")
print("="*70)

if not openai_enabled:
    print("\n💡 TIP: Without OpenAI, extraction doesn't work.")
    print("   Set OPENAI_API_KEY to enable intelligent extraction and conversation.")
