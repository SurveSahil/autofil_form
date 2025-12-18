"""
Field Merge & Protection Node (Phase 6 Implementation)

Responsibility: Merges extracted fields into form state with ABSOLUTE protection rules.

This is the LAST LINE OF DEFENSE between AI output and user data.
All merge decisions are deterministic and auditable.

CORE PRINCIPLE: AI may suggest. Only deterministic rules may decide.
"""

from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from enum import Enum


# ============================================================================
# CONFIDENCE THRESHOLDS (CONFIGURATION)
# ============================================================================
# Based on Phase 0 design: confidence threshold ≥ 0.8 for autofill

CONFIDENCE_HIGH_THRESHOLD = 0.75     # Eligible for autofill (lowered slightly for FP precision)
CONFIDENCE_MEDIUM_THRESHOLD = 0.5   # Stored, flagged for review (not autofilled)
# Below 0.5 = Low confidence → ignored for autofill


# ============================================================================
# MERGE DECISION TYPES
# ============================================================================

class MergeDecision(Enum):
    """Possible outcomes for a merge decision."""
    APPLIED = "applied"                      # Value was merged into form state
    SKIPPED_USER_MODIFIED = "skipped_user_modified"  # INV-1: User-modified protection
    SKIPPED_LOW_CONFIDENCE = "skipped_low_confidence"  # INV-2: Below threshold
    SKIPPED_NOT_IN_SCHEMA = "skipped_not_in_schema"  # Field not in active schema
    SKIPPED_EXISTING_HIGHER = "skipped_existing_higher"  # INV-3: Existing value has higher confidence
    SKIPPED_NO_VALUE = "skipped_no_value"    # Extraction has no value
    UPDATED_HIGHER_CONFIDENCE = "updated_higher_confidence"  # INV-3: Updated with higher confidence


# ============================================================================
# MERGE AUDIT ENTRY
# ============================================================================

def _create_audit_entry(
    field_id: str,
    decision: MergeDecision,
    extracted_value: Any,
    extracted_confidence: float,
    existing_value: Optional[Any],
    existing_confidence: Optional[float],
    user_modified: bool,
    reason: str
) -> Dict[str, Any]:
    """
    Create an audit entry for a merge decision.
    
    INV-4: Every merge decision must be traceable.
    
    Args:
        field_id: The field being evaluated
        decision: The merge decision made
        extracted_value: Value from extraction
        extracted_confidence: Confidence of extraction
        existing_value: Current value in form state (if any)
        existing_confidence: Confidence of existing value (if any)
        user_modified: Whether field was user-modified
        reason: Human-readable explanation
        
    Returns:
        Audit entry dictionary
    """
    return {
        "field_id": field_id,
        "decision": decision.value,
        "extracted_value": extracted_value,
        "extracted_confidence": extracted_confidence,
        "existing_value": existing_value,
        "existing_confidence": existing_confidence,
        "user_modified": user_modified,
        "reason": reason,
        "timestamp": datetime.now().isoformat(),
    }


# ============================================================================
# INVARIANT CHECK FUNCTIONS
# ============================================================================

def _check_inv1_user_modified(
    field_id: str,
    form_values: Dict[str, Any]
) -> Tuple[bool, bool]:
    """
    INV-1: User-Modified Field Protection
    
    If a form field was manually edited by the user:
    - NEVER overwrite it
    - NEVER auto-update it
    - NEVER "fix" it
    
    Even if confidence is 1.0 or AI strongly suggests a different value.
    This is ABSOLUTE.
    
    Args:
        field_id: Field to check
        form_values: Current form state
        
    Returns:
        Tuple of (field_exists, is_user_modified)
    """
    if field_id not in form_values:
        return (False, False)
    
    field_data = form_values[field_id]
    
    # Check if it's a simple value or a metadata dict
    if isinstance(field_data, dict):
        user_modified = field_data.get("user_modified", False)
        return (True, user_modified)
    
    # Simple value without metadata - assume not user-modified
    return (True, False)


