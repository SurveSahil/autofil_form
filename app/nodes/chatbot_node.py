"""
Chatbot Node - Delegates to ChatbotAgent

This node follows the reference architecture pattern:
- Delegates all logic to ChatbotAgent
- Only handles routing decisions (skip if in ticket mode)
"""

from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)


def chatbot_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Chatbot node - delegates to ChatbotAgent for troubleshooting.
    
    This follows the reference architecture:
    - Skips if in ticket collection mode (last_question is set)
    - Delegates all processing to ChatbotAgent
    - Returns agent's response
    
    Args:
        state: Current global state
        
    Returns:
        Updated state from ChatbotAgent
    """
    # Skip if in ticket mode (ticket questions being asked)
    last_question = state.get("last_question")
    awaiting_confirmation = state.get("awaiting_confirmation", False)
    
    # Get all possible ticket question fields
    from app.ticket_schema import REQUIRED_FIELDS, OPTIONAL_FIELDS
    ticket_questions = [f["field_id"] for f in REQUIRED_FIELDS + OPTIONAL_FIELDS]
    
    # If we're asking ticket questions, in edit mode, or awaiting confirmation, skip chatbot
    if last_question in ticket_questions or last_question == "edit_field_selection" or awaiting_confirmation:
        return {}
    
    # Delegate to ChatbotAgent
    from app.agents import get_chatbot_agent
    agent = get_chatbot_agent()
    result = agent.process(state)
    
    # Update messages with assistant response
    updated_state = state.copy()
    if "assistant_message" in result:
        messages = state.get("messages", [])
        messages.append({
            "role": "assistant",
            "content": result["assistant_message"],
            "timestamp": __import__("datetime").datetime.now().isoformat()
        })
        updated_state["messages"] = messages
    
    # Update state with agent results
    updated_state.update(result)
    
    return updated_state

