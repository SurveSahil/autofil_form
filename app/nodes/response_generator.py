"""
Chat Response Generator Node - TASK-DRIVEN Ticket Creation

Responsibility: Generate responses that COMPLETE TICKETS efficiently.

DESIGN PRINCIPLES:
1. NO CHATTY BEHAVIOR - Do not explore, troubleshoot, or suggest
2. ONE TASK: Create a support ticket
3. Ask ONLY for missing REQUIRED fields
4. Once a field is collected, NEVER re-ask
5. When form complete OR user says "file it" -> SUBMIT
6. KB questions get KB answers (no hallucination)

STRICT RULES:
- Do NOT ask "how can I help you today?"
- Do NOT suggest troubleshooting steps
- Do NOT offer alternatives
- ONLY ask for: category, description, priority (required)
- IMMEDIATELY prompt for submission when ready
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import os
import json
import logging

logger = logging.getLogger(__name__)


# ============================================================================
# OPENAI CONFIGURATION (PHASE C: PRIMARY)
# ============================================================================

OPENAI_ENABLED = False
_openai_client = None

try:
    from openai import OpenAI
    
    if os.environ.get("OPENAI_API_KEY"):
        _openai_client = OpenAI()
        OPENAI_ENABLED = True
        logger.info("OpenAI integration enabled as PRIMARY response generator")
    else:
        logger.info("OpenAI API key not found, using template-only responses")
except ImportError:
    logger.info("OpenAI package not installed, using template-only responses")


OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
OPENAI_TEMPERATURE = 0.3  # Lower for deterministic responses
OPENAI_MAX_TOKENS = 300   # Shorter responses


# ============================================================================
# TASK-DRIVEN LLM RESPONSE GENERATION
# ============================================================================

TASK_DRIVEN_PROMPT = """You are a friendly IT support assistant helping create a support ticket.

CURRENT STATE:
{state_context}

USER'S MESSAGE: "{user_message}"

YOUR TASK:
{task_instruction}

CRITICAL RULES:
1. Be friendly and natural - you're helping someone, not interrogating them
2. Acknowledge what they've told you before asking for more
3. Keep it brief (1-2 sentences)
4. If form is complete, enthusiastically offer to submit
5. Don't repeat yourself - if you just asked for something, don't ask again

{constraints}

