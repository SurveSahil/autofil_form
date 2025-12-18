"""
Canonical Ticket Schema - Single Source of Truth for Required Fields

This module defines THE authoritative schema for ticket creation.
All nodes MUST use this schema. No hardcoding field requirements elsewhere.

DESIGN PRINCIPLES:
1. Required fields MUST be collected before submission
2. Optional fields NEVER block ticket creation
3. Once a field is filled, it is NEVER re-asked
4. User corrections are the ONLY way to change a filled field
"""

from typing import Dict, Any, List, Optional
from datetime import datetime


# ============================================================================
# CANONICAL REQUIRED FIELDS
# These are the ONLY fields that MUST be present for ticket submission
# ============================================================================

REQUIRED_FIELDS = [
    {
        "field_id": "name",
        "label": "Your Name",
        "type": "text",
        "description": "Contact name for follow-up",
        "extraction_hints": ["name", "i am", "my name is", "call me"],
    },
    {
        "field_id": "email",
        "label": "Email",
        "type": "email",
        "description": "Contact email for updates and notifications",
        "extraction_hints": ["email", "@", "contact", "notify"],
    },
    {
        "field_id": "category",
        "label": "Issue Category", 
        "type": "select",
        "options": ["hardware", "software", "network", "access", "account", "other"],
        "description": "Type of IT issue",
        "extraction_hints": ["hardware", "software", "network", "wifi", "internet", "login", "password", "laptop", "computer", "printer", "monitor", "keyboard", "mouse"],
    },
    {
        "field_id": "description",
        "label": "Problem Description",
        "type": "textarea",
        "min_length": 5,
        "description": "What is the issue?",
        "extraction_hints": ["problem", "issue", "error", "not working", "broken", "failed", "crash"],
    },
    {
        "field_id": "priority",
        "label": "Priority Level",
        "type": "select",
        "options": ["low", "medium", "high", "critical"],
        "default": "medium",  # Can auto-fill if not specified
        "description": "How urgent is this?",
        "extraction_hints": ["urgent", "critical", "asap", "important", "blocking", "low priority"],
    },
]

# ============================================================================
# OPTIONAL FIELDS - Never block submission
# ============================================================================

OPTIONAL_FIELDS = [
    {
        "field_id": "device_id",
        "label": "Device/Asset ID",
        "type": "text",
        "description": "Equipment identifier if applicable",
    },
    {
        "field_id": "location", 
        "label": "Location",
        "type": "text",
        "description": "Physical location if relevant",
    },
    {
        "field_id": "phone",
        "label": "Phone",
        "type": "phone",
        "description": "Contact phone number",
    },
]


def get_required_field_ids() -> List[str]:
    """Get list of required field IDs."""
    return [f["field_id"] for f in REQUIRED_FIELDS]


def get_optional_field_ids() -> List[str]:
    """Get list of optional field IDs."""
    return [f["field_id"] for f in OPTIONAL_FIELDS]


def get_all_field_ids() -> List[str]:
    """Get all field IDs."""
    return get_required_field_ids() + get_optional_field_ids()


def get_field_label(field_id: str) -> str:
    """Get human-readable label for a field."""
    for f in REQUIRED_FIELDS + OPTIONAL_FIELDS:
        if f["field_id"] == field_id:
            return f["label"]
    return field_id.replace("_", " ").title()


def get_field_info(field_id: str) -> Optional[Dict[str, Any]]:
    """Get full field definition."""
    for f in REQUIRED_FIELDS + OPTIONAL_FIELDS:
        if f["field_id"] == field_id:
            return f
    return None


def is_field_required(field_id: str) -> bool:
    """Check if a field is required."""
    return field_id in get_required_field_ids()


def get_missing_required_fields(form_values: Dict[str, Any]) -> List[str]:
    """
    Get list of required fields that are missing.
    
    A field is considered FILLED if:
    - It exists in form_values
    - Its value is not None, empty string, or whitespace
    
    Args:
        form_values: Current form values dict
        
    Returns:
        List of missing required field IDs
    """
    missing = []
    for field_id in get_required_field_ids():
        value = form_values.get(field_id)
        
        # Handle dict-wrapped values
        if isinstance(value, dict):
            value = value.get("value")
        
        # Check if value is present and non-empty
        if value is None or (isinstance(value, str) and not value.strip()):
            missing.append(field_id)
    
    return missing


def is_ticket_ready(form_values: Dict[str, Any]) -> bool:
    """
    Check if ticket has all required fields for submission.
    
    Args:
        form_values: Current form values dict
        
    Returns:
        True if all required fields are filled
    """
    return len(get_missing_required_fields(form_values)) == 0


def apply_default_values(form_values: Dict[str, Any]) -> Dict[str, Any]:
    """
    Apply default values for any missing required fields that have defaults.
    
    This should be called when user indicates readiness to submit
    (e.g., says "yes" or "submit").
    
    Args:
        form_values: Current form values dict
        
    Returns:
        Updated form values with defaults applied
    """
    updated_values = form_values.copy()
    
    for field in REQUIRED_FIELDS:
        field_id = field["field_id"]
        default_value = field.get("default")
        
        # Only apply default if field is missing and has a default
        if default_value is not None:
            current_value = updated_values.get(field_id)
            
            # Handle dict-wrapped values
            if isinstance(current_value, dict):
                current_value = current_value.get("value")
            
            # Apply default if missing
            if current_value is None or (isinstance(current_value, str) and not current_value.strip()):
                updated_values[field_id] = {
                    "value": default_value,
                    "confidence": 1.0,
                    "source": "default",
                    "user_modified": False,
                    "system_filled": True,
                    "applied_timestamp": datetime.now().isoformat(),
                }
    
    return updated_values


def build_form_schema() -> Dict[str, Any]:
    """
    Build the form schema dict for state initialization.
    
    Returns:
        Form schema compatible with existing code
    """
    return {
        "form_id": "it_support_ticket",
        "form_title": "IT Support Ticket",
        "form_type": "it_support",
        "required_fields": REQUIRED_FIELDS,
        "optional_fields": OPTIONAL_FIELDS,
    }


def build_ticket_summary(form_values: Dict[str, Any]) -> str:
    """
    Build a human-readable summary of the ticket.
    
    Args:
        form_values: Filled form values
        
    Returns:
        Formatted ticket summary string
    """
    lines = ["**Ticket Summary:**"]
    
    # Required fields first
    for field in REQUIRED_FIELDS:
        field_id = field["field_id"]
        value = form_values.get(field_id)
        if isinstance(value, dict):
            value = value.get("value")
        if value:
            lines.append(f"- **{field['label']}:** {value}")
    
    # Then optional fields that have values
    for field in OPTIONAL_FIELDS:
        field_id = field["field_id"]
        value = form_values.get(field_id)
        if isinstance(value, dict):
            value = value.get("value")
        if value:
            lines.append(f"- **{field['label']}:** {value}")
    
    return "\n".join(lines)
