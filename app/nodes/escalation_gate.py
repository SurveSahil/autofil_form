"""
Escalation Gate Node - KB Resolution Confirmation

Responsibility: Determines if KB response resolved user's issue and handles escalation.

STATE-OF-THE-ART WORKFLOW:
1. After KB provides answer, ask "Did this help?"
2. If user confirms resolution -> End conversation gracefully
3. If user confirms escalation needed -> Route to ticket creation
4. Track resolution attempts to prevent loops

This implements the "Resolve First, File Later" pattern.
"""

from typing import Dict, Any, Optional
from datetime import datetime
import re
import logging

logger = logging.getLogger(__name__)


# ============================================================================
# ESCALATION CONFIRMATION DETECTION
# ============================================================================

def _detect_resolution_response(message: str) -> bool:
    """
    Detect if user confirms KB resolved their issue.
    
    Args:
        message: User message
        
    Returns:
        True if user confirms resolution
    """
    message_lower = message.lower().strip()
    
    resolution_patterns = [
        r'^(yes|yeah|yep|yup|sure|ok|okay)$',
        r'\b(thanks|thank\s+you|that\s+helped|that\s+worked|perfect|great|awesome)\b',
        r'\b(resolved|fixed|solved|got\s+it|understood)\b',
    ]
    
    for pattern in resolution_patterns:
        if re.search(pattern, message_lower):
            return True
    
    return False


def _detect_escalation_response(message: str) -> bool:
    """
    Detect if user confirms escalation is needed.
    
    Args:
        message: User message
        
    Returns:
        True if user confirms escalation needed
    """
    message_lower = message.lower().strip()
    
    escalation_patterns = [
        r'^(no|nope|nah|not\s+really)$',
        r'\b(didn\'t\s+help|doesn\'t\s+help|still\s+not|still\s+having|still\s+broken)\b',
        r'\b(not\s+resolved|didn\'t\s+work|doesn\'t\s+work|need\s+more\s+help)\b',
        r'\b(create\s+ticket|file\s+ticket|submit\s+ticket|need\s+ticket)\b',
    ]
    
    for pattern in escalation_patterns:
        if re.search(pattern, message_lower):
            return True
    
    return False


# ============================================================================
# MAIN ESCALATION GATE FUNCTION
# ============================================================================

def escalation_gate(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Escalation gate after KB response - confirms if issue is resolved.
    
    STATE-OF-THE-ART PATTERN:
    This node implements the "Resolve First, File Later" workflow:
    
    1. KB provides answer
    2. System asks "Did this help?"
    3. User responds:
       - "Yes" -> Mark as resolved, end conversation
       - "No" -> Mark escalation needed, route to ticket creation
       - Unclear -> Ask for clarification
    
    READS:
    - kb_results: KB answer provided
    - last_user_message: User's response to "Did this help?"
    - pending_escalation_confirmation: Whether we're waiting for confirmation
    
    UPDATES STATE WITH:
    - escalation_confirmed: True if user confirmed escalation needed
    - resolution_confirmed: True if user confirmed KB resolved issue
    - pending_escalation_confirmation: False (confirmation received)
    - escalation_attempts: Track number of KB attempts
    
    Args:
        state: Current global state
        
    Returns:
        Updated state with escalation/resolution confirmation
    """
    last_user_message = state.get("last_user_message", "")
    kb_results = state.get("kb_results", {})
    pending_escalation_confirmation = state.get("pending_escalation_confirmation", False)
    escalation_attempts = state.get("escalation_attempts", 0)
    
    updated_state = state.copy()
    
    # If we're waiting for escalation confirmation
    if pending_escalation_confirmation:
        # Check user's response
        if _detect_resolution_response(last_user_message):
            # User confirmed KB resolved their issue
            updated_state["resolution_confirmed"] = True
            updated_state["escalation_confirmed"] = False
            updated_state["pending_escalation_confirmation"] = False
            updated_state["kb_resolved"] = True
            logger.info("User confirmed KB resolved their issue")
            
        elif _detect_escalation_response(last_user_message):
            # User confirmed escalation needed
            updated_state["escalation_confirmed"] = True
            updated_state["resolution_confirmed"] = False
            updated_state["pending_escalation_confirmation"] = False
            updated_state["kb_resolved"] = False
            updated_state["escalation_attempts"] = escalation_attempts + 1
            logger.info("User confirmed escalation needed - routing to ticket creation")
            
        else:
            # Unclear response - ask for clarification
            updated_state["pending_escalation_confirmation"] = True  # Keep waiting
            logger.info("Unclear escalation confirmation response - asking for clarification")
    
    else:
        # Not in escalation confirmation context - this node shouldn't be called
        # But handle gracefully
        updated_state["pending_escalation_confirmation"] = False
    
    return updated_state