Response:"""

# Task instructions based on state
TASK_ASK_FIELD = "The user has provided some information. Acknowledge it briefly, then naturally ask for: {field_name}"
TASK_PROMPT_SUBMIT = "Great! All required information is collected. Enthusiastically tell the user the ticket is ready and ask if they'd like to submit it."
TASK_ACKNOWLEDGE = "Acknowledge what the user provided. If more info is needed, ask for the NEXT missing field naturally."


def _build_llm_context(state: Dict[str, Any], field_labels: Dict[str, str]) -> str:
    """
    Build TASK-FOCUSED context string for the LLM.
    
    Shows:
    - What fields are collected
    - What fields are STILL NEEDED (from ticket_schema)
    - Whether form is ready to submit
    
    Args:
        state: Current global state
        field_labels: Field ID to label mapping
        
    Returns:
        Formatted context string
    """
    # Import schema
    from app.ticket_schema import REQUIRED_FIELDS, get_missing_required_fields, is_ticket_ready
    
    parts = []
    form_values = state.get("form_values", {})
    
    # Fields collected
    if form_values:
        collected = []
        for field_id, field_data in form_values.items():
            value = field_data.get("value") if isinstance(field_data, dict) else field_data
            if value:
                label = field_labels.get(field_id, field_id.replace("_", " ").title())
                # Truncate long values
                value_str = str(value)[:100] + "..." if len(str(value)) > 100 else str(value)
                collected.append(f"  ✓ {label}: {value_str}")
        if collected:
            parts.append("COLLECTED:\n" + "\n".join(collected))
    
    # Missing required fields - use authoritative schema
    missing = get_missing_required_fields(form_values)
    if missing:
        missing_labels = [field_labels.get(f, f.replace("_", " ").title()) for f in missing]
        parts.append("STILL NEEDED:\n  " + "\n  ".join([f"• {label}" for label in missing_labels]))
    
    # Form readiness
    if is_ticket_ready(form_values):
        parts.append("STATUS: ✓ READY TO SUBMIT - All required fields collected")
    else:
        parts.append(f"STATUS: Waiting for {len(missing)} more required field(s)")
    
    return "\n\n".join(parts) if parts else "No information collected yet"


def _build_llm_constraints(state: Dict[str, Any]) -> str:
    """
    Build STRICT constraints for LLM.
    
    These are NON-NEGOTIABLE rules the LLM MUST follow.
    
    Args:
        state: Current global state
        
    Returns:
        Constraint text
    """
    constraints = []
    
    # Import schema
    from app.ticket_schema import is_ticket_ready
    
    form_values = state.get("form_values", {})
    
    # Validation errors MUST be communicated
    validation_errors = state.get("validation_errors", {})
    if validation_errors:
        error_msgs = []
        for field_id, error_info in validation_errors.items():
            if error_info.get("error_type") == "format_invalid":
                error_msgs.append(f"- {error_info.get('field_label', field_id)}: {error_info.get('message', 'Invalid format')}")
        if error_msgs:
            constraints.append("VALIDATION ERRORS (must mention):\n" + "\n".join(error_msgs))
    
    # If form is complete, MUST prompt for submission
    if is_ticket_ready(form_values):
        constraints.append("MANDATORY: Tell user the ticket is ready and ask if they want to submit NOW.")
    
    # Never re-ask for filled fields
    filled_fields = [f for f, v in form_values.items() if v and (v.get("value") if isinstance(v, dict) else v)]
    if filled_fields:
        constraints.append(f"DO NOT ask about: {', '.join(filled_fields)} (already collected)")
    
    if constraints:
        return "CONSTRAINTS:\n" + "\n".join(constraints)
    return ""


def _generate_llm_response(
    user_message: str,
    conversation_history: List[Dict[str, Any]],
    state: Dict[str, Any],
    field_labels: Dict[str, str]
) -> Optional[str]:
    """
    Generate TASK-DRIVEN response using OpenAI.
    
    This is NOT conversational. It drives toward ticket completion.
    
    Args:
        user_message: User's last message
        conversation_history: Full conversation history
        state: Current global state
        field_labels: Field ID to label mapping
        
    Returns:
        Generated response or None if LLM unavailable
    """
    if not OPENAI_ENABLED or not _openai_client:
        return None
    
    try:
        # Import schema
        from app.ticket_schema import get_missing_required_fields, is_ticket_ready
        
        form_values = state.get("form_values", {})
        
        # Build context
        state_context = _build_llm_context(state, field_labels)
        constraints = _build_llm_constraints(state)
        
        # Determine task instruction based on state
        if is_ticket_ready(form_values):
            task_instruction = TASK_PROMPT_SUBMIT
        else:
            missing = get_missing_required_fields(form_values)
            if missing:
                next_field = missing[0]
                field_name = field_labels.get(next_field, next_field.replace("_", " ").title())
                task_instruction = TASK_ASK_FIELD.format(field_name=field_name)
            else:
                task_instruction = TASK_ACKNOWLEDGE
        
        prompt = TASK_DRIVEN_PROMPT.format(
            state_context=state_context,
            user_message=user_message,
            task_instruction=task_instruction,
            constraints=constraints
        )
        
        # Build messages - minimal history for efficiency
        messages = [{"role": "system", "content": prompt}]
        
        # Add only last 4 turns of conversation
        for turn in conversation_history[-4:]:
            role = turn.get("role", "user")
            content = turn.get("content", "")
            if content and role in ["user", "assistant"]:
                messages.append({"role": role, "content": content})
        
        # Ensure current message is included
        if user_message and (not conversation_history or 
                            conversation_history[-1].get("content") != user_message):
            messages.append({"role": "user", "content": user_message})
        
        response = _openai_client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=messages,
            temperature=OPENAI_TEMPERATURE,
            max_tokens=OPENAI_MAX_TOKENS
        )
        
        if response.choices and response.choices[0].message:
            return response.choices[0].message.content.strip()
        
        return None
        
    except Exception as e:
        logger.warning(f"LLM response generation failed: {e}")
        return None


def _generate_openai_ticket_summary(
    form_values: Dict[str, Any],
    field_labels: Dict[str, str]
) -> Optional[Dict[str, str]]:
    """
    Generate a human-readable ticket title and summary using OpenAI.
    
    PHASE A: This enhances ticket summaries with natural language.
    Output is READ-ONLY - assigned to assistant_message only.
    
    Args:
        form_values: Current form field values
        field_labels: Field ID to label mapping
        
    Returns:
        Dict with 'title' and 'summary' keys, or None if unavailable
    """
    if not OPENAI_ENABLED or not _openai_client:
        return None
    
    try:
        # Build form data description
        form_data_parts = []
        for field_id, field_data in form_values.items():
            value = field_data.get("value") if isinstance(field_data, dict) else field_data
            if value:
                label = field_labels.get(field_id, field_id.replace("_", " ").title())
                form_data_parts.append(f"- {label}: {value}")
        
        if not form_data_parts:
            return None
        
        form_data_str = "\n".join(form_data_parts)
        
        system_prompt = """Generate a brief ticket title and summary from the provided form data.
