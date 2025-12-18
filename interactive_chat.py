"""
Interactive Chat Demo - Test the LLM-powered conversation
"""
from dotenv import load_dotenv
load_dotenv()

import sys
sys.path.insert(0, '.')

from main import invoke_graph, create_initial_state, generate_session_id
import os

# Verify OpenAI is enabled
print("\n" + "="*70)
if os.environ.get("OPENAI_API_KEY"):
    print("  ✓ OpenAI Enabled - LLM-powered conversation active!")
else:
    print("  ✗ OpenAI NOT enabled - template mode only")
print("="*70 + "\n")

# Create session
state = create_initial_state(generate_session_id())

# Interactive loop
print("Chat with the assistant (type 'quit' to exit):")
print("Try: 'My printer isn't working, it's a hardware problem, high priority'\n")

while True:
    try:
        user_input = input("You: ").strip()
        if not user_input:
            continue
        
        if user_input.lower() in ['quit', 'exit']:
            print("\nGoodbye!")
            break
        
        # Process message
        state = invoke_graph(state, user_input)
        response = state.get('assistant_message', 'No response')
        print(f"\nAssistant: {response}\n")
        
        # Show extracted fields if any
        form_values = state.get('form_values', {})
        if form_values:
            print("📋 Extracted so far:")
            for field_id, field_data in form_values.items():
                if isinstance(field_data, dict):
                    val = field_data.get('value', '')
                    if val:
                        print(f"  ✓ {field_id}: {val}")
            print()
        
        # Show if form is complete
        if state.get('is_form_valid'):
            print("✅ Form is complete! You can submit now.\n")
        
    except KeyboardInterrupt:
        print("\n\nGoodbye!")
        break
    except Exception as e:
        print(f"\nError: {e}\n")
