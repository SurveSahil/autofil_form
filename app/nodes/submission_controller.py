"""
Submission Readiness Controller Node - TASK-DRIVEN

Responsibility: Determines submission readiness and FORCES submission when user demands it.

CRITICAL BEHAVIOR:
1. When routing_decision is "submit_ticket" -> FORCE SUBMISSION
2. Even if some fields are missing, respect user's explicit request
3. Generate ticket summary for confirmation
4. Do NOT ask more questions - user said "file it"
"""

from typing import Dict, Any, List
from datetime import datetime


# ============================================================================
# CONSTANTS
# ============================================================================

# User commands that trigger submission flow actions
COMMAND_SUBMIT = "submit"
COMMAND_CANCEL = "cancel"
COMMAND_EDIT = "edit"
COMMAND_REVIEW = "review"

# Allowed action sets
ACTIONS_NOT_READY = ["continue_chat"]
ACTIONS_READY = ["review", "submit", "edit", "cancel"]
ACTIONS_AFTER_CANCEL = ["continue_chat", "start_over"]
ACTIONS_AFTER_SUBMIT = ["start_new", "view_confirmation"]

# UI view hints
VIEW_CHAT = "chat"
VIEW_FORM = "form"
VIEW_PREVIEW = "preview"
VIEW_CONFIRMATION = "confirmation"


# ============================================================================
# READINESS DETERMINATION
# ============================================================================

def _check_submission_readiness(state: Dict[str, Any]) -> bool:
    """
    Determine if system is ready for submission.
    
    STRICT RULES (all must be true):
    1. is_form_valid == True
    2. missing_required_fields is empty
    3. No blocking validation errors
    
    Args:
        state: Current global state
        
    Returns:
        True if ready for submission, False otherwise
    """
    # Rule 1: Form must be marked valid
    is_form_valid = state.get("is_form_valid", False)
    if not is_form_valid:
        return False
    
    # Rule 2: No missing required fields
    missing_required_fields = state.get("missing_required_fields", [])
    if missing_required_fields:
        return False
    
    # Rule 3: No blocking validation errors
    validation_errors = state.get("validation_errors", {})
    if validation_errors:
        # Any validation error blocks submission
        return False
    
    return True


def _determine_allowed_actions(
    ready_for_submission: bool,
    submission_state: str,
    user_command: str
) -> List[str]:
    """
    Determine which actions are currently allowed.
    
    Args:
        ready_for_submission: Whether form is ready
        submission_state: Current submission workflow state
        user_command: User's most recent command (if any)
        
    Returns:
        List of allowed action strings
    """
    # After cancel, limited actions
    if submission_state == "cancelled":
        return ACTIONS_AFTER_CANCEL.copy()
    
    # After successful submission
    if submission_state == "submitted":
        return ACTIONS_AFTER_SUBMIT.copy()
    
    # Based on readiness
    if ready_for_submission:
        return ACTIONS_READY.copy()
    else:
        return ACTIONS_NOT_READY.copy()


