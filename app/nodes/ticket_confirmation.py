"""
Ticket Confirmation Node - Handle submit/edit/cancel

This follows the reference architecture pattern.
"""

from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)


def ticket_confirmation_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle user's confirmation response (submit/edit/cancel).
    
    This follows the reference architecture:
    - Detects user's choice (submit/edit/cancel)
    - Routes accordingly
    
    Args:
        state: Current global state
        
    Returns:
        Updated state with confirmation action
    """
    messages = state.get("messages", [])
    last_user_message = messages[-1].get("content", "").lower().strip() if messages else ""
    
    updated_state = state.copy()
    
    if any(word in last_user_message for word in ["submit", "yes", "confirm", "ok", "proceed", "create"]):
        response_msg = "Creating your ticket..."
        updated_state["confirmation_action"] = "submit"
        updated_state["awaiting_confirmation"] = False
        logger.info("[TicketConfirmation] User confirmed submission")
        
    elif any(word in last_user_message for word in ["edit", "change", "modify", "update"]):
        response_msg = "What would you like to change?\n\n• Type 'priority' to change priority level\n• Type 'category' to change category\n• Type 'description' to update description\n• Type 'name' to change name\n• Type 'email' to change email\n• Type 'cancel' to go back to preview"
        # Use normalize_state to prevent checkpoint resurrection
        from app.state_utils import normalize_state
        updated_state = normalize_state(state, {
            "confirmation_action": "edit",
            "awaiting_confirmation": False,
            "last_question": "edit_field_selection",
            "ticket_preview_shown": False,
            "ticket_collection_complete": False
        })
        logger.info("[TicketConfirmation] User wants to edit")
        
    elif any(word in last_user_message for word in ["cancel", "no", "nevermind", "back", "stop"]):
        response_msg = "Ticket cancelled. How else can I help you?"
        updated_state["confirmation_action"] = "cancel"
        updated_state["ticket_preview_shown"] = False
        updated_state["awaiting_confirmation"] = False
        updated_state["last_question"] = None
        updated_state["current_extra_field_index"] = 0
        # Reset form values
        updated_state["form_values"] = {}
        logger.info("[TicketConfirmation] User cancelled")
        
    else:
        response_msg = "Please respond with: **submit**, **edit**, or **cancel**"
        updated_state["confirmation_action"] = ""
        updated_state["awaiting_confirmation"] = True
        logger.info("[TicketConfirmation] Unclear response")
    
    # Add response to messages
    messages = updated_state.get("messages", [])
    messages.append({
        "role": "assistant",
        "content": response_msg,
        "timestamp": __import__("datetime").datetime.now().isoformat()
    })
    updated_state["messages"] = messages
    updated_state["assistant_message"] = response_msg
    
    return updated_state

