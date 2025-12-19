"""
Submit Ticket Node - Create the final ticket

This follows the reference architecture pattern.
"""

from typing import Dict, Any
from datetime import datetime
import uuid
import logging

logger = logging.getLogger(__name__)


def submit_ticket_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Create the ticket with all collected information.
    
    This follows the reference architecture:
    - Generates ticket ID
    - Creates final ticket
    - Shows success message
    - Resets state for new ticket
    
    Args:
        state: Current global state
        
    Returns:
        Updated state with ticket created
    """
    form_values = state.get("form_values", {})
    
    # Extract field values
    def get_field_value(field_id: str) -> str:
        field_data = form_values.get(field_id)
        if isinstance(field_data, dict):
            return field_data.get("value", "")
        return field_data or ""
    
    # Generate ticket ID and timestamp
    ticket_id = f"TKT-{uuid.uuid4().hex[:8].upper()}"
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Build ticket data
    ticket_data = {
        "ticket_id": ticket_id,
        "created_at": created_at,
        "name": get_field_value("name"),
        "email": get_field_value("email"),
        "category": get_field_value("category"),
        "description": get_field_value("description"),
        "priority": get_field_value("priority") or "medium",
        "device_id": get_field_value("device_id"),
        "phone": get_field_value("phone"),
        "location": get_field_value("location")
    }
    
    # In production: Save to database, send notifications, etc.
    logger.info(f"[SubmitTicket] Ticket Created: {ticket_id}")
    print(f"\n[SYSTEM] Ticket Created: {ticket_data}\n")
    
    email = get_field_value("email")
    success_message = f"""✅ **Ticket Created Successfully!**

**Ticket ID:** {ticket_id}
**Created:** {created_at}

Your ticket has been submitted and assigned to the IT Support team.
You will receive updates at {email if email else 'your registered email'}.

Is there anything else I can help you with?"""
    
    messages = state.get("messages", [])
    messages.append({
        "role": "assistant",
        "content": success_message,
        "timestamp": datetime.now().isoformat()
    })
    
    return {
        "messages": messages,
        "assistant_message": success_message,
        "ticket_id": ticket_id,
        "ticket_preview_shown": False,
        "awaiting_confirmation": False,
        "last_question": None,
        "current_extra_field_index": 0,
        "ticket_collection_complete": False,
        "form_values": {},  # Reset form for new ticket
        "submission_state": "submitted"
    }

