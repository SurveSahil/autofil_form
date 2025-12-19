"""
Ticket Preview Node - Show formatted ticket preview

This follows the reference architecture pattern.
"""

from typing import Dict, Any
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


def ticket_preview_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Show ticket preview and ask for confirmation.
    
    This follows the reference architecture:
    - Formats ticket data nicely
    - Shows preview to user
    - Asks for confirmation (submit/edit/cancel)
    
    Args:
        state: Current global state
        
    Returns:
        Updated state with preview shown
    """
    form_values = state.get("form_values", {})
    form_schema = state.get("form_schema", {})
    
    # Extract field values
    def get_field_value(field_id: str) -> str:
        field_data = form_values.get(field_id)
        if isinstance(field_data, dict):
            return field_data.get("value", "Not provided")
        return field_data or "Not provided"
    
    # Build preview
    name = get_field_value("name")
    email = get_field_value("email")
    category = get_field_value("category")
    description = get_field_value("description")
    priority = get_field_value("priority") or "Medium"
    device_id = get_field_value("device_id")
    
    preview = f"""
📋 **Ticket Preview**

**--- User Information ---**
**Name:** {name}
**Email:** {email}

**--- Issue Details ---**
**Category:** {category.title() if category else "Not provided"}
**Priority:** {priority.title()}
**Device:** {device_id if device_id else "Not provided"}
**Description:** {description}

---

Please review the information above.

**Options:**
• Type **"submit"** to create the ticket
• Type **"edit"** to make changes
• Type **"cancel"** to cancel

What would you like to do?
"""
    
    messages = state.get("messages", [])
    messages.append({
        "role": "assistant",
        "content": preview,
        "timestamp": datetime.now().isoformat()
    })
    
    # Use normalize_state to prevent checkpoint resurrection and clear edit state
    from app.state_utils import normalize_state
    return normalize_state(state, {
        "messages": messages,
        "assistant_message": preview,
        "ticket_preview_shown": True,
        "awaiting_confirmation": True,
        "last_question": None,
        "confirmation_action": "",
        "form_values": state.get("form_values", {})
    })