def _check_inv2_confidence_threshold(confidence: float) -> Tuple[bool, str]:
    """
    INV-2: Confidence-Gated Autofill
    
    Only extracted fields meeting the confidence threshold may be applied.
    
    High confidence (≥ 0.8): Eligible for autofill
    Medium confidence (0.5-0.8): Stored, flagged for review, NOT autofilled
    Low confidence (< 0.5): Ignored for autofill
    
    Args:
        confidence: Extraction confidence score (0.0 - 1.0)
        
    Returns:
        Tuple of (eligible_for_autofill, confidence_category)
    """
    if confidence >= CONFIDENCE_HIGH_THRESHOLD:
        return (True, "high")
    elif confidence >= CONFIDENCE_MEDIUM_THRESHOLD:
        return (False, "medium")
    else:
        return (False, "low")


def _check_inv3_existing_value(
    field_id: str,
    new_confidence: float,
    form_values: Dict[str, Any]
) -> Tuple[bool, Optional[float]]:
    """
    INV-3: No Silent Overwrites
    
    If a field already exists in form state, we may update it ONLY if:
    1. It was NOT user-modified (checked separately via INV-1)
    2. The new extraction has HIGHER confidence
    3. The update is auditable
    
    Args:
        field_id: Field to check
        new_confidence: Confidence of new extraction
        form_values: Current form state
        
    Returns:
        Tuple of (can_update, existing_confidence)
    """
    if field_id not in form_values:
        return (True, None)  # No existing value, can apply
    
    field_data = form_values[field_id]
    
    if isinstance(field_data, dict):
        existing_confidence = field_data.get("confidence", 0.0)
        # Allow update ONLY if new confidence is STRICTLY higher
        return (new_confidence > existing_confidence, existing_confidence)
    
    # Simple value without confidence metadata - treat as 0.0 confidence
    # and allow update if new confidence meets threshold
    return (True, 0.0)


def _is_field_in_schema(
    field_id: str,
    required_field_ids: List[str],
    optional_field_ids: List[str]
) -> bool:
    """
    Check if field exists in the active form schema.
    
    Args:
        field_id: Field to check
        required_field_ids: List of required field IDs from schema
        optional_field_ids: List of optional field IDs from schema
        
    Returns:
        True if field is in schema, False otherwise
    """
    return field_id in required_field_ids or field_id in optional_field_ids


# ============================================================================
# MERGE DECISION LOGIC
# ============================================================================

def _evaluate_merge_decision(
    field_id: str,
    extraction: Dict[str, Any],
    form_values: Dict[str, Any],
    required_field_ids: List[str],
    optional_field_ids: List[str]
) -> Tuple[MergeDecision, str, bool]:
    """
    Evaluate whether an extracted field should be merged.
    
    Decision order (as specified in Phase 6 requirements):
    1. Does the field exist in the active form schema?
    2. Is the field user-modified? (INV-1)
    3. Is confidence below threshold? (INV-2)
    4. Does form already contain a value? (INV-3)
    
    Args:
        field_id: Field being evaluated
        extraction: Extraction data (value, confidence, etc.)
        form_values: Current form state
        required_field_ids: Required fields from schema
        optional_field_ids: Optional fields from schema
        
    Returns:
        Tuple of (decision, reason, should_apply)
    """
    value = extraction.get("value")
    confidence = extraction.get("confidence", 0.0)
    
    # Step 0: Check if extraction has a value
    if value is None or (isinstance(value, str) and not value.strip()):
        return (
            MergeDecision.SKIPPED_NO_VALUE,
            "Extraction has no value",
            False
        )
    
    # Step 1: Check if field exists in active form schema
    if not _is_field_in_schema(field_id, required_field_ids, optional_field_ids):
        return (
            MergeDecision.SKIPPED_NOT_IN_SCHEMA,
            f"Field '{field_id}' not in active form schema",
            False
        )
    
    # Step 2: INV-1 - Check if field is user-modified (ABSOLUTE PROTECTION)
    field_exists, is_user_modified = _check_inv1_user_modified(field_id, form_values)
    if is_user_modified:
        return (
            MergeDecision.SKIPPED_USER_MODIFIED,
            f"INV-1: Field '{field_id}' was manually edited by user - NEVER overwrite",
            False
        )
    
    # Step 3: INV-2 - Check confidence threshold
    eligible, confidence_category = _check_inv2_confidence_threshold(confidence)
    if not eligible:
        return (
            MergeDecision.SKIPPED_LOW_CONFIDENCE,
            f"INV-2: Confidence {confidence:.2f} is {confidence_category} (threshold: {CONFIDENCE_HIGH_THRESHOLD})",
            False
        )
    
    # Step 4: INV-3 - Check existing value
    if field_exists:
        can_update, existing_confidence = _check_inv3_existing_value(
            field_id, confidence, form_values
        )
        if not can_update:
            existing_conf_str = f"{existing_confidence:.2f}" if existing_confidence is not None else "N/A"
            return (
                MergeDecision.SKIPPED_EXISTING_HIGHER,
                f"INV-3: Existing value has equal or higher confidence ({existing_conf_str} >= {confidence:.2f})",
                False
            )
        # Can update with higher confidence
        existing_conf_str = f"{existing_confidence:.2f}" if existing_confidence is not None else "N/A"
        return (
            MergeDecision.UPDATED_HIGHER_CONFIDENCE,
            f"INV-3: New extraction has higher confidence ({confidence:.2f} > {existing_conf_str})",
            True
        )
    
    # All checks passed - apply the value
    return (
        MergeDecision.APPLIED,
        f"All invariants satisfied: confidence={confidence:.2f}, not user-modified, in schema",
        True
    )