Return ONLY a JSON object with two keys: "title" and "summary".
- title: A short (5-10 word) title describing the issue
- summary: A 1-2 sentence summary of the request
Keep it professional and concise."""
        
        response = _openai_client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Form data:\n{form_data_str}"}
            ],
            temperature=0.3,  # Lower temperature for consistent formatting
            max_tokens=200
        )
        
        if response.choices and response.choices[0].message:
            import json
            content = response.choices[0].message.content.strip()
            # Try to parse as JSON
            try:
                # Handle potential markdown code blocks
                if content.startswith("```"):
                    content = content.split("```")[1]
                    if content.startswith("json"):
                        content = content[4:]
                return json.loads(content)
            except json.JSONDecodeError:
                # Fallback: extract title and summary from text
                return None
        
        return None
        
    except Exception as e:
        logger.warning(f"OpenAI ticket summary generation failed: {e}")
        return None


def _build_state_summary(state: Dict[str, Any], field_labels: Dict[str, str]) -> Dict[str, Any]:
    """
    Build a read-only summary of current state for OpenAI context.
    
    Args:
        state: Current global state
        field_labels: Field ID to label mapping
        
    Returns:
        Dict with state summary
    """
    summary = {}
    
    # Form values
    form_values = state.get("form_values", {})
    filled = []
    for field_id, field_data in form_values.items():
        value = field_data.get("value") if isinstance(field_data, dict) else field_data
        if value:
            filled.append(field_labels.get(field_id, field_id))
    summary["fields_filled"] = filled
    
    # Missing fields
    missing = state.get("missing_fields", [])
    summary["fields_missing"] = [field_labels.get(f, f) for f in missing]
    
    # Validation status
    summary["is_complete"] = state.get("is_form_valid", False)
    
    # Submission state
    summary["submission_state"] = state.get("submission_state", "idle")
    
    return summary


# ============================================================================
# RESPONSE TEMPLATES
# ============================================================================

TEMPLATES = {
    # Acknowledgment responses
    "info_received": "Thanks for that information! I've noted {fields_description}.",
    "info_received_simple": "Got it, thanks!",
    
    # Form progress
    "form_progress": "Great progress! {completed} of {total} required fields are filled.",
    "form_almost_complete": "Almost there! Just {missing_count} more field{s} needed.",
    "form_complete": "Excellent! All required fields are filled. You can review and submit when ready.",
    
    # Error responses
    "validation_error": "I noticed an issue with {field_label}: {error_message}",
    
    # KB responses
    "kb_result": "Here's what I found:\n\n{result}",
    "kb_no_result": "I couldn't find specific information about that. Could you provide more details?",
    "kb_offer_ticket": "I couldn't find a definitive answer to your question. Would you like me to create a support ticket for you?",
    "kb_partial_answer": "I found some information that might help, but if you need more assistance, I can create a support ticket.",
    
    # Confirmation
    "ready_to_submit": "Your form is complete! Would you like to submit it now?",
    
    # Fallback
    "generic_acknowledgment": "Thanks for your message. How else can I help?",
    
    # =========================================================================
    # PHASE 9: Submission Closure Templates
    # =========================================================================
    
    # Ready for submission
    "submission_ready": "You're all set! Please review your information before submitting.",
    "submission_ready_with_actions": "Your form is complete. You can submit now, or edit if needed.",
    
    # Review mode
    "reviewing": "Here's a summary of your submission. Please confirm everything looks correct.",
    
    # Pending submission
    "pending_submission": "Processing your submission...",
    
    # Cancelled
    "submission_cancelled": "Submission cancelled. Let me know if you need help with anything else.",
    
    # After edit command
    "edit_mode": "No problem. What would you like to change?",
    
    # Not ready (should not be primary message, just context)
    "not_ready_yet": "We still need a bit more information before submitting.",
    
    # =========================================================================
    # PHASE 10: Post-Submission & Summary Templates
    # =========================================================================
    
    # Submission confirmation
    "submission_success": "✓ Your request has been submitted successfully!",
    "submission_success_with_id": "✓ Your request has been submitted successfully!\n\n**Ticket ID:** {ticket_id}",
    
    # Ticket summary
    "ticket_summary_header": "**Submission Summary**\n",
    "ticket_summary_title": "**Title:** {title}\n",
    "ticket_summary_category": "**Category:** {category}\n",
    "ticket_summary_description": "**Description:** {description}\n",
    
    # Next steps
    "next_steps": "\n**What happens next:**\n• Our team will review your request\n• You'll receive updates via email\n• Expected response time: 1-2 business days",
    
    # Continue conversation
    "continue_after_submit": "\n\nWould you like help with anything else?",
    "start_new_request": "I'm ready to help with a new request whenever you are.",
    
    # Thank you
    "thank_you": "Thank you for reaching out!",
}


# ============================================================================
# RESPONSE COMPOSITION
# ============================================================================

def _format_fields_description(field_ids: List[str], field_labels: Dict[str, str]) -> str:
    """Format a human-readable description of fields."""
    if not field_ids:
        return "your information"
    
    labels = [field_labels.get(fid, fid) for fid in field_ids]
    
    if len(labels) == 1:
        return f"your {labels[0].lower()}"
    elif len(labels) == 2:
        return f"your {labels[0].lower()} and {labels[1].lower()}"
    else:
        formatted = ", ".join(labels[:-1])
        return f"your {formatted.lower()}, and {labels[-1].lower()}"


def _build_acknowledgment_part(state: Dict[str, Any], field_labels: Dict[str, str]) -> Optional[str]:
    """
    Build acknowledgment for newly extracted fields.
    
    Returns:
        Acknowledgment string or None if nothing to acknowledge
    """
    # Check for recently extracted fields
    extraction_results = state.get("extraction_results", {})
    extracted_fields = extraction_results.get("extracted_fields", {})
    
    if not extracted_fields:
        return None
    
    # Get the field IDs that were extracted this turn
    field_ids = list(extracted_fields.keys())
    
    # Use simple acknowledgment for single obvious fields like email/phone
    if len(field_ids) == 1 and field_ids[0] in ["email", "phone"]:
        return TEMPLATES["info_received_simple"]
    
    # Build descriptive acknowledgment
    fields_description = _format_fields_description(field_ids, field_labels)
    return TEMPLATES["info_received"].format(fields_description=fields_description)


def _build_progress_part(state: Dict[str, Any]) -> Optional[str]:
    """
    Build form progress update.
    
    Returns:
        Progress string or None if not appropriate
    """
    validation_summary = state.get("validation_summary", {})
    
    total = validation_summary.get("total_required", 0)
    completed = validation_summary.get("completed_required", 0)
    missing = validation_summary.get("missing_count", 0)
    
    if total == 0:
        return None
    
    # Form is complete
    if missing == 0:
        return TEMPLATES["form_complete"]
    
    # Almost complete (1-2 fields left)
    if missing <= 2:
        s = "s" if missing > 1 else ""
        return TEMPLATES["form_almost_complete"].format(missing_count=missing, s=s)
    
    # Partial progress (only show after some fields are filled)
    if completed > 0:
        return TEMPLATES["form_progress"].format(completed=completed, total=total)
    
    return None


def _build_validation_error_part(state: Dict[str, Any]) -> Optional[str]:
    """
    Build validation error messages.
    
    Returns:
        Error string or None if no errors
    """
    validation_errors = state.get("validation_errors", {})
    
    if not validation_errors:
        return None
    
    # Only report format errors (not missing field errors - those become questions)
    format_errors = []
    for field_id, error_info in validation_errors.items():
        if error_info.get("error_type") == "format_invalid":
            format_errors.append(TEMPLATES["validation_error"].format(
                field_label=error_info.get("field_label", field_id),
                error_message=error_info.get("message", "Invalid format")
            ))
    
    if format_errors:
        return "\n".join(format_errors)
    
    return None


def _build_question_part(state: Dict[str, Any]) -> Optional[str]:
    """
    Get the pending question from missing_field_inquiry.
    
    Returns:
        Question string or None
    """
    return state.get("pending_question")


def _build_kb_result_part(state: Dict[str, Any]) -> Optional[str]:
    """
    Format KB handler results.
    
    Returns:
        Formatted KB result or None
    """
    kb_results = state.get("kb_results", {})
    
    if not kb_results:
        return None
    
    result_text = kb_results.get("result")
    
    if result_text:
        return TEMPLATES["kb_result"].format(result=result_text)
    
    return None


# ============================================================================
# PHASE 9: SUBMISSION CLOSURE MESSAGING
# ============================================================================

def _build_submission_closure_part(state: Dict[str, Any]) -> Optional[str]:
    """
    Build closure messaging based on submission state.
    
    PHASE 9 EXTENSION:
    Handles end-of-flow messaging when submission workflow is active.
    
    Args:
        state: Current global state
        
    Returns:
        Closure message string or None if not in closure flow
    """
    submission_state = state.get("submission_state", "idle")
    ready_for_submission = state.get("ready_for_submission", False)
    last_command = state.get("last_user_command", "")
    
    # Handle specific submission states
    if submission_state == "cancelled":
        return TEMPLATES["submission_cancelled"]
    
    if submission_state == "pending_submission":
        return TEMPLATES["pending_submission"]
    
    if submission_state == "reviewing":
        return TEMPLATES["reviewing"]
    
    if submission_state == "editing" or last_command == "edit":
        return TEMPLATES["edit_mode"]
    
    # If ready but not in specific state, offer options
    if ready_for_submission and submission_state == "idle":
        # Only show this if we haven't just shown progress
        extraction_results = state.get("extraction_results", {})
        if not extraction_results.get("extracted_fields"):
            return TEMPLATES["submission_ready_with_actions"]
    
    return None


def _should_skip_normal_flow(state: Dict[str, Any]) -> bool:
    """
    Determine if we should skip normal response flow for closure messaging.
    
    Args:
        state: Current global state
        
    Returns:
        True if closure messaging should take priority
    """
    submission_state = state.get("submission_state", "idle")
    last_command = state.get("last_user_command", "")
    
    # These states have dedicated messaging
    priority_states = ["cancelled", "pending_submission", "reviewing", "submitted"]
    
    if submission_state in priority_states:
        return True
    
    # Edit command takes priority
    if last_command == "edit":
        return True
    
    return False


# ============================================================================
# PHASE 10: TICKET SUMMARY & POST-SUBMISSION
# ============================================================================

def _generate_ticket_summary(state: Dict[str, Any], field_labels: Dict[str, str]) -> Optional[str]:
    """
    Generate a human-readable ticket summary.
    
    PHASE 10/A IMPLEMENTATION:
    Creates clean summary of submitted data for confirmation.
    Uses OpenAI to generate intelligent title/summary when available.
    
    Args:
        state: Current global state
        field_labels: Mapping of field_id to label
        
    Returns:
        Formatted summary string or None
    """
    form_values = state.get("form_values", {})
    
    if not form_values:
        return None
    
    parts = [TEMPLATES["ticket_summary_header"]]
    
    # Extract key fields for summary
    def get_value(field_id: str) -> Optional[str]:
        field_data = form_values.get(field_id, {})
        if isinstance(field_data, dict):
            return field_data.get("value")
        return field_data
    
    # =========================================================================
    # PHASE A: Try OpenAI-enhanced title/summary first
    # =========================================================================
    openai_summary = _generate_openai_ticket_summary(form_values, field_labels)
    
    if openai_summary:
        # Use OpenAI-generated title
        if openai_summary.get("title"):
            parts.append(TEMPLATES["ticket_summary_title"].format(title=openai_summary["title"]))
    else:
        # Fallback: Use description first line or name as title
        description = get_value("description")
        if description:
            title = description.split('.')[0][:50]
            if len(description.split('.')[0]) > 50:
                title += "..."
            parts.append(TEMPLATES["ticket_summary_title"].format(title=title))
    
    # Category if available
    category = get_value("category")
    if category:
        parts.append(TEMPLATES["ticket_summary_category"].format(category=category.title()))
    
    # Show other key fields
    key_fields = ["name", "email", "phone", "device_id", "location"]
    for field_id in key_fields:
        value = get_value(field_id)
        if value:
            label = field_labels.get(field_id, field_id.replace("_", " ").title())
            parts.append(f"**{label}:** {value}\n")
    
    # Description / Summary
    if openai_summary and openai_summary.get("summary"):
        # Use OpenAI-generated summary
        parts.append(f"\n**Summary:**\n{openai_summary['summary']}")
    else:
        # Fallback: truncated description
        description = get_value("description")
        if description:
            desc_display = description[:200]
            if len(description) > 200:
                desc_display += "..."
            parts.append(f"\n**Issue:**\n{desc_display}")
    
    return "".join(parts)


def _build_post_submission_message(state: Dict[str, Any], field_labels: Dict[str, str]) -> Optional[str]:
    """
    Build post-submission confirmation message.
    
    PHASE 10 IMPLEMENTATION:
    Generates confirmation, summary, and next-steps after submission.
    
    Args:
        state: Current global state
        field_labels: Mapping of field_id to label
        
    Returns:
        Formatted post-submission message or None
    """
    submission_state = state.get("submission_state", "idle")
    
    if submission_state != "submitted":
        return None
    
    parts = []
    
    # Success message - check both places for ticket_id
    ticket_id = state.get("ticket_id")
    if not ticket_id:
        submission_result = state.get("submission_result", {})
        ticket_id = submission_result.get("ticket_id")
    
    if ticket_id:
        parts.append(TEMPLATES["submission_success_with_id"].format(ticket_id=ticket_id))
    else:
        parts.append(TEMPLATES["submission_success"])
    
    # Add summary
    summary = _generate_ticket_summary(state, field_labels)
    if summary:
        parts.append("\n\n" + summary)
    
    # Next steps
    parts.append(TEMPLATES["next_steps"])
    
    # Thank you and continue
    parts.append("\n\n" + TEMPLATES["thank_you"])
    parts.append(TEMPLATES["continue_after_submit"])
    
    return "".join(parts)


def _build_reviewing_message(state: Dict[str, Any], field_labels: Dict[str, str]) -> Optional[str]:
    """
    Build review/preview message with ticket summary.
    
    Args:
        state: Current global state
        field_labels: Mapping of field_id to label
        
    Returns:
        Formatted review message or None
    """
    submission_state = state.get("submission_state", "idle")
    
    if submission_state != "reviewing":
        return None
    
    parts = [TEMPLATES["reviewing"]]
    
    # Add summary
    summary = _generate_ticket_summary(state, field_labels)
    if summary:
        parts.append("\n\n" + summary)
    
    parts.append("\n\nType **submit** to confirm, or **edit** to make changes.")
    
    return "".join(parts)


# ============================================================================
# PHASE 11: KB RESPONSE HANDLING
# ============================================================================

def _build_kb_response_part(state: Dict[str, Any]) -> Optional[str]:
    """
    Build KB response - MANDATORY for questions and problem statements.
    
    STATE-OF-THE-ART: After KB response, ask "Did this help?" to confirm resolution.
    
    CRITICAL: When user asks a question or describes a problem, we MUST use KB.
    If KB has no answer, we say "I don't have that information."
    We NEVER let the LLM hallucinate answers.
    
    Args:
        state: Current global state
        
    Returns:
        Formatted KB response with escalation confirmation prompt, or None
    """
    kb_results = state.get("kb_results", {})
    current_intent = state.get("current_intent", "")
    pending_escalation_confirmation = state.get("pending_escalation_confirmation", False)
    
    # If we're waiting for escalation confirmation, don't show KB response again
    if pending_escalation_confirmation:
        return None
    
    # If this was a question or problem statement intent, we MUST provide KB-based answer
    if current_intent in ("question", "problem_statement"):
        if not kb_results:
            # No KB results - be honest
            return "I don't have specific information about that. Would you like to create a support ticket for help?"
        
        answer = kb_results.get("answer") or kb_results.get("result")
        kb_resolved = kb_results.get("kb_resolved", False)
        
        if answer:
            # STATE-OF-THE-ART: Always ask "Did this help?" after KB response
            kb_response_text = TEMPLATES["kb_result"].format(result=answer)
            
            # Add escalation confirmation prompt
            if kb_resolved:
                # High confidence answer - still ask for confirmation
                escalation_prompt = "\n\n**Did this information resolve your issue?** (Yes/No)"
            else:
                # Partial or low confidence - more explicit escalation offer
                escalation_prompt = "\n\n**Did this help?** If not, I can help you create a support ticket. (Yes/No)"
            
            return kb_response_text + escalation_prompt
        
        # KB searched but found nothing useful
        return "I couldn't find specific information about that in my knowledge base. Would you like to create a support ticket?"
    
    # Non-question/problem intents - normal KB handling
    if not kb_results:
        return None
    
    answer = kb_results.get("answer") or kb_results.get("result")
    kb_resolved = kb_results.get("kb_resolved", False)
    offer_escalation = kb_results.get("offer_escalation", False)
    offer_ticket = kb_results.get("offer_ticket", False)
    
    if kb_resolved and answer:
        # Add escalation confirmation even for resolved answers
        return TEMPLATES["kb_result"].format(result=answer) + "\n\n**Did this information resolve your issue?** (Yes/No)"
    
    if answer and (offer_escalation or offer_ticket):
        partial_response = TEMPLATES["kb_result"].format(result=answer)
        return partial_response + "\n\n**Did this help?** If not, I can help you create a support ticket. (Yes/No)"
    
    if offer_escalation or offer_ticket:
        return TEMPLATES["kb_offer_ticket"]
    
    return None


# ============================================================================
# MAIN RESPONSE GENERATOR (PHASE C: LLM PRIMARY)
# ============================================================================

def response_generator(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    THE PRIMARY CONVERSATIONAL BRAIN - generates natural language responses.
    
    PHASE C TRANSFORMATION:
    This node is now the CONVERSATIONAL AUTHORITY.
    - LLM is called on EVERY turn (not just fallback)
    - LLM decides how to phrase responses
    - LLM decides whether to ask for info now or acknowledge first
    - Templates are FALLBACK only (when OpenAI unavailable)
    
    DETERMINISTIC PRIORITIES (handled before LLM):
    1. Post-submission confirmation (ticket created - deterministic)
    2. Review mode summary (showing data before submit - deterministic)
    3. KB results (knowledge base answered question)
    
    LLM HANDLES (after deterministic priorities):
    - All conversational responses
    - Deciding when/how to ask for missing fields
    - Acknowledging user input naturally
    - Balancing progress updates with conversation flow
    
    READS:
    - Full conversation history
    - missing_fields_context (from missing_field_inquiry)
    - validation_errors (must be communicated)
    - extraction_results (what was just extracted)
    - form_schema (field labels)
    
    GENERATES:
    - assistant_message: The complete response
    
    Args:
        state: Current global state
        
    Returns:
        Updated global state with assistant_message
    """
    form_schema = state.get("form_schema", {})
    
    # Build field label lookup
    field_labels = {}
    for field in form_schema.get("required_fields", []):
        field_labels[field["field_id"]] = field.get("label", field["field_id"])
    for field in form_schema.get("optional_fields", []):
        field_labels[field["field_id"]] = field.get("label", field["field_id"])
    
    submission_state = state.get("submission_state", "idle")
    
    # =========================================================================
    # DETERMINISTIC PRIORITY 1: Post-submission confirmation
    # (This MUST be deterministic - actual ticket created)
    # =========================================================================
    if submission_state == "submitted":
        post_sub_msg = _build_post_submission_message(state, field_labels)
        if post_sub_msg:
            updated_state = state.copy()
            updated_state["assistant_message"] = post_sub_msg
            updated_state["response_generated_at"] = datetime.now().isoformat()
            updated_state["extraction_results"] = {}
            updated_state["kb_results"] = {}
            return updated_state
    
    # =========================================================================
    # DETERMINISTIC PRIORITY 2: Review mode (showing summary before submit)
    # =========================================================================
    if submission_state == "reviewing":
        review_msg = _build_reviewing_message(state, field_labels)
        if review_msg:
            updated_state = state.copy()
            updated_state["assistant_message"] = review_msg
            updated_state["response_generated_at"] = datetime.now().isoformat()
            updated_state["extraction_results"] = {}
            updated_state["kb_results"] = {}
            return updated_state
    
    # =========================================================================
    # DETERMINISTIC PRIORITY 3: Submission flow states (cancelled, pending, etc.)
    # =========================================================================
    if _should_skip_normal_flow(state):
        closure_msg = _build_submission_closure_part(state)
        if closure_msg:
            updated_state = state.copy()
            updated_state["assistant_message"] = closure_msg
            updated_state["response_generated_at"] = datetime.now().isoformat()
            updated_state["extraction_results"] = {}
            updated_state["kb_results"] = {}
            return updated_state
    
    # =========================================================================
    # DETERMINISTIC PRIORITY 4: Resolution/Escalation confirmation responses
    # =========================================================================
    resolution_confirmed = state.get("resolution_confirmed", False)
    escalation_confirmed = state.get("escalation_confirmed", False)
    
    if resolution_confirmed:
        # User confirmed KB resolved their issue - graceful closure
        updated_state = state.copy()
        updated_state["assistant_message"] = "Great! I'm glad I could help. If you need anything else, feel free to ask!"
        updated_state["response_generated_at"] = datetime.now().isoformat()
        updated_state["pending_escalation_confirmation"] = False
        updated_state["kb_results"] = {}
        return updated_state
    
    if escalation_confirmed:
        # User confirmed escalation needed - transition to ticket creation
        # Don't generate response here - let normal flow handle ticket creation
        # Just clear the escalation confirmation flag
        updated_state = state.copy()
        updated_state["pending_escalation_confirmation"] = False
        # Continue to normal flow to start ticket creation
    
    # =========================================================================
    # DETERMINISTIC PRIORITY 5: KB responses (factual answers)
    # =========================================================================
    kb_response = _build_kb_response_part(state)
    if kb_response:
        kb_results = state.get("kb_results", {})
        # Always show KB response and ask for confirmation
        # Don't skip even if kb_resolved - we still need user confirmation
        updated_state = state.copy()
        updated_state["assistant_message"] = kb_response
        updated_state["response_generated_at"] = datetime.now().isoformat()
        # Keep kb_results for escalation_gate to process
        return updated_state
    
    # =========================================================================
    # PHASE C: LLM PRIMARY RESPONSE
    # LLM is the conversational brain for all non-deterministic responses
    # =========================================================================
    
    last_user_message = state.get("last_user_message", "")
    messages = state.get("messages", [])
    
    # Try LLM response first (PRIMARY, not fallback)
    llm_response = _generate_llm_response(
        user_message=last_user_message,
        conversation_history=messages,
        state=state,
        field_labels=field_labels
    )
    
    if llm_response:
        # LLM generated a response - use it
        # If KB had partial answer, prepend it
        if kb_response:
            assistant_message = kb_response + "\n\n" + llm_response
        else:
            assistant_message = llm_response
        
        # Track if LLM asked about a field (for inquiry history)
        suggested_field = state.get("suggested_next_field")
        if suggested_field:
            # Import helper to mark field as asked
            from app.nodes.missing_field_inquiry import mark_field_as_asked
            # We don't actually call it here - the field isn't necessarily asked
            # The LLM decides whether to ask. We'd need NLU to detect if it did.
            # For now, rely on extraction results to track what's been addressed.
            pass
    else:
        # =====================================================================
        # TEMPLATE FALLBACK (when OpenAI unavailable)
        # =====================================================================
        parts = []
        
        # KB response if any
        if kb_response:
            parts.append(kb_response)
        
        # Acknowledgment
        ack = _build_acknowledgment_part(state, field_labels)
        if ack:
            parts.append(ack)
        
        # Validation errors
        errors = _build_validation_error_part(state)
        if errors:
            parts.append(errors)
        
        # Progress
        is_form_valid = state.get("is_form_valid", False)
        extraction_results = state.get("extraction_results", {})
        progress = _build_progress_part(state)
        if progress and (is_form_valid or extraction_results.get("extracted_fields")):
            parts.append(progress)
        
        # Question for missing field (legacy pending_question support)
        question = state.get("pending_question")
        if question:
            parts.append(question)
        elif not is_form_valid:
            # No pending_question but form incomplete - generate one
            suggested = state.get("suggested_next_field")
            if suggested:
                label = field_labels.get(suggested, suggested)
                parts.append(f"Could you please provide your {label.lower()}?")
        
        # Closure messaging
        closure_msg = _build_submission_closure_part(state)
        if closure_msg and is_form_valid:
            parts.append(closure_msg)
        
        if parts:
            assistant_message = " ".join(parts)
        else:
            assistant_message = TEMPLATES["generic_acknowledgment"]
    
    # Build updated state
    updated_state = state.copy()
    updated_state["assistant_message"] = assistant_message
    updated_state["response_generated_at"] = datetime.now().isoformat()
    
    # Clear transient results
    updated_state["extraction_results"] = {}
    updated_state["kb_results"] = {}
    
    return updated_state