def _generate_ui_hints(
    ready_for_submission: bool,
    submission_state: str,
    user_command: str,
    missing_fields: List[str],
    validation_errors: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Generate UI-agnostic hints for the frontend.
    
    These are HINTS, not commands. The UI decides how to interpret them.
    
    Args:
        ready_for_submission: Whether form is ready
        submission_state: Current submission workflow state
        user_command: User's most recent command
        missing_fields: List of missing required field IDs
        validation_errors: Dict of validation errors
        
    Returns:
        Dict of UI hint signals
    """
    hints = {
        "suggested_view": VIEW_CHAT,
        "show_submit_button": False,
        "highlight_fields": [],
        "show_progress_indicator": True,
    }
    
    # Determine suggested view
    if submission_state == "submitted":
        hints["suggested_view"] = VIEW_CONFIRMATION
        hints["show_submit_button"] = False
        hints["show_progress_indicator"] = False
    elif submission_state == "reviewing" or user_command == COMMAND_REVIEW:
        hints["suggested_view"] = VIEW_PREVIEW
        hints["show_submit_button"] = True
    elif ready_for_submission:
        hints["suggested_view"] = VIEW_FORM
        hints["show_submit_button"] = True
    else:
        hints["suggested_view"] = VIEW_CHAT
        hints["show_submit_button"] = False
    
    # Highlight fields with errors or missing
    fields_to_highlight = []
    
    # Add fields with validation errors
    for field_id in validation_errors.keys():
        if field_id not in fields_to_highlight:
            fields_to_highlight.append(field_id)
    
    # Add missing required fields (only first few to avoid clutter)
    for field_id in missing_fields[:3]:
        if field_id not in fields_to_highlight:
            fields_to_highlight.append(field_id)
    
    hints["highlight_fields"] = fields_to_highlight
    
    return hints


def _extract_user_command(state: Dict[str, Any]) -> str:
    """
    Extract the user's command from chat classification.
    
    Looks for submission-related commands:
    - submit
    - cancel
    - edit
    - review
    
    Args:
        state: Current global state
        
    Returns:
        Command string or empty string if no command
    """
    classification = state.get("classification", {})
    
    # Check if it's a command type
    if classification.get("type") != "COMMAND":
        return ""
    
    # Get the command from classification
    command = classification.get("command", "").lower()
    
    # Map common variations
    if command in ["submit", "send", "done", "finish"]:
        return COMMAND_SUBMIT
    elif command in ["cancel", "abort", "stop", "nevermind", "never mind"]:
        return COMMAND_CANCEL
    elif command in ["edit", "change", "modify", "update"]:
        return COMMAND_EDIT
    elif command in ["review", "preview", "check", "show"]:
        return COMMAND_REVIEW
    
    return ""


def _process_user_command(
    command: str,
    current_submission_state: str,
    ready_for_submission: bool
) -> str:
    """
    Process user command and return new submission state.
    
    Args:
        command: The user's command
        current_submission_state: Current submission workflow state
        ready_for_submission: Whether form is ready
        
    Returns:
        New submission state string
    """
    if not command:
        return current_submission_state
    
    if command == COMMAND_CANCEL:
        return "cancelled"
    
    if command == COMMAND_REVIEW and ready_for_submission:
        return "reviewing"
    
    if command == COMMAND_SUBMIT and ready_for_submission:
        # Mark as pending submission (actual submission is external)
        return "pending_submission"
    
    if command == COMMAND_EDIT:
        return "editing"
    
    return current_submission_state


# ============================================================================
# MAIN SUBMISSION CONTROLLER
# ============================================================================

def submission_controller(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Determines submission readiness and FORCES submission when requested.
    
    TASK-DRIVEN BEHAVIOR:
    1. If routing_decision == "submit_ticket", SUBMIT regardless of missing fields
    2. If form is complete, set ready_for_submission
    3. Generate ticket summary for confirmation
    
    Args:
        state: Current global state
        
    Returns:
        Updated global state with submission signals
    """
    # Import schema for summary
    from app.ticket_schema import build_ticket_summary, is_ticket_ready
    
    # Get current state values
    current_submission_state = state.get("submission_state", "idle")
    missing_required_fields = state.get("missing_required_fields", [])
    validation_errors = state.get("validation_errors", {})
    form_values = state.get("form_values", {})
    routing_decision = state.get("routing_decision", "")
    
    # CRITICAL: Check if user explicitly requested submission
    force_submission = (routing_decision == "submit_ticket")
    
    # Step 1: Check submission readiness (DETERMINISTIC)
    ready_for_submission = _check_submission_readiness(state)
    
    # OVERRIDE: If user said "file the ticket", we submit what we have
    if force_submission:
        ready_for_submission = True  # Force ready
        current_submission_state = "submitted"  # Mark as submitted
        
        # Generate ticket summary
        ticket_summary = build_ticket_summary(form_values)
        
        # Create simulated ticket ID (in production, this comes from backend)
        import uuid
        ticket_id = f"TKT-{str(uuid.uuid4())[:8].upper()}"
        
        # Build submission result
        updated_state = state.copy()
        updated_state["ready_for_submission"] = True
        updated_state["submission_state"] = "submitted"
        updated_state["ticket_id"] = ticket_id
        updated_state["ticket_summary"] = ticket_summary
        updated_state["allowed_actions"] = ACTIONS_AFTER_SUBMIT.copy()
        updated_state["ui_hint"] = {
            "suggested_view": VIEW_CONFIRMATION,
            "show_submit_button": False,
            "show_progress_indicator": False,
        }
        
        return updated_state
    
    # Step 2: Extract and process user command
    user_command = _extract_user_command(state)
    new_submission_state = _process_user_command(
        command=user_command,
        current_submission_state=current_submission_state,
        ready_for_submission=ready_for_submission
    )
    
    # Step 3: Determine allowed actions
    allowed_actions = _determine_allowed_actions(
        ready_for_submission=ready_for_submission,
        submission_state=new_submission_state,
        user_command=user_command
    )
    
    # Step 4: Generate UI hints
    ui_hint = _generate_ui_hints(
        ready_for_submission=ready_for_submission,
        submission_state=new_submission_state,
        user_command=user_command,
        missing_fields=missing_required_fields,
        validation_errors=validation_errors
    )
    
    # Step 5: Build submission summary
    submission_summary = {
        "ready": ready_for_submission,
        "blockers": [],
        "timestamp": datetime.now().isoformat(),
    }
    
    # Document why not ready (for debugging/logging)
    if not ready_for_submission:
        if not state.get("is_form_valid", False):
            submission_summary["blockers"].append("form_not_valid")
        if missing_required_fields:
            submission_summary["blockers"].append(f"missing_fields:{len(missing_required_fields)}")
        if validation_errors:
            submission_summary["blockers"].append(f"validation_errors:{len(validation_errors)}")
    
    # Build updated state
    updated_state = state.copy()
    updated_state["ready_for_submission"] = ready_for_submission
    updated_state["submission_state"] = new_submission_state
    updated_state["allowed_actions"] = allowed_actions
    updated_state["ui_hint"] = ui_hint
    updated_state["submission_summary"] = submission_summary
    updated_state["last_user_command"] = user_command
    
    return updated_state
