"""
Interactive CLI Chat Interface for LangGraph Autofill Form System

Run this to chat with the system in your terminal.
"""

import sys
import io
from datetime import datetime
from typing import Dict, Any

# Set UTF-8 encoding for Windows terminal
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

from app.state import GlobalState
from app.graph import graph
from app.nodes.chat_controller import chat_controller
from app.nodes.intent_router import intent_router
from app.nodes.schema_manager import schema_manager
from app.nodes.field_extractor import field_extractor
from app.nodes.field_merger import field_merger
from app.nodes.validation_checker import validation_checker
from app.nodes.missing_field_inquiry import missing_field_inquiry
from app.nodes.response_generator import response_generator
from app.nodes.submission_controller import submission_controller
from app.nodes.kb_handler import kb_handler


def print_banner():
    """Print welcome banner."""
    print("\n" + "=" * 70)
    print(" " * 15 + "LangGraph Autofill Form System")
    print(" " * 20 + "Interactive Chat Interface")
    print("=" * 70)
    print("\nType your messages to interact with the AI assistant.")
    print("Commands:")
    print("  /help    - Show available commands")
    print("  /status  - Show current form status")
    print("  /reset   - Reset the conversation")
    print("  /submit  - Submit the form")
    print("  /cancel  - Cancel the form")
    print("  /review  - Review before submitting")
    print("  /quit    - Exit the chat")
    print("=" * 70 + "\n")


def print_help():
    """Print help information."""
    print("\nAvailable Commands:")
    print("  /help    - Show this help message")
    print("  /status  - Display current form data and validation status")
    print("  /reset   - Start a new conversation")
    print("  /submit  - Submit the completed form")
    print("  /cancel  - Cancel the current form")
    print("  /review  - Review form data before submitting")
    print("  /quit    - Exit the chat interface")
    print("\nExample conversations:")
    print("  'How do I reset my password?'  (KB query)")
    print("  'My laptop keeps crashing'     (Create ticket)")
    print("  'john.doe@company.com'         (Provide info)")
    print()


def print_status(state: Dict[str, Any]):
    """Print current form status."""
    print("\n" + "-" * 70)
    print("CURRENT STATUS")
    print("-" * 70)
    
    # Form schema
    form_schema = state.get("form_schema", {})
    if form_schema:
        print(f"Form Type: {form_schema.get('form_title', 'None')}")
    else:
        print("Form Type: None (no form active)")
    
    # Form data
    form_data = state.get("form_data", {})
    if form_data:
        print("\nForm Data:")
        for field_id, value in form_data.items():
            if isinstance(value, dict):
                val = value.get("value", value)
            else:
                val = value
            print(f"  • {field_id}: {val}")
    else:
        print("\nForm Data: (empty)")
    
    # Validation status
    is_valid = state.get("is_form_valid", False)
    missing = state.get("missing_fields", [])
    errors = state.get("validation_errors", {})
    
    print(f"\nValidation: {'✓ Valid' if is_valid else '✗ Incomplete'}")
    if missing:
        print(f"Missing Fields: {', '.join(missing)}")
    if errors:
        print(f"Validation Errors: {len(errors)} error(s)")
        for field, error in errors.items():
            print(f"  • {field}: {error}")
    
    # Submission status
    submission_state = state.get("submission_state", "idle")
    print(f"Submission State: {submission_state}")
    
    print("-" * 70 + "\n")


def create_initial_state(conversation_id: str) -> GlobalState:
    """Create initial state for a new conversation."""
    # Use a simple inline schema to start
    it_support_schema = {
        "form_id": "it_support_request",
        "form_title": "IT Support Request",
        "form_type": "it_support",
        "required_fields": [
            {
                "field_id": "issue_type",
                "label": "Issue Type",
                "type": "select",
                "constraints": {"options": ["hardware", "software", "network", "account", "access", "other"]}
            },
            {
                "field_id": "description",
                "label": "Problem Description",
                "type": "textarea",
                "constraints": {"min_length": 10, "max_length": 2000}
            },
            {
                "field_id": "urgency",
                "label": "Urgency Level",
                "type": "select",
                "constraints": {"options": ["low", "medium", "high", "critical"]}
            }
        ],
        "optional_fields": [
            {
                "field_id": "affected_users",
                "label": "Affected Users",
                "type": "number"
            }
        ]
    }
    
    return {
        "conversation_id": conversation_id,
        "form_schema": it_support_schema,
        "form_data": {},
        "form_values": {},
        "is_form_valid": False,
        "validation_errors": {},
        "missing_fields": ["issue_type", "description", "urgency"],
        "required_field_ids": ["issue_type", "description", "urgency"],
        "optional_field_ids": ["affected_users"],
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
        "merge_audit": [],
        "validation_summary": {},
        "pending_question": None,
        "submission_summary": {},
        "last_command": None,
    }


