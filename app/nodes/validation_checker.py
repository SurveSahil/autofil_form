"""
Validation & Completeness Checker Node (Phase 7 Implementation)

Responsibility: DETERMINISTIC validation of form fields against schema.

This node answers: "Is the form complete and valid according to the schema?"

CRITICAL: This node is PURE VALIDATION.
- It reports truth about form state
- It NEVER asks questions
- It NEVER modifies data
- It NEVER calls OpenAI
"""

from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
import re


# ============================================================================
# VALIDATION PATTERNS
# ============================================================================

EMAIL_PATTERN = re.compile(
    r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
)

PHONE_PATTERN = re.compile(
    r'^[\d\s\-\(\)\+\.]{7,20}$'
)

# Asset ID pattern: 2-4 uppercase letters, optional dash, optional letters, 3-6 digits
ASSET_ID_PATTERN = re.compile(
    r'^[A-Z]{2,4}[-]?[A-Z]{0,2}[-]?\d{3,6}$'
)


# ============================================================================
# VALIDATION ERROR TYPES
# ============================================================================

class ValidationErrorType:
    """Error type constants for clarity."""
    REQUIRED_MISSING = "required_missing"
    FORMAT_INVALID = "format_invalid"
    TOO_SHORT = "too_short"
    TOO_LONG = "too_long"
    INVALID_OPTION = "invalid_option"


# ============================================================================
# FORMAT VALIDATORS
# ============================================================================

def _validate_email(value: str) -> Tuple[bool, Optional[str]]:
    """Validate email format."""
    if not value or not isinstance(value, str):
        return (False, "Email is required")
    
    value = value.strip()
    if not EMAIL_PATTERN.match(value):
        return (False, "Invalid email format")
    
    return (True, None)


def _validate_phone(value: str) -> Tuple[bool, Optional[str]]:
    """Validate phone format."""
    if not value or not isinstance(value, str):
        return (True, None)  # Phone might be optional
    
    # Normalize: remove common separators for pattern check
    normalized = re.sub(r'[\s\-\(\)\.\+]', '', value)
    if len(normalized) < 7 or len(normalized) > 15:
        return (False, "Phone number should be 7-15 digits")
    
    if not normalized.isdigit():
        return (False, "Phone number should contain only digits")
    
    return (True, None)


def _validate_asset_id(value: str) -> Tuple[bool, Optional[str]]:
    """Validate asset/device ID format."""
    if not value or not isinstance(value, str):
        return (True, None)  # Asset ID might be optional
    
    value = value.strip().upper()
    if not ASSET_ID_PATTERN.match(value):
        return (False, "Invalid asset ID format (expected: ABC-123 or ABCD1234)")
    
    return (True, None)


def _validate_text_length(value: str, min_len: int, max_len: int) -> Tuple[bool, Optional[str]]:
    """Validate text length constraints."""
    if not value or not isinstance(value, str):
        return (False, "Value is required")
    
    value = value.strip()
    if len(value) < min_len:
        return (False, f"Must be at least {min_len} characters")
    
    if len(value) > max_len:
        return (False, f"Must be no more than {max_len} characters")
    
    return (True, None)


def _validate_select_option(value: str, options: List[str]) -> Tuple[bool, Optional[str]]:
    """Validate that value is one of the allowed options."""
    if not value or not isinstance(value, str):
        return (False, "Selection is required")
    
    value = value.strip().lower()
    options_lower = [opt.lower() for opt in options]
    
    if value not in options_lower:
        return (False, f"Must be one of: {', '.join(options)}")
    
    return (True, None)


# ============================================================================
# FIELD VALIDATION
# ============================================================================

def _get_field_value(field_id: str, form_values: Dict[str, Any]) -> Optional[str]:
    """
    Extract the actual value from form_values.
    Handles both simple values and metadata dicts.
    """
    if field_id not in form_values:
        return None
    
    field_data = form_values[field_id]
    
    if isinstance(field_data, dict):
        return field_data.get("value")
    
    return field_data


def _is_field_empty(value: Any) -> bool:
    """Check if a field value is effectively empty."""
    if value is None:
        return True
    
    if isinstance(value, str):
        return len(value.strip()) == 0
    
    return False


def _is_field_user_modified(field_id: str, form_values: Dict[str, Any]) -> bool:
    """Check if a field was modified by the user."""
    if field_id not in form_values:
        return False
    
    field_data = form_values[field_id]
    
    if isinstance(field_data, dict):
        return field_data.get("user_modified", False)
    
    return False


def _validate_field(
    field_def: Dict[str, Any],
    form_values: Dict[str, Any],
    is_required: bool
) -> Tuple[bool, Optional[str], bool]:
    """
    Validate a single field against its definition.
    
    Args:
        field_def: Field definition from schema
        form_values: Current form values
        is_required: Whether this field is required
        
    Returns:
        Tuple of (is_valid, error_message, is_missing)
    """
    field_id = field_def["field_id"]
    field_type = field_def.get("type", "text")
    constraints = field_def.get("constraints", {})
    
    value = _get_field_value(field_id, form_values)
    
    # Check if field is missing
    if _is_field_empty(value):
        if is_required:
            return (False, "This field is required", True)
        else:
            return (True, None, False)  # Optional and empty is valid
    
    # Field has a value - validate format
    is_missing = False
    
    # Type-specific validation
    if field_type == "email" or constraints.get("pattern") == "email":
        is_valid, error = _validate_email(value)
        if not is_valid:
            return (False, error, is_missing)
    
    elif field_type == "phone" or constraints.get("pattern") == "phone":
        is_valid, error = _validate_phone(value)
        if not is_valid:
            return (False, error, is_missing)
    
    elif constraints.get("pattern") == "asset_id":
        is_valid, error = _validate_asset_id(value)
        if not is_valid:
            return (False, error, is_missing)
    
    elif field_type == "select" and "options" in constraints:
        is_valid, error = _validate_select_option(value, constraints["options"])
        if not is_valid:
            return (False, error, is_missing)
    
    # Length constraints for text/textarea
    if field_type in ["text", "textarea"]:
        min_len = constraints.get("min_length", 0)
        max_len = constraints.get("max_length", 10000)
        is_valid, error = _validate_text_length(value, min_len, max_len)
        if not is_valid:
            return (False, error, is_missing)
    
    return (True, None, is_missing)


