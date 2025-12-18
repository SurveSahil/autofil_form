"""
Intent Router Node - DETERMINISTIC Task-Driven Routing

This node enforces HARD intent classification and deterministic transitions.
It is NOT conversational - it routes based on explicit rules.

CRITICAL BEHAVIOR:
1. "File ticket" / "submit" intent IMMEDIATELY triggers submission
2. Questions MUST go to KB handler (no LLM hallucination)
3. Information provision goes to extraction
4. Form complete = automatic submission prompt

NO CHATTY BEHAVIOR. NO EXPLORATION. TASK COMPLETION ONLY.
"""

from typing import Dict, Any, Optional, Tuple
from datetime import datetime
import os
import re
import logging

logger = logging.getLogger(__name__)


# Intent type constants
INTENT_QUESTION = "question"           # User asking for help/information
INTENT_PROBLEM_STATEMENT = "problem_statement"  # User describing a problem (needs KB troubleshooting first)
INTENT_TICKET_INFO = "ticket_info"     # User providing ticket information
INTENT_FILE_TICKET = "file_ticket"     # User explicitly wants to submit NOW
INTENT_GREETING = "greeting"           # Simple greeting
INTENT_CORRECTION = "correction"       # User correcting previous info
INTENT_CONFIRMATION = "confirmation"   # User confirming something
INTENT_ESCALATION_CONFIRMED = "escalation_confirmed"  # User confirmed issue not resolved, needs ticket
INTENT_RESOLUTION_CONFIRMED = "resolution_confirmed"  # User confirmed KB resolved their issue

# Routing decision constants
ROUTE_KB_HANDLER = "kb_handler"
ROUTE_FIELD_EXTRACTOR = "field_extractor"
ROUTE_SUBMIT_TICKET = "submit_ticket"  # Force submission
ROUTE_RESPONSE_ONLY = "response_only"
ROUTE_EXIT = "exit"
ROUTE_RESET = "reset"


# ============================================================================
# HARD INTENT PATTERNS - Deterministic, not LLM-based
# ============================================================================

# Explicit "file ticket" patterns - these ALWAYS trigger submission
FILE_TICKET_PATTERNS = [
    r'\b(file|submit|create|open)\s*(the|a|my)?\s*(ticket|request|issue)\b',
    r'\bjust\s*(file|submit|create)\s*(it|the ticket|now)?\b',
    r'\b(go ahead|proceed)\s*(and)?\s*(submit|file|create)\b',
    r'\bsubmit\s*(it|now|please)?\b',
    r'\bthat\'?s?\s*(all|it|everything)\b.*\b(file|submit|create)\b',
    r'\bfile\s*it\b',
    r'\bsubmit\s*ticket\b',
    r'\bready\s*to\s*submit\b',
    r'\bplease\s*(file|submit|create)\b',
    r'\byes,?\s*(file|submit|create)\b',
    r'\byes\b.*\bticket\b',
]

# Confirmation patterns - "yes" when form is ready
CONFIRMATION_PATTERNS = [
    r'^ye+s+$',  # yes, yess, yesss, yeees, etc.
    r'^y+$',     # y, yy, yyy
    r'^ok+a+y+$', # okay, okkay
    r'^sure+$',  # sure
    r'^(go|do)\s*it$',  # go it, do it
]

# Question patterns - MUST go to KB
QUESTION_PATTERNS = [
    r'^(how|what|where|when|why|who|can|could|would|is|are|do|does)\s',
    r'\?$',
    r'\bhow\s+(do|can|to)\b',
    r'\bwhat\s+(is|are|does)\b',
    r'\bcan\s+you\s+(help|tell|explain)\b',
]

# Greeting patterns - minimal response
GREETING_PATTERNS = [
    r'^(hi|hello|hey|good\s*(morning|afternoon|evening))[\s\!\.\,]*$',
    r'^(thanks|thank\s*you)[\s\!\.\,]*$',
]

# Correction patterns - user fixing previous info
CORRECTION_PATTERNS = [
    r'\b(actually|no|wait|correction|change|update)\b.*\b(it\'?s?|is|should\s*be)\b',
    r'\bi\s*meant\b',
    r'\bsorry,?\s*(it\'?s?|that\'?s?)\b',
]