def process_message(state: GlobalState, user_input: str) -> GlobalState:
    """
    Process a user message through the LangGraph pipeline.
    
    This manually runs through the nodes in sequence to demonstrate
    the full conversational flow.
    """
    # Update state with user message
    state["last_user_message"] = user_input
    state["user_message"] = user_input
    
    # Phase 1: Chat Controller - Classify the message
    state = chat_controller(state)
    
    # Phase 2: Intent Router - Determine routing
    state = intent_router(state)
    
    # Get routing decision
    routing = state.get("routing_decision", "")
    
    # Phase 3: Route to appropriate handler
    if routing == "kb_handler":
        # KB query path
        state = kb_handler(state)
        state = response_generator(state)
    
    elif routing == "field_extractor":
        # Ticket creation path
        state = schema_manager(state)
        state = field_extractor(state)
        state = field_merger(state)
        state = validation_checker(state)
        state = missing_field_inquiry(state)
        state = submission_controller(state)
        state = response_generator(state)
    
    elif routing == "validation_checker":
        # Re-validation path (after edits)
        state = validation_checker(state)
        state = missing_field_inquiry(state)
        state = submission_controller(state)
        state = response_generator(state)
    
    elif routing == "submission_controller":
        # Submission commands
        state = submission_controller(state)
        state = response_generator(state)
    
    else:
        # Default fallback
        state = response_generator(state)
    
    return state


def handle_command(command: str, state: GlobalState) -> tuple[GlobalState, bool]:
    """
    Handle special commands.
    
    Returns:
        (updated_state, should_continue)
    """
    command = command.lower().strip()
    
    if command == "/quit" or command == "/exit":
        print("\nGoodbye! Thanks for using the LangGraph Autofill Form System.\n")
        return state, False
    
    elif command == "/help":
        print_help()
        return state, True
    
    elif command == "/status":
        print_status(state)
        return state, True
    
    elif command == "/reset":
        print("\nConversation reset. Starting fresh...\n")
        conversation_id = f"chat-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        new_state = create_initial_state(conversation_id)
        return new_state, True
    
    elif command == "/submit":
        state["last_user_message"] = "submit"
        state["user_message"] = "submit"
        state["last_command"] = "submit"
        state = submission_controller(state)
        state = response_generator(state)
        print(f"\nAssistant: {state.get('assistant_message', 'Form submitted.')}\n")
        return state, True
    
    elif command == "/cancel":
        state["last_user_message"] = "cancel"
        state["user_message"] = "cancel"
        state["last_command"] = "cancel"
        state = submission_controller(state)
        state = response_generator(state)
        print(f"\nAssistant: {state.get('assistant_message', 'Form cancelled.')}\n")
        return state, True
    
    elif command == "/review":
        state["last_user_message"] = "review"
        state["user_message"] = "review"
        state["last_command"] = "review"
        state = submission_controller(state)
        state = response_generator(state)
        print(f"\nAssistant: {state.get('assistant_message', 'Reviewing form...')}\n")
        return state, True
    
    else:
        print(f"\nUnknown command: {command}")
        print("Type /help for available commands.\n")
        return state, True


def main():
    """Main chat loop."""
    print_banner()
    
    # Initialize conversation
    conversation_id = f"chat-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    state = create_initial_state(conversation_id)
    
    # Show initial greeting
    print("Assistant: Hello! I'm your IT support assistant. I can help you with:")
    print("   • Answering questions from our knowledge base")
    print("   • Creating support tickets for technical issues")
    print("   • Resetting passwords, VPN access, and more")
    print("\n   How can I help you today?\n")
    
    # Main chat loop
    while True:
        try:
            # Get user input
            user_input = input("You: ").strip()
            
            if not user_input:
                continue
            
            # Handle commands
            if user_input.startswith("/"):
                state, should_continue = handle_command(user_input, state)
                if not should_continue:
                    break
                continue
            
            # Process normal message
            state = process_message(state, user_input)
            
            # Display assistant response
            assistant_msg = state.get("assistant_message", "")
            if assistant_msg:
                print(f"\nAssistant: {assistant_msg}\n")
            else:
                print("\nAssistant: (No response generated)\n")
        
        except KeyboardInterrupt:
            print("\n\nInterrupted. Type /quit to exit or continue chatting.\n")
        
        except Exception as e:
            print(f"\nError: {e}")
            print("The conversation will continue. Type /reset to start fresh.\n")


if __name__ == "__main__":
    main()