# ============================================================================
# MAIN VALIDATION FUNCTION
# ============================================================================

def validation_checker(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validates form fields and determines completeness.
    
    PHASE 7 IMPLEMENTATION:
    This is PURE, DETERMINISTIC validation.
    
    READS:
    - Current form state (form_values)
    - Active form schema
    - Field metadata (confidence, user_modified, system_filled)
    
    DETERMINES:
    - Missing required fields (ordered list)
    - Invalid fields (field -> error reason)
    - Whether the form is structurally complete
    
    UPDATES STATE WITH:
    - missing_required_fields: Ordered list of missing field IDs
    - validation_errors: Dict mapping field_id -> error reason
    - is_form_valid: Boolean indicating overall validity
    - validation_timestamp: When validation was performed
    
    VALIDATION RULES:
    1. A required field is MISSING if:
       - It does not exist in form state
       - OR value is empty/null
    
    2. A field is INVALID if:
       - Value exists but fails format checks
       - Email format
       - Phone format
       - Asset ID pattern
       - Length constraints
       - Select options
    
    3. User-modified fields:
       - ARE still validated (we report errors)
       - Are NEVER re-asked (that's Phase 8's concern)
       - Are NEVER overwritten (enforced by Phase 6)
    
    MUST NOT:
    - Ask questions (that's missing_field_inquiry's job)
    - Generate messages
    - Call OpenAI
    - Modify form values
    - Decide submission readiness (that's Phase 9)
    
    This node ONLY REPORTS TRUTH about form state.
    
    Args:
        state: Current global state
        
    Returns:
        Updated global state with validation results
    """
    form_values = state.get("form_values", {})
    form_schema = state.get("form_schema", {})
    required_field_ids = state.get("required_field_ids", [])
    optional_field_ids = state.get("optional_field_ids", [])
    
    # Get full field definitions from schema
    required_fields = form_schema.get("required_fields", [])
    optional_fields = form_schema.get("optional_fields", [])
    
    # Build field definition lookup
    field_defs = {}
    for field in required_fields:
        field_defs[field["field_id"]] = field
    for field in optional_fields:
        field_defs[field["field_id"]] = field
    
    # Track validation results
    missing_required_fields = []
    validation_errors = {}
    fields_with_user_modification = []
    
    # Validate required fields
    for field_id in required_field_ids:
        field_def = field_defs.get(field_id)
        if not field_def:
            # Field in required list but not in schema - skip
            continue
        
        is_valid, error, is_missing = _validate_field(field_def, form_values, is_required=True)
        
        # Track user-modified fields separately
        if _is_field_user_modified(field_id, form_values):
            fields_with_user_modification.append(field_id)
        
        if is_missing:
            missing_required_fields.append(field_id)
        
        if not is_valid and error:
            validation_errors[field_id] = {
                "error_type": ValidationErrorType.REQUIRED_MISSING if is_missing else ValidationErrorType.FORMAT_INVALID,
                "message": error,
                "field_label": field_def.get("label", field_id),
                "user_modified": _is_field_user_modified(field_id, form_values),
            }
    
    # Validate optional fields (only if they have values)
    for field_id in optional_field_ids:
        field_def = field_defs.get(field_id)
        if not field_def:
            continue
        
        value = _get_field_value(field_id, form_values)
        if _is_field_empty(value):
            continue  # Optional and empty - no validation needed
        
        is_valid, error, _ = _validate_field(field_def, form_values, is_required=False)
        
        if _is_field_user_modified(field_id, form_values):
            fields_with_user_modification.append(field_id)
        
        if not is_valid and error:
            validation_errors[field_id] = {
                "error_type": ValidationErrorType.FORMAT_INVALID,
                "message": error,
                "field_label": field_def.get("label", field_id),
                "user_modified": _is_field_user_modified(field_id, form_values),
            }
    
    # Determine overall form validity
    is_form_valid = len(missing_required_fields) == 0 and len(validation_errors) == 0
    
    # Count completed required fields
    completed_required = len(required_field_ids) - len(missing_required_fields)
    
    # Build validation summary
    validation_summary = {
        "total_required": len(required_field_ids),
        "completed_required": completed_required,
        "missing_count": len(missing_required_fields),
        "error_count": len(validation_errors),
        "user_modified_fields": fields_with_user_modification,
        "timestamp": datetime.now().isoformat(),
    }
    
    # Build updated state
    updated_state = state.copy()
    updated_state["missing_required_fields"] = missing_required_fields
    updated_state["validation_errors"] = validation_errors
    updated_state["is_form_valid"] = is_form_valid
    updated_state["validation_summary"] = validation_summary
    
    # IMPORTANT: This node does NOT:
    # - Ask questions
    # - Generate messages
    # - Call OpenAI
    # - Modify form values
    # - Decide submission readiness
    # This node ONLY reports truth about form state.
    
    return updated_state
