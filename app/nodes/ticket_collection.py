"""
Ticket Collection Node - Delegates to TicketAgent

This node follows the reference architecture pattern:
- Delegates all logic to TicketAgent
- Returns agent's response with form updates
"""

from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)


def ticket_collection_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Ticket collection node - delegates to TicketAgent for ticket management.
    
    This follows the reference architecture:
    - Delegates all processing to TicketAgent
    - Returns agent's response with form updates
    
    Args:
        state: Current global state
        
    Returns:
        Updated state from TicketAgent
    """
    # Delegate to TicketAgent
    from app.agents import get_ticket_agent
    agent = get_ticket_agent()
    result = agent.process_ticket_collection(state)
    
    # Update messages with assistant response
    messages = state.get("messages", [])
    if "assistant_message" in result:
        messages = messages.copy()
        messages.append({
            "role": "assistant",
            "content": result["assistant_message"],
            "timestamp": __import__("datetime").datetime.now().isoformat()
        })
    
    # Normalize state to prevent checkpoint resurrection
    from app.state_utils import normalize_state
    updates = result.copy()
    updates["messages"] = messages
    
    return normalize_state(state, updates)