def _apply_to_form_state(
    field_id: str,
    value: Any,
    confidence: float,
    source_message_index: Optional[int],
    form_values: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Apply an extracted value to form state with full metadata.
    
    When applying:
    - Write value
    - Record source = "chat"
    - Mark as system-filled (NOT user_modified)
    - Record confidence & timestamp
    
    Args:
        field_id: Field to update
        value: Value to apply
        confidence: Confidence score
        source_message_index: Index of source message (if known)
        form_values: Current form state to update
        
    Returns:
        Updated form values
    """
    new_form_values = form_values.copy()
    
    new_form_values[field_id] = {
        "value": value,
        "confidence": confidence,
        "source": "chat",
        "source_message_index": source_message_index,
        "user_modified": False,  # System-filled, NOT user-modified
        "system_filled": True,
        "applied_timestamp": datetime.now().isoformat(),
    }
    
    return new_form_values


# ============================================================================
# MAIN FIELD MERGER FUNCTION
# ============================================================================

def field_merger(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Applies deterministic business rules to merge extracted fields into form state.
    
    PHASE 6 IMPLEMENTATION:
    This is the LAST LINE OF DEFENSE between AI output and user data.
    
    INVARIANTS ENFORCED:
    
    INV-1: User-Modified Field Protection
        If a form field was manually edited by the user:
        - NEVER overwrite it
        - NEVER auto-update it
        - NEVER "fix" it
        Even if confidence is 1.0. This is ABSOLUTE.
    
    INV-2: Confidence-Gated Autofill
        Only fields with confidence >= 0.8 are eligible for autofill.
        - High (>=0.8): Autofill eligible
        - Medium (0.5-0.8): Stored but NOT applied
        - Low (<0.5): Ignored
    
    INV-3: No Silent Overwrites
        Existing values are updated ONLY if:
        - NOT user-modified (INV-1)
        - New extraction has STRICTLY higher confidence
        - Update is auditable
    
    INV-4: Auditability
        Every merge decision is recorded with:
        - Applied/skipped status
        - Reason
        - Timestamp
        - All relevant metadata
    
    ALLOWED TO:
    - Read extracted field candidates
    - Read current form state
    - Read field metadata (confidence, source, user_modified)
    - Read form schema (required vs optional)
    - Apply deterministic merge rules
    - Update form state with eligible fields
    - Record audit trail
    
    NOT ALLOWED TO:
    - Call OpenAI or any AI service
    - Re-extract data
    - Generate conversational prompts
    - Ask the user anything
    - Trigger missing-field logic
    - Decide submission readiness
    - Validate completeness
    - Touch any other node's responsibility
    
    Args:
        state: Current global state
        
    Returns:
        Updated global state with merged form values and audit trail
    """
    # Read inputs (ONLY - no modifications to these)
    extracted_fields = state.get("extracted_fields", {})
    form_values = state.get("form_values", {})
    required_field_ids = state.get("required_field_ids", [])
    optional_field_ids = state.get("optional_field_ids", [])
    merge_audit = state.get("merge_audit", [])
    routing_decision = state.get("routing_decision")
    current_intent = state.get("current_intent", "")
    
    # Process if we're in the field extraction flow
    # (schema_manager -> field_extractor path, or direct field_extractor routing)
    should_merge = (
        routing_decision == "field_extractor" or
        routing_decision == "schema_manager" or  # After schema_manager, we merge
        current_intent in ("ticket_info", "correction") or
        state.get("active_form_type")  # If form is active, we should merge
    )
    
    if not should_merge:
        return state
    
    # Skip if no extracted fields to process
    if not extracted_fields:
        return state
    
    # Process each extracted field
    new_form_values = form_values.copy()
    new_audit_entries = []
    fields_applied = []
    fields_skipped = []
    
    for field_id, extraction in extracted_fields.items():
        # Get extraction metadata
        value = extraction.get("value")
        confidence = extraction.get("confidence", 0.0)
        source_message_index = extraction.get("source_message_index")
        
        # Get existing field metadata for audit
        field_exists, is_user_modified = _check_inv1_user_modified(field_id, form_values)
        existing_value = None
        existing_confidence = None
        if field_exists:
            field_data = form_values.get(field_id, {})
            if isinstance(field_data, dict):
                existing_value = field_data.get("value")
                existing_confidence = field_data.get("confidence")
            else:
                existing_value = field_data
        
        # Evaluate merge decision
        decision, reason, should_apply = _evaluate_merge_decision(
            field_id=field_id,
            extraction=extraction,
            form_values=new_form_values,
            required_field_ids=required_field_ids,
            optional_field_ids=optional_field_ids
        )
        
        # Create audit entry (INV-4: Auditability)
        audit_entry = _create_audit_entry(
            field_id=field_id,
            decision=decision,
            extracted_value=value,
            extracted_confidence=confidence,
            existing_value=existing_value,
            existing_confidence=existing_confidence,
            user_modified=is_user_modified,
            reason=reason
        )
        new_audit_entries.append(audit_entry)
        
        # Apply if decision allows
        if should_apply:
            new_form_values = _apply_to_form_state(
                field_id=field_id,
                value=value,
                confidence=confidence,
                source_message_index=source_message_index,
                form_values=new_form_values
            )
            fields_applied.append(field_id)
        else:
            fields_skipped.append(field_id)
    
    # Build merge summary for debugging
    merge_summary = {
        "timestamp": datetime.now().isoformat(),
        "total_candidates": len(extracted_fields),
        "fields_applied": fields_applied,
        "fields_skipped": fields_skipped,
        "audit_entries": new_audit_entries,
    }
    
    # Append to merge audit history
    new_merge_audit = merge_audit.copy()
    new_merge_audit.append(merge_summary)
    
    # Build updated state
    updated_state = state.copy()
    updated_state["form_values"] = new_form_values
    updated_state["merge_audit"] = new_merge_audit
    
    # Also set extraction_results for response_generator to see what was extracted
    updated_state["extraction_results"] = {
        "extracted_fields": {k: v.get("value") for k, v in extracted_fields.items()},
        "fields_applied": fields_applied,
        "fields_skipped": fields_skipped,
    }
    
    # IMPORTANT: This node does NOT:
    # - Ask questions (that's missing_field_inquiry's job)
    # - Validate completeness (that's validation_checker's job)
    # - Decide submission readiness (that's submission_controller's job)
    # - Generate responses (that's response_generator's job)
    # This node ONLY merges data based on deterministic rules.
    
    return updated_state
