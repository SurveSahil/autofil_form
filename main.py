"""
Main entry point for LangGraph Autofill Form System

Terminal Chat Interface - UI-agnostic conversational system.
Maintains persistent state across multi-turn conversations.
"""

import sys
import io
from datetime import datetime
from typing import Dict, Any

# Load environment variables from .env file
from dotenv import load_dotenv
load_dotenv()  # This loads OPENAI_API_KEY from .env

# Set UTF-8 encoding for Windows terminal
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

from app.graph import get_graph
from app.state import GlobalState
from langgraph.checkpoint.memory import MemorySaver
import uuid


def generate_session_id() -> str:
    """Generate a unique session/thread ID for the conversation."""
    return f"session-{datetime.now().strftime('%Y%m%d-%H%M%S')}"


def create_initial_state(session_id: str) -> GlobalState:
    """
    Create initial state for a new conversation session.
    
    This establishes the baseline state that LangGraph will manage.
    """
    # Use the canonical schema from ticket_schema module
    from app.ticket_schema import build_form_schema
    it_support_schema = build_form_schema()
    
    return {
        "conversation_id": session_id,
        "messages": [],  # Conversation history
        "form_schema": it_support_schema,
        "form_data": {},
        "form_values": {},
        "is_form_valid": False,
        "validation_errors": {},
        "missing_fields": ["name", "email", "category", "description", "priority"],
        "missing_required_fields": ["name", "email", "category", "description", "priority"],  # Updated with name/email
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
        "pending_escalation_confirmation": False,  # NEW: Waiting for KB resolution confirmation
        "escalation_confirmed": False,  # NEW: User confirmed escalation needed
        "resolution_confirmed": False,  # NEW: User confirmed KB resolved issue
        "escalation_attempts": 0,  # NEW: Track KB resolution attempts
        "conversation_mode": True,  # NEW: Start in conversation mode (chatbot agent)
        "ticket_filing_requested": False,  # NEW: User hasn't requested ticket yet
        "last_question": None,  # Track what question was just asked
        "awaiting_confirmation": False,  # Track if waiting for confirmation (preview shown)
        "awaiting_ticket_confirmation": False,  # Track if waiting for ticket creation confirmation
        "confirmation_action": None,  # Track confirmation action
        "ticket_collection_complete": False,  # Flag when all ticket fields collected
        "current_extra_field_index": 0,  # Which extra field we're currently asking about
        "current_agent": "chatbot",  # "chatbot" or "ticket" - tracks which agent is active
        "ticket_preview_shown": False,  # Track if preview was shown
        "safety_command": "",  # Track safety commands like exit/reset
        "merge_audit": [],
        "validation_summary": {},
        "pending_question": None,
        "inquiry_history": {},  # Add inquiry_history
        "submission_summary": {},
        "last_command": None,
    }


def invoke_graph(state: GlobalState, user_input: str) -> GlobalState:
    """
    Invoke the LangGraph with user input.
    
    This is the ONLY way to interact with the system.
    All routing, extraction, validation, and response generation
    happens inside the graph.
    
    Args:
        state: Current conversation state
        user_input: User's message or command
        
    Returns:
        Updated state after graph execution
    """
    # Update state with user input
    state["last_user_message"] = user_input
    state["user_message"] = user_input
    
    # Get graph instance (already compiled with MemorySaver)
    app = get_graph()
    
    # Use thread_id for conversation tracking
    thread_id = state.get("conversation_id", "default-thread")
    config = {"configurable": {"thread_id": thread_id}}
    
    # Stream graph execution (like reference)
    final_state = state
    try:
        # First turn: include initial state
        if not state.get("messages"):
            input_message = state.copy()
        else:
            input_message = {"last_user_message": user_input, "user_message": user_input}
        
        # Stream through graph
        for event in app.stream(input_message, config=config):
            for node_name, state_update in event.items():
                if state_update:
                    final_state = {**final_state, **state_update}
        
        return final_state
    except Exception as e:
        print(f"Error in graph execution: {e}")
        import traceback
        traceback.print_exc()
        return state


