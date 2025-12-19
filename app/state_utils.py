"""
State normalization utilities for LangGraph nodes.

LangGraph merges state rather than replacing it. Any key not returned
is silently restored from the checkpoint. This module ensures all nodes
return complete state to prevent "ghost state" resurrection.
"""

from typing import Dict, Any

# Canonical list of all state keys that nodes may mutate
STATE_KEYS = [
    "messages",
    "assistant_message",
    "form_values",
    "last_question",
    "current_extra_field_index",
    "ticket_collection_complete",
    "ticket_preview_shown",
    "awaiting_confirmation",
    "confirmation_action",
    "awaiting_ticket_confirmation",
    "conversation_mode",
    "ticket_filing_requested",
    "safety_command",
    "missing_required_fields",
    "current_agent",
]


def normalize_state(prev_state: Dict[str, Any], updates: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalize state updates to prevent checkpoint resurrection.
    
    Args:
        prev_state: The previous state (input to the node)
        updates: The state updates to apply
        
    Returns:
        Complete state dict with all STATE_KEYS explicitly set
    """
    result = {}
    for key in STATE_KEYS:
        if key in updates:
            result[key] = updates[key]
        else:
            # Preserve existing value to prevent checkpoint restoration
            result[key] = prev_state.get(key)
    return result