# Problem statement patterns - user describing an issue (should try KB troubleshooting first)
PROBLEM_STATEMENT_PATTERNS = [
    r'\b(not\s+working|broken|not\s+functioning|not\s+responding|down|error|issue|problem|failing|crash|freeze)',
    r'\b(cannot|cant|can\'t|unable\s+to|wont|won\'t)\s+(connect|access|open|use|log|start|run)',
    r'\b(laptop|computer|printer|email|wifi|network|internet|software|application)\s+(not|isn\'t|is\s+not)',
    r'\b(slow|freezing|crashing|hanging|stuck|unresponsive)',
    r'\b(accidentally|dropped|spilled|damaged|broken)',
    r'\b(need\s+help|having\s+trouble|having\s+issues|having\s+problems)',
]


def _detect_file_ticket_intent(message: str) -> bool:
    """
    Detect EXPLICIT intent to file/submit a ticket.
    
    This is a HARD check - if any pattern matches, we MUST submit.
    No LLM override. No "let me ask one more question".
    
    Args:
        message: User message
        
    Returns:
        True if user explicitly wants to submit
    """
    message_lower = message.lower().strip()
    
    for pattern in FILE_TICKET_PATTERNS:
        if re.search(pattern, message_lower):
            logger.info(f"FILE_TICKET intent detected: '{message}'")
            return True
    
    return False


def _detect_question_intent(message: str) -> bool:
    """
    Detect if user is asking a question (needs KB lookup).
    
    Args:
        message: User message
        
    Returns:
        True if this is a question
    """
    message_lower = message.lower().strip()
    
    for pattern in QUESTION_PATTERNS:
        if re.search(pattern, message_lower):
            return True
    
    return False


def _detect_greeting(message: str) -> bool:
    """Detect simple greetings."""
    message_lower = message.lower().strip()
    
    for pattern in GREETING_PATTERNS:
        if re.search(pattern, message_lower):
            return True
    
    return False


def _detect_correction(message: str) -> bool:
    """Detect user correcting previous information."""
    message_lower = message.lower().strip()
    
    for pattern in CORRECTION_PATTERNS:
        if re.search(pattern, message_lower):
            return True
    
    return False


def _detect_confirmation(message: str) -> bool:
    """Detect simple confirmation like 'yes', 'yess', 'ok'."""
    message_lower = message.lower().strip()
    
    for pattern in CONFIRMATION_PATTERNS:
        if re.search(pattern, message_lower):
            return True
    
    return False


def _detect_problem_statement(message: str) -> bool:
    """
    Detect if user is describing a problem (needs KB troubleshooting first).
    
    Problem statements are different from questions:
    - Questions: "How do I reset my password?"
    - Problem statements: "My laptop is not working"
    
    Problem statements should route to KB first to attempt resolution,
    then escalate to ticket creation if unresolved.
    
    Args:
        message: User message
        
    Returns:
        True if this appears to be a problem statement
    """
    message_lower = message.lower().strip()
    
    # Exclude if it's clearly a question (those go to KB as questions)
    if _detect_question_intent(message):
        return False
    
    # Check for problem indicators
    for pattern in PROBLEM_STATEMENT_PATTERNS:
        if re.search(pattern, message_lower):
            logger.info(f"PROBLEM_STATEMENT intent detected: '{message}'")
            return True
    
    return False


def _detect_escalation_confirmation(message: str, context: Dict[str, Any]) -> bool:
    """
    Detect if user is confirming escalation after KB response.
    
    This happens when:
    - KB provided an answer
    - System asked "Did this help?"
    - User says "no", "didn't help", "still not working", etc.
    
    Args:
        message: User message
        context: Current state context
        
    Returns:
        True if user is confirming escalation needed
    """
    message_lower = message.lower().strip()
    
    # Check if we're in escalation confirmation context
    kb_resolved = context.get("kb_resolved", False)
    pending_escalation_confirmation = context.get("pending_escalation_confirmation", False)
    
    if not pending_escalation_confirmation:
        return False
    
    # Negative responses to "Did this help?"
    escalation_patterns = [
        r'\b(no|nope|nah|not\s+really|didn\'t\s+help|doesn\'t\s+help|still\s+not|still\s+having)',
        r'\b(not\s+resolved|didn\'t\s+work|doesn\'t\s+work|still\s+broken|still\s+not\s+working)',
        r'\b(need\s+more\s+help|need\s+ticket|create\s+ticket|file\s+ticket|submit\s+ticket)',
    ]
    
    for pattern in escalation_patterns:
        if re.search(pattern, message_lower):
            return True
    
    return False


