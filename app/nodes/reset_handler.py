"""
Reset Handler Node - Reset form state for new ticket
"""

from typing import Dict, Any
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


def reset_handler(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle reset command - clear form and start fresh.
    
    Args:
        state: Current global state
        
    Returns:
        Updated state with reset confirmation
    """
    messages = state.get("messages", [])
    messages.append({
        "role": "assistant",
        "content": "Starting fresh! How can I help you today?",
        "timestamp": datetime.now().isoformat()
    })
    
    return {
        "messages": messages,
        "assistant_message": "Starting fresh! How can I help you today?",
        "form_values": {},
        "ticket_preview_shown": False,
        "awaiting_confirmation": False,
        "awaiting_ticket_confirmation": False,
        "last_question": None,
        "current_extra_field_index": 0,
        "ticket_collection_complete": False,
        "conversation_mode": True,
        "ticket_filing_requested": False,
        "confirmation_action": None
    }