def print_welcome():
    """Print welcome message."""
    print("\n" + "=" * 70)
    print(" " * 15 + "LangGraph Autofill Form System")
    print(" " * 22 + "Terminal Chat Interface")
    print("=" * 70)
    print("\nWelcome! I'm your IT support assistant.")
    print("I can help you with questions and creating support tickets.")
    print("\nCommands: 'exit' or 'quit' to end session, 'reset' to start fresh")
    print("=" * 70 + "\n")


def print_system_response(message: str, state: GlobalState = None):
    """Print system response to terminal with optional form state display."""
    if message:
        print(f"\nBot: {message}\n")
    
    # Show form filling progress if form is being filled
    if state:
        form_values = state.get("form_values", {})
        missing_fields = state.get("missing_required_fields", [])
        
        if form_values or missing_fields:
            print("=" * 70)
            print("Form Status:")
            print("=" * 70)
            
            # Show filled fields
            filled_fields = []
            for field_id, value in form_values.items():
                if isinstance(value, dict):
                    value = value.get("value", "")
                if value:
                    # Get field label from schema
                    schema = state.get("form_schema", {})
                    all_fields = schema.get("required_fields", []) + schema.get("optional_fields", [])
                    label = next((f.get("label", field_id) for f in all_fields if f.get("field_id") == field_id), field_id)
                    filled_fields.append(f"  [FILLED] {label}: {value}")
            
            if filled_fields:
                print("\nFilled Fields:")
                for field in filled_fields:
                    print(field)
            
            # Show missing fields
            if missing_fields:
                print("\nMissing Required Fields:")
                schema = state.get("form_schema", {})
                required_fields = schema.get("required_fields", [])
                for field_id in missing_fields:
                    label = next((f.get("label", field_id) for f in required_fields if f.get("field_id") == field_id), field_id)
                    print(f"  [MISSING] {label}")
            
            print("=" * 70 + "\n")


def handle_special_command(command: str, state: GlobalState) -> tuple[GlobalState, bool]:
    """
    Handle special terminal commands.
    
    Args:
        command: User's input command
        state: Current state
        
    Returns:
        (updated_state, should_continue)
    """
    cmd = command.strip().lower()
    
    if cmd in ['exit', 'quit']:
        print("\nEnding session. Goodbye!\n")
        return state, False
    
    elif cmd == 'reset':
        print("\nStarting new session...\n")
        new_session_id = generate_session_id()
        new_state = create_initial_state(new_session_id)
        return new_state, True
    
    # Not a special command, treat as normal input
    return state, True


def run_chat_loop():
    """
    Main terminal chat loop.
    
    Maintains persistent conversation state across all turns.
    """
    # Generate session ID for entire terminal session
    session_id = generate_session_id()
    
    # Initialize state once
    state = create_initial_state(session_id)
    
    print_welcome()
    
    # Continuous input loop
    while True:
        try:
            # Get user input
            user_input = input("> ").strip()
            
            # Skip empty input
            if not user_input:
                continue
            
            # Check for special commands
            state, should_continue = handle_special_command(user_input, state)
            if not should_continue:
                break
            
            # If command was handled (like reset), continue to next iteration
            if user_input.lower() in ['reset']:
                continue
            
            # Invoke LangGraph with user input
            state = invoke_graph(state, user_input)
            
            # Extract and display system response
            # Check messages for assistant response (like reference)
            messages = state.get("messages", [])
            response = state.get("assistant_message", "")
            
            # If no assistant_message, check last message
            if not response and messages:
                last_msg = messages[-1]
                if isinstance(last_msg, dict) and last_msg.get("role") == "assistant":
                    content = last_msg.get("content", "")
                    # Don't print agent handoff signals
                    if "HANDOFF_TO_TICKET_AGENT" not in content and "handoff_to_ticket" not in content.lower():
                        response = content
            
            if response:
                print_system_response(response, state)
            
        except KeyboardInterrupt:
            print("\n\nInterrupted. Type 'exit' to end session or continue chatting.\n")
            continue
            
        except Exception as e:
            print(f"\nError: {e}")
            print("Conversation continues. Type 'reset' to start fresh.\n")
            continue


def main():
    """
    Entry point for terminal chat interface.
    
    This is a thin adapter layer that:
    1. Manages terminal I/O
    2. Maintains session state
    3. Invokes LangGraph
    4. Displays responses
    
    All business logic lives in the graph nodes.
    """
    run_chat_loop()


if __name__ == "__main__":
    main()