def _detect_resolution_confirmation(message: str, context: Dict[str, Any]) -> bool:
    """
    Detect if user is confirming KB resolved their issue.
    
    This happens when:
    - KB provided an answer
    - System asked "Did this help?"
    - User says "yes", "thanks", "that worked", etc.
    
    Args:
        message: User message
        context: Current state context
        
    Returns:
        True if user is confirming resolution
    """
    message_lower = message.lower().strip()
    
    # Check if we're in escalation confirmation context
    pending_escalation_confirmation = context.get("pending_escalation_confirmation", False)
    
    if not pending_escalation_confirmation:
        return False
    
    # Positive responses to "Did this help?"
    resolution_patterns = [
        r'\b(yes|yeah|yep|yup|sure|ok|okay|thanks|thank\s+you|that\s+helped|that\s+worked)',
        r'\b(perfect|great|awesome|exactly|got\s+it|understood|resolved|fixed)',
    ]
    
    for pattern in resolution_patterns:
        if re.search(pattern, message_lower):
            return True
    
    return False


def _classify_intent_deterministic(
    message: str, 
    form_values: Dict[str, Any], 
    is_form_complete: bool,
    context: Optional[Dict[str, Any]] = None
) -> str:
    """
    DETERMINISTIC intent classification - no LLM involved.
    
    Priority order:
    1. Escalation/resolution confirmation (after KB response)
    2. Confirmation when form is ready (treat as file ticket)
    3. File ticket intent (HIGHEST - immediately submit)
    4. Problem statement (route to KB troubleshooting first)
    5. Question intent (route to KB)
    6. Correction intent (re-extract with correction flag)
    7. Greeting (minimal response)
    8. Default: ticket info (extract fields)
    
    Args:
        message: User message
        form_values: Current form state
        is_form_complete: Whether all required fields are filled
        context: Additional context (for escalation confirmation detection)
        
    Returns:
        Intent constant
    """
    context = context or {}
    
    # 1. HIGHEST PRIORITY: Escalation/resolution confirmation after KB response
    if _detect_escalation_confirmation(message, context):
        return INTENT_ESCALATION_CONFIRMED
    if _detect_resolution_confirmation(message, context):
        return INTENT_RESOLUTION_CONFIRMED
    
    # 2. CONTEXT-AWARE: If form is complete and user says "yes", treat as confirmation to submit
    if is_form_complete and _detect_confirmation(message):
        return INTENT_FILE_TICKET
    
    # 3. HIGH PRIORITY: Explicit file ticket request
    if _detect_file_ticket_intent(message):
        return INTENT_FILE_TICKET
    
    # 4. Problem statement - route to KB troubleshooting FIRST (resolve-first workflow)
    if _detect_problem_statement(message):
        return INTENT_PROBLEM_STATEMENT
    
    # 5. Question - must go to KB (no hallucination)
    if _detect_question_intent(message):
        return INTENT_QUESTION
    
    # 6. Correction - needs special handling
    if _detect_correction(message):
        return INTENT_CORRECTION
    
    # 7. Simple greeting
    if _detect_greeting(message):
        return INTENT_GREETING
    
    # 8. Default: user is providing ticket information
    return INTENT_TICKET_INFO


