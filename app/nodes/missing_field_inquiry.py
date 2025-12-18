"""
Missing-Field Inquiry Node (Phase C: Passive Constraint Provider)

Responsibility: Expose which fields are missing as CONSTRAINTS for the LLM.

PHASE C TRANSFORMATION:
This node NO LONGER generates questions or decides conversation flow.
It is now a PASSIVE CONSTRAINT PROVIDER:
- Analyzes what fields are missing
- Determines which field should be asked next (priority/ordering)
- Exposes this as constraints for response_generator
- Does NOT set pending_question (LLM decides how to phrase)
- Does NOT force interrogation (LLM decides conversation flow)

The LLM (response_generator) uses these constraints to:
- Naturally weave in requests for missing info
- Decide whether to ask now or wait
- Choose conversational vs direct question style
- Balance extraction with acknowledgment
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import os
import logging

logger = logging.getLogger(__name__)


# ============================================================================
# FIELD METADATA FOR LLM CONTEXT
# ============================================================================

# Rich descriptions help the LLM phrase requests naturally
FIELD_DESCRIPTIONS = {
    "name": {
        "purpose": "To address the user and track the ticket",
        "example_ask": "their name",
        "importance": "high",
    },
    "email": {
        "purpose": "For follow-up communication and ticket updates",
        "example_ask": "their email address",
        "importance": "high",
    },
    "phone": {
        "purpose": "For urgent contact if needed",
        "example_ask": "a phone number",
        "importance": "medium",
    },
    "description": {
        "purpose": "To understand the issue or request in detail",
        "example_ask": "more details about the issue",
        "importance": "high",
    },
    "category": {
        "purpose": "To route the ticket to the right team",
        "example_ask": "what category this falls under",
        "importance": "medium",
    },
    "priority": {
        "purpose": "To determine urgency and SLA",
        "example_ask": "how urgent this is",
        "importance": "medium",
    },
    "device_id": {
        "purpose": "To identify the specific device/asset",
        "example_ask": "the device or asset ID",
        "importance": "medium",
    },
    "location": {
        "purpose": "For on-site support or regional routing",
        "example_ask": "their location",
        "importance": "low",
    },
    "steps_to_reproduce": {
        "purpose": "For technical troubleshooting",
        "example_ask": "steps to reproduce the issue",
        "importance": "medium",
    },
}


# ============================================================================
# CONSTRAINT ANALYSIS
# ============================================================================

def _should_consider_field(
    field_id: str,
    asked_fields: List[str],
    user_modified_fields: List[str],
    form_values: Dict[str, Any]
) -> bool:
    """
    Determine if a field should be considered for inquiry.
    
    RULES (STRICT - these are CONSTRAINTS, not suggestions):
    1. Never consider a field that was already asked this session
    2. Never consider a field the user explicitly modified
    3. Never consider a field that already has a value
    
    Args:
        field_id: Field to consider
        asked_fields: List of fields already asked about
        user_modified_fields: List of user-modified fields
        form_values: Current form values
        
    Returns:
        True if this field CAN be asked about (constraint allows it)
    """
    # Rule 1: Already asked
    if field_id in asked_fields:
        return False
    
    # Rule 2: User modified
    if field_id in user_modified_fields:
        return False
    
    # Rule 3: Has a value
    if field_id in form_values:
        field_data = form_values[field_id]
        value = None
        
        if isinstance(field_data, dict):
            value = field_data.get("value")
        else:
            value = field_data
        
        if value and str(value).strip():
            return False
    
    return True


def _select_priority_field(
    missing_fields: List[str],
    asked_fields: List[str],
    user_modified_fields: List[str],
    form_values: Dict[str, Any]
) -> Optional[str]:
    """
    Select the highest-priority field that can be asked about.
    
    This provides ORDERING for the LLM - which field matters most right now.
    The LLM is free to ignore this and ask about something else or nothing.
    
    Args:
        missing_fields: Ordered list of missing required fields
        asked_fields: Fields already asked about
        user_modified_fields: Fields modified by user
        form_values: Current form values
        
    Returns:
        Field ID to prioritize, or None if no askable fields
    """
    for field_id in missing_fields:
        if _should_consider_field(field_id, asked_fields, user_modified_fields, form_values):
            return field_id
    
    return None


def _build_missing_fields_context(
    missing_fields: List[str],
    asked_fields: List[str],
    field_labels: Dict[str, str]
) -> List[Dict[str, Any]]:
    """
    Build rich context about missing fields for the LLM.
    
    This gives the LLM everything it needs to decide how/whether to ask.
    
    Args:
        missing_fields: List of missing required field IDs
        asked_fields: List of already-asked fields
        field_labels: Mapping of field_id to human label
        
    Returns:
        List of field info dicts for LLM context
    """
    context = []
    
    for field_id in missing_fields:
        already_asked = field_id in asked_fields
        
        field_info = {
            "field_id": field_id,
            "label": field_labels.get(field_id, field_id.replace("_", " ").title()),
            "already_asked": already_asked,
        }
        
        # Add rich description if available
        if field_id in FIELD_DESCRIPTIONS:
            desc = FIELD_DESCRIPTIONS[field_id]
            field_info["purpose"] = desc["purpose"]
            field_info["example_ask"] = desc["example_ask"]
            field_info["importance"] = desc["importance"]
        
        context.append(field_info)
    
    return context


# ============================================================================
# MAIN CONSTRAINT PROVIDER
# ============================================================================

def missing_field_inquiry(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Exposes missing field constraints for the LLM response generator.
    
    PHASE C: PASSIVE CONSTRAINT PROVIDER
    
    This node DOES NOT:
    - Generate questions (LLM does this in response_generator)
    - Set pending_question (removed - LLM decides conversation flow)
    - Force interrogation style (LLM chooses natural phrasing)
    
    This node DOES:
    - Analyze which fields are missing
    - Determine priority ordering (which field matters most)
    - Track which fields have been asked about
    - Expose constraints for LLM to consider
    
    STATE OUTPUT:
    - missing_fields_context: Rich info about each missing field for LLM
    - suggested_next_field: Highest-priority askable field (LLM can ignore)
    - inquiry_history: Updated tracking of what's been asked
    - all_fields_asked: True if we've asked about all required fields
    
    The LLM in response_generator uses these to decide:
    - Should I ask for info now or acknowledge first?
    - Should I ask directly or weave it into conversation?
    - Should I ask about the suggested field or something else?
    
    Args:
        state: Current global state
        
    Returns:
        Updated state with missing field constraints exposed
    """
    # Get validation output
    missing_required_fields = state.get("missing_required_fields", [])
    validation_summary = state.get("validation_summary", {})
    
    # Get state for tracking
    form_schema = state.get("form_schema", {})
    form_values = state.get("form_values", {})
    inquiry_history = state.get("inquiry_history", {})
    
    # Extract tracking data
    asked_fields = inquiry_history.get("asked_fields", [])
    user_modified_fields = validation_summary.get("user_modified_fields", [])
    
    # Build field label lookup
    field_labels = {}
    for field in form_schema.get("required_fields", []):
        field_labels[field["field_id"]] = field.get("label", field["field_id"])
    for field in form_schema.get("optional_fields", []):
        field_labels[field["field_id"]] = field.get("label", field["field_id"])
    
    # Build updated state
    updated_state = state.copy()
    
    # If no missing fields, clear constraints
    if not missing_required_fields:
        updated_state["missing_fields_context"] = []
        updated_state["suggested_next_field"] = None
        updated_state["all_fields_asked"] = True
        # Legacy compatibility - keep pending_question cleared
        updated_state["pending_question"] = None
        updated_state["pending_field_id"] = None
        return updated_state
    
    # Build rich context for LLM
    missing_fields_context = _build_missing_fields_context(
        missing_fields=missing_required_fields,
        asked_fields=asked_fields,
        field_labels=field_labels
    )
    
    # Determine suggested priority field
    suggested_field = _select_priority_field(
        missing_fields=missing_required_fields,
        asked_fields=asked_fields,
        user_modified_fields=user_modified_fields,
        form_values=form_values
    )
    
    # Track that we've considered this field (if LLM asks, it will be tracked)
    # But we don't add to asked_fields until LLM actually asks
    # This prevents the constraint from disappearing before LLM acts on it
    
    # Check if we've exhausted all askable fields
    askable_count = sum(
        1 for f in missing_required_fields 
        if _should_consider_field(f, asked_fields, user_modified_fields, form_values)
    )
    all_asked = askable_count == 0
    
    # Set constraints for LLM
    updated_state["missing_fields_context"] = missing_fields_context
    updated_state["suggested_next_field"] = suggested_field
    updated_state["all_fields_asked"] = all_asked
    
    # Legacy compatibility - pending_question is no longer set
    # Response generator will decide if/how to ask
    updated_state["pending_question"] = None
    updated_state["pending_field_id"] = None
    
    # Keep inquiry_history unchanged - response_generator will update it
    # when it decides to ask about a field
    
    return updated_state


def mark_field_as_asked(state: Dict[str, Any], field_id: str) -> Dict[str, Any]:
    """
    Helper to mark a field as asked (called by response_generator when it asks).
    
    This is called AFTER the LLM decides to ask about a field, updating
    the inquiry history to prevent re-asking.
    
    Args:
        state: Current state
        field_id: Field that was asked about
        
    Returns:
        Updated state with field marked as asked
    """
    inquiry_history = state.get("inquiry_history", {})
    asked_fields = inquiry_history.get("asked_fields", []).copy()
    question_log = inquiry_history.get("question_log", []).copy()
    
    if field_id not in asked_fields:
        asked_fields.append(field_id)
    
    question_log.append({
        "field_id": field_id,
        "timestamp": datetime.now().isoformat(),
        "turn_number": state.get("turn_number", 0),
    })
    
    updated_history = {
        "asked_fields": asked_fields,
        "question_log": question_log,
        "last_asked_field": field_id,
    }
    
    updated_state = state.copy()
    updated_state["inquiry_history"] = updated_history
    
    return updated_state

