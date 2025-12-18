"""
Conversational Controller Node (Phase C: Thin Preprocessor)

Responsibility: Entry point for all user messages. Minimal preprocessing only.

PHASE C TRANSFORMATION:
This node is now a THIN PREPROCESSOR. It does NOT classify message intent.
- Appends user message to conversation history
- Handles exit/reset safety commands (deterministic safety)
- Passes everything else through for LLM processing

The LLM (via response_generator) decides what the message means and how to respond.
Deterministic code only enforces safety and correctness constraints.
"""

from typing import Dict, Any
import re
from datetime import datetime


# Only keep SAFETY commands that require deterministic handling
# These bypass LLM processing entirely for predictable behavior
SAFETY_COMMANDS = {
    'exit': ['exit', 'quit', 'bye', 'goodbye'],
    'reset': ['reset', 'start over', 'clear', 'new ticket', 'begin again'],
}


def _detect_safety_command(message: str) -> str:
    """
    Detect safety commands that bypass normal LLM flow.
    
    These are EXPLICIT user commands that require deterministic handling:
    - exit: User wants to end the session
    - reset: User wants to start a new ticket/clear form
    
    All other intent classification is delegated to the LLM.
    
    Args:
        message: User message text
        
    Returns:
        'exit', 'reset', or '' (empty string for normal flow)
    """
    message_lower = message.lower().strip()
    
    # Check for exit commands
    for cmd in SAFETY_COMMANDS['exit']:
        if message_lower == cmd or message_lower.startswith(cmd + ' '):
            return 'exit'
    
    # Check for reset commands
    for cmd in SAFETY_COMMANDS['reset']:
        if cmd in message_lower:
            return 'reset'
    
    return ''


def chat_controller(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Thin preprocessing entry point for user messages.
    
    PHASE C: LLM-DRIVEN CONVERSATION
    This node is deliberately minimal. Its only responsibilities:
    1. Append user message to conversation history
    2. Detect safety commands (exit, reset) for deterministic handling
    3. Pass through to downstream nodes
    
    The LLM (response_generator) is the conversational authority.
    This node does NOT:
    - Classify message intent (LLM does this)
    - Determine if it's a question vs information (LLM decides)
    - Pattern match for topic changes (LLM understands context)
    
    Safety Invariants Preserved:
    - Exit commands terminate cleanly
    - Reset commands clear form state predictably
    
    Args:
        state: Current global state
        
    Returns:
        Updated global state with:
        - User message appended to history
        - safety_command set if detected (for deterministic routing)
    """
    user_message = state.get('last_user_message')
    
    if not user_message:
        # No new message to process
        return state
    
    # Handle empty/whitespace-only messages
    if not user_message.strip():
        updated_state = state.copy()
        updated_state['assistant_message'] = "I didn't receive any input. How can I help you?"
        return updated_state
    
    # 1. Append message to conversation history
    messages = state.get('messages', [])
    message_entry = {
        'role': 'user',
        'content': user_message,
        'timestamp': datetime.now().isoformat(),
        'message_id': len(messages),
    }
    messages.append(message_entry)
    
    # 2. Detect safety commands (deterministic, bypass LLM)
    safety_command = _detect_safety_command(user_message)
    
    # 3. Build minimal updated state
    updated_state = state.copy()
    updated_state['messages'] = messages
    
    if safety_command:
        updated_state['safety_command'] = safety_command
    else:
        # Clear any previous safety command
        updated_state['safety_command'] = ''
    
    # PHASE C: No message_classification - LLM handles all intent understanding
    # Legacy compatibility: provide empty classification for downstream nodes
    # that may still check for it during transition
    updated_state['message_classification'] = {
        'is_question': False,
        'is_command': False,
        'is_topic_change': False,
        'is_affirmation': False,
        'is_negation': False,
        'is_information': True,  # Default: treat as information for extraction
        'is_form_event': False,
    }
    
    return updated_state