def _determine_routing(
    intent: str,
    safety_command: str,
    is_form_complete: bool
) -> str:
    """
    Determine routing based on intent and state.
    
    HARD RULES:
    1. FILE_TICKET intent -> ALWAYS submit (no questions)
    2. Form complete + any intent -> prompt for submission
    3. QUESTION intent -> KB handler (mandatory)
    4. TICKET_INFO -> field extractor
    
    Args:
        intent: Classified intent
        safety_command: Safety command (exit/reset)
        is_form_complete: Whether all required fields are filled
        
    Returns:
        Routing decision constant
    """
    # Safety commands override everything
    if safety_command == 'exit':
        return ROUTE_EXIT
    if safety_command == 'reset':
        return ROUTE_RESET
    
    # FILE_TICKET intent = IMMEDIATE submission
    if intent == INTENT_FILE_TICKET:
        return ROUTE_SUBMIT_TICKET
    
    # Questions MUST go to KB (no LLM hallucination)
    if intent == INTENT_QUESTION:
        return ROUTE_KB_HANDLER
    
    # Greetings - minimal response
    if intent == INTENT_GREETING:
        return ROUTE_RESPONSE_ONLY
    
    # Corrections and ticket info -> extraction
    if intent in [INTENT_CORRECTION, INTENT_TICKET_INFO]:
        return ROUTE_FIELD_EXTRACTOR
    
    # Default: extract
    return ROUTE_FIELD_EXTRACTOR


def intent_router(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    DETERMINISTIC intent routing - no chatty behavior.
    
    This node:
    1. Classifies intent using HARD rules (no LLM)
    2. Checks if form is complete
    3. Routes to appropriate handler
    4. Auto-fills defaults when user confirms submission
    
    CRITICAL: If user says "file the ticket", we SUBMIT. No questions.
    
    Args:
        state: Current global state
        
    Returns:
        Updated state with routing_decision
    """
    last_user_message = state.get('last_user_message', '')
    safety_command = state.get('safety_command', '')
    form_values = state.get('form_values', {})
    intent_history = state.get('intent_history', [])
    
    if not last_user_message:
        return state
    
    # Import here to avoid circular dependency
    from app.ticket_schema import is_ticket_ready, apply_default_values
    
    # Check if form is complete
    is_form_complete = is_ticket_ready(form_values)
    
    # Check if user is confirming (saying "yes", "yess", etc.)
    user_confirming = _detect_confirmation(last_user_message)
    
    # If user is confirming but form not quite complete, try applying defaults
    if user_confirming and not is_form_complete:
        # Apply default values for missing fields that have defaults
        updated_form_values = apply_default_values(form_values)
        # Re-check if form is now complete
        is_form_complete = is_ticket_ready(updated_form_values)
        if is_form_complete:
            # Update form_values with defaults applied
            form_values = updated_form_values
    
    # DETERMINISTIC intent classification (with context for escalation detection)
    context = {
        "kb_resolved": state.get("kb_resolved", False),
        "pending_escalation_confirmation": state.get("pending_escalation_confirmation", False),
    }
    intent = _classify_intent_deterministic(last_user_message, form_values, is_form_complete, context)
    
    # Determine routing
    routing_decision = _determine_routing(
        intent=intent,
        safety_command=safety_command,
        is_form_complete=is_form_complete
    )
    
    # If form is complete and user provides any non-question input, prompt for submission
    if is_form_complete and routing_decision == ROUTE_FIELD_EXTRACTOR:
        # Form is ready - after extraction, we'll prompt to submit
        pass  # Continue to extract any additional info
    
    # Track intent history
    intent_entry = {
        'intent': intent,
        'routing_decision': routing_decision,
        'is_form_complete': is_form_complete,
        'message': last_user_message,
        'timestamp': datetime.now().isoformat(),
    }
    new_intent_history = intent_history.copy()
    new_intent_history.append(intent_entry)
    
    # Update KB interaction count
    kb_interaction_count = state.get('kb_interaction_count', 0)
    if routing_decision == ROUTE_KB_HANDLER:
        kb_interaction_count += 1
    
    # Build updated state
    updated_state = state.copy()
    updated_state['current_intent'] = intent
    updated_state['routing_decision'] = routing_decision
    updated_state['intent_history'] = new_intent_history
    updated_state['kb_interaction_count'] = kb_interaction_count
    updated_state['is_form_complete'] = is_form_complete
    updated_state['form_values'] = form_values  # Include potentially updated form_values with defaults
    
    # Track KB active state
    if routing_decision == ROUTE_KB_HANDLER:
        updated_state['kb_active'] = True
    else:
        updated_state['kb_active'] = False
    
    logger.info(f"Intent: {intent}, Routing: {routing_decision}, Form complete: {is_form_complete}")
    
    return updated_state
