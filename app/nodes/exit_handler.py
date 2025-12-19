"""
Exit Handler Node - Clean session termination
"""

from typing import Dict, Any
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


def exit_handler(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle exit command - clean session termination.
    
    Args:
        state: Current global state
        
    Returns:
        Updated state with exit message
    """
    messages = state.get("messages", [])
    messages.append({
        "role": "assistant",
        "content": "Thank you for using IT Support. Goodbye!",
        "timestamp": datetime.now().isoformat()
    })
    
    return {
        "messages": messages,
        "assistant_message": "Thank you for using IT Support. Goodbye!",
        "session_status": "terminated"
    }

