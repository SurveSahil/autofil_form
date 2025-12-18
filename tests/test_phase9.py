"""
Test Suite for Phase 9: Submission Readiness & UI Signals

Tests:
- Submission readiness determination (DETERMINISTIC)
- Allowed actions based on state
- UI hint generation
- User command processing
- Response generator closure messaging
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from datetime import datetime
from app.nodes.submission_controller import (
    submission_controller,
    _check_submission_readiness,
    _determine_allowed_actions,
    _generate_ui_hints,
    _extract_user_command,
    _process_user_command,
    COMMAND_SUBMIT,
    COMMAND_CANCEL,
    COMMAND_EDIT,
    COMMAND_REVIEW,
    VIEW_CHAT,
    VIEW_FORM,
    VIEW_PREVIEW,
    VIEW_CONFIRMATION,
)
from app.nodes.response_generator import (
    response_generator,
    _build_submission_closure_part,
    _should_skip_normal_flow,
)


# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture
def incomplete_state():
    """State with missing required fields."""
    return {
        "is_form_valid": False,
        "missing_required_fields": ["name", "email"],
        "validation_errors": {},
        "form_values": {},
        "submission_state": "idle",
        "classification": {},
    }


@pytest.fixture
def valid_complete_state():
    """State with all required fields filled and valid."""
    return {
        "is_form_valid": True,
        "missing_required_fields": [],
        "validation_errors": {},
        "form_values": {
            "name": {"value": "John Doe"},
            "email": {"value": "john@example.com"},
            "description": {"value": "This is my detailed issue description"},
        },
        "submission_state": "idle",
        "classification": {},
        "form_schema": {
            "required_fields": [
                {"field_id": "name", "label": "Name"},
                {"field_id": "email", "label": "Email"},
                {"field_id": "description", "label": "Description"},
            ],
            "optional_fields": [],
        },
    }


@pytest.fixture
def state_with_validation_errors():
    """State with validation errors."""
    return {
        "is_form_valid": False,
        "missing_required_fields": [],
        "validation_errors": {
            "email": {"error_type": "format_invalid", "message": "Invalid email"}
        },
        "form_values": {
            "name": {"value": "John Doe"},
            "email": {"value": "invalid-email"},
        },
        "submission_state": "idle",
        "classification": {},
    }


# ============================================================================
# UNIT TESTS: Readiness Determination
# ============================================================================

class TestSubmissionReadiness:
    """Tests for _check_submission_readiness function."""
    
    def test_not_ready_when_form_invalid(self, incomplete_state):
        """Should return False when is_form_valid is False."""
        result = _check_submission_readiness(incomplete_state)
        assert result is False
    
    def test_not_ready_when_missing_fields(self):
        """Should return False when missing_required_fields is not empty."""
        state = {
            "is_form_valid": True,  # Even if marked valid
            "missing_required_fields": ["email"],
            "validation_errors": {},
        }
        result = _check_submission_readiness(state)
        assert result is False
    
    def test_not_ready_when_validation_errors(self):
        """Should return False when validation_errors exist."""
        state = {
            "is_form_valid": True,
            "missing_required_fields": [],
            "validation_errors": {"email": {"error": "invalid"}},
        }
        result = _check_submission_readiness(state)
        assert result is False
    
    def test_ready_when_all_conditions_met(self, valid_complete_state):
        """Should return True when all conditions are met."""
        result = _check_submission_readiness(valid_complete_state)
        assert result is True
    
    def test_all_three_conditions_required(self):
        """All three conditions must be true simultaneously."""
        # Missing any one should fail
        states = [
            {"is_form_valid": False, "missing_required_fields": [], "validation_errors": {}},
            {"is_form_valid": True, "missing_required_fields": ["x"], "validation_errors": {}},
            {"is_form_valid": True, "missing_required_fields": [], "validation_errors": {"x": {}}},
        ]
        for state in states:
            assert _check_submission_readiness(state) is False


# ============================================================================
# UNIT TESTS: Allowed Actions
# ============================================================================

class TestAllowedActions:
    """Tests for _determine_allowed_actions function."""
    
    def test_not_ready_actions(self):
        """Should return continue_chat when not ready."""
        result = _determine_allowed_actions(
            ready_for_submission=False,
            submission_state="idle",
            user_command=""
        )
        assert result == ["continue_chat"]
    
    def test_ready_actions(self):
        """Should return full action set when ready."""
        result = _determine_allowed_actions(
            ready_for_submission=True,
            submission_state="idle",
            user_command=""
        )
        assert "review" in result
        assert "submit" in result
        assert "edit" in result
        assert "cancel" in result
    
    def test_after_cancel_actions(self):
        """Should return limited actions after cancel."""
        result = _determine_allowed_actions(
            ready_for_submission=True,
            submission_state="cancelled",
            user_command=""
        )
        assert "continue_chat" in result
        assert "start_over" in result
        assert "submit" not in result
    
    def test_after_submit_actions(self):
        """Should return post-submission actions."""
        result = _determine_allowed_actions(
            ready_for_submission=True,
            submission_state="submitted",
            user_command=""
        )
        assert "start_new" in result
        assert "view_confirmation" in result


# ============================================================================
# UNIT TESTS: UI Hints
# ============================================================================

class TestUIHints:
    """Tests for _generate_ui_hints function."""
    
    def test_chat_view_when_not_ready(self):
        """Should suggest chat view when not ready."""
        hints = _generate_ui_hints(
            ready_for_submission=False,
            submission_state="idle",
            user_command="",
            missing_fields=["name"],
            validation_errors={}
        )
        assert hints["suggested_view"] == VIEW_CHAT
        assert hints["show_submit_button"] is False
    
    def test_form_view_when_ready(self):
        """Should suggest form view when ready."""
        hints = _generate_ui_hints(
            ready_for_submission=True,
            submission_state="idle",
            user_command="",
            missing_fields=[],
            validation_errors={}
        )
        assert hints["suggested_view"] == VIEW_FORM
        assert hints["show_submit_button"] is True
    
    def test_preview_view_when_reviewing(self):
        """Should suggest preview view when reviewing."""
        hints = _generate_ui_hints(
            ready_for_submission=True,
            submission_state="reviewing",
            user_command="",
            missing_fields=[],
            validation_errors={}
        )
        assert hints["suggested_view"] == VIEW_PREVIEW
        assert hints["show_submit_button"] is True
    
    def test_confirmation_view_after_submit(self):
        """Should suggest confirmation view after submission."""
        hints = _generate_ui_hints(
            ready_for_submission=True,
            submission_state="submitted",
            user_command="",
            missing_fields=[],
            validation_errors={}
        )
        assert hints["suggested_view"] == VIEW_CONFIRMATION
        assert hints["show_submit_button"] is False
    
    def test_highlights_error_fields(self):
        """Should highlight fields with validation errors."""
        hints = _generate_ui_hints(
            ready_for_submission=False,
            submission_state="idle",
            user_command="",
            missing_fields=[],
            validation_errors={"email": {"error": "invalid"}}
        )
        assert "email" in hints["highlight_fields"]
    
    def test_highlights_missing_fields(self):
        """Should highlight missing required fields."""
        hints = _generate_ui_hints(
            ready_for_submission=False,
            submission_state="idle",
            user_command="",
            missing_fields=["name", "email"],
            validation_errors={}
        )
        assert "name" in hints["highlight_fields"]
        assert "email" in hints["highlight_fields"]
    
    def test_limits_highlighted_fields(self):
        """Should limit highlighted fields to avoid clutter."""
        hints = _generate_ui_hints(
            ready_for_submission=False,
            submission_state="idle",
            user_command="",
            missing_fields=["a", "b", "c", "d", "e"],  # 5 fields
            validation_errors={}
        )
        # Should only include first 3
        assert len(hints["highlight_fields"]) <= 3


# ============================================================================
# UNIT TESTS: User Command Extraction
# ============================================================================

class TestUserCommandExtraction:
    """Tests for _extract_user_command function."""
    
    def test_extracts_submit_command(self):
        """Should extract submit command."""
        state = {"classification": {"type": "COMMAND", "command": "submit"}}
        assert _extract_user_command(state) == COMMAND_SUBMIT
    
    def test_extracts_cancel_command(self):
        """Should extract cancel command."""
        state = {"classification": {"type": "COMMAND", "command": "cancel"}}
        assert _extract_user_command(state) == COMMAND_CANCEL
    
    def test_maps_send_to_submit(self):
        """Should map 'send' to submit command."""
        state = {"classification": {"type": "COMMAND", "command": "send"}}
        assert _extract_user_command(state) == COMMAND_SUBMIT
    
    def test_maps_done_to_submit(self):
        """Should map 'done' to submit command."""
        state = {"classification": {"type": "COMMAND", "command": "done"}}
        assert _extract_user_command(state) == COMMAND_SUBMIT
    
    def test_ignores_non_command_types(self):
        """Should return empty string for non-COMMAND types."""
        state = {"classification": {"type": "INFORMATION", "command": "submit"}}
        assert _extract_user_command(state) == ""
    
    def test_returns_empty_for_unknown_command(self):
        """Should return empty for unknown commands."""
        state = {"classification": {"type": "COMMAND", "command": "unknown"}}
        assert _extract_user_command(state) == ""


# ============================================================================
# UNIT TESTS: Command Processing
# ============================================================================

class TestCommandProcessing:
    """Tests for _process_user_command function."""
    
    def test_cancel_always_works(self):
        """Cancel should work regardless of readiness."""
        result = _process_user_command(
            command=COMMAND_CANCEL,
            current_submission_state="idle",
            ready_for_submission=False
        )
        assert result == "cancelled"
    
    def test_submit_requires_readiness(self):
        """Submit should only work when ready."""
        # Not ready
        result = _process_user_command(
            command=COMMAND_SUBMIT,
            current_submission_state="idle",
            ready_for_submission=False
        )
        assert result == "idle"  # No change
        
        # Ready
        result = _process_user_command(
            command=COMMAND_SUBMIT,
            current_submission_state="idle",
            ready_for_submission=True
        )
        assert result == "pending_submission"
    
    def test_review_requires_readiness(self):
        """Review should only work when ready."""
        # Not ready
        result = _process_user_command(
            command=COMMAND_REVIEW,
            current_submission_state="idle",
            ready_for_submission=False
        )
        assert result == "idle"
        
        # Ready
        result = _process_user_command(
            command=COMMAND_REVIEW,
            current_submission_state="idle",
            ready_for_submission=True
        )
        assert result == "reviewing"
    
    def test_edit_always_works(self):
        """Edit should work regardless of state."""
        result = _process_user_command(
            command=COMMAND_EDIT,
            current_submission_state="reviewing",
            ready_for_submission=True
        )
        assert result == "editing"
    
    def test_no_command_preserves_state(self):
        """Empty command should preserve current state."""
        result = _process_user_command(
            command="",
            current_submission_state="reviewing",
            ready_for_submission=True
        )
        assert result == "reviewing"


# ============================================================================
# INTEGRATION TESTS: Submission Controller
# ============================================================================

class TestSubmissionController:
    """Integration tests for the submission_controller node."""
    
    def test_incomplete_form_not_ready(self, incomplete_state):
        """Incomplete form should not be ready for submission."""
        result = submission_controller(incomplete_state)
        
        assert result["ready_for_submission"] is False
        assert result["allowed_actions"] == ["continue_chat"]
        assert result["ui_hint"]["show_submit_button"] is False
    
    def test_complete_form_ready(self, valid_complete_state):
        """Complete valid form should be ready."""
        result = submission_controller(valid_complete_state)
        
        assert result["ready_for_submission"] is True
        assert "submit" in result["allowed_actions"]
        assert result["ui_hint"]["show_submit_button"] is True
    
    def test_validation_errors_block_submission(self, state_with_validation_errors):
        """Validation errors should block submission."""
        result = submission_controller(state_with_validation_errors)
        
        assert result["ready_for_submission"] is False
        assert "email" in result["ui_hint"]["highlight_fields"]
    
    def test_submit_command_transitions_state(self, valid_complete_state):
        """Submit command should transition to pending_submission."""
        state = valid_complete_state.copy()
        state["classification"] = {"type": "COMMAND", "command": "submit"}
        
        result = submission_controller(state)
        
        assert result["submission_state"] == "pending_submission"
    
    def test_cancel_command_transitions_state(self, valid_complete_state):
        """Cancel command should transition to cancelled."""
        state = valid_complete_state.copy()
        state["classification"] = {"type": "COMMAND", "command": "cancel"}
        
        result = submission_controller(state)
        
        assert result["submission_state"] == "cancelled"
    
    def test_submission_summary_documents_blockers(self, incomplete_state):
        """Should document why form is not ready."""
        result = submission_controller(incomplete_state)
        
        summary = result["submission_summary"]
        assert summary["ready"] is False
        assert any("missing_fields" in b for b in summary["blockers"])
    
    def test_preserves_existing_state(self, valid_complete_state):
        """Should preserve existing state fields."""
        result = submission_controller(valid_complete_state)
        
        assert "form_values" in result
        assert result["form_values"] == valid_complete_state["form_values"]


# ============================================================================
# TESTS: Response Generator Closure Messaging
# ============================================================================

class TestClosureMessaging:
    """Tests for Phase 9 closure messaging in response generator."""
    
    def test_cancelled_message(self):
        """Should generate cancelled message."""
        state = {"submission_state": "cancelled"}
        msg = _build_submission_closure_part(state)
        assert "cancelled" in msg.lower()
    
    def test_reviewing_message(self):
        """Should generate reviewing message."""
        state = {"submission_state": "reviewing"}
        msg = _build_submission_closure_part(state)
        assert msg is not None
    
    def test_pending_submission_message(self):
        """Should generate pending submission message."""
        state = {"submission_state": "pending_submission"}
        msg = _build_submission_closure_part(state)
        assert "processing" in msg.lower() or "submission" in msg.lower()
    
    def test_edit_mode_message(self):
        """Should generate edit mode message."""
        state = {"submission_state": "editing", "last_user_command": "edit"}
        msg = _build_submission_closure_part(state)
        assert "change" in msg.lower() or "edit" in msg.lower() or "what" in msg.lower()
    
    def test_ready_offers_actions(self):
        """Should offer actions when ready but idle."""
        state = {
            "submission_state": "idle",
            "ready_for_submission": True,
            "extraction_results": {},
        }
        msg = _build_submission_closure_part(state)
        assert "submit" in msg.lower() or "edit" in msg.lower()
    
    def test_no_message_when_not_ready(self):
        """Should not generate closure message when not ready."""
        state = {
            "submission_state": "idle",
            "ready_for_submission": False,
        }
        msg = _build_submission_closure_part(state)
        assert msg is None


class TestSkipNormalFlow:
    """Tests for _should_skip_normal_flow function."""
    
    def test_skips_for_cancelled(self):
        """Should skip normal flow when cancelled."""
        assert _should_skip_normal_flow({"submission_state": "cancelled"}) is True
    
    def test_skips_for_pending_submission(self):
        """Should skip normal flow when pending submission."""
        assert _should_skip_normal_flow({"submission_state": "pending_submission"}) is True
    
    def test_skips_for_reviewing(self):
        """Should skip normal flow when reviewing."""
        assert _should_skip_normal_flow({"submission_state": "reviewing"}) is True
    
    def test_skips_for_edit_command(self):
        """Should skip normal flow for edit command."""
        assert _should_skip_normal_flow({"submission_state": "idle", "last_user_command": "edit"}) is True
    
    def test_no_skip_for_idle(self):
        """Should not skip for idle state without command."""
        assert _should_skip_normal_flow({"submission_state": "idle", "last_user_command": ""}) is False


class TestResponseGeneratorIntegration:
    """Integration tests for response_generator with Phase 9."""
    
    def test_closure_message_on_cancel(self):
        """Should generate closure message on cancel."""
        state = {
            "submission_state": "cancelled",
            "form_schema": {"required_fields": [], "optional_fields": []},
        }
        result = response_generator(state)
        
        assert "cancelled" in result["assistant_message"].lower()
    
    def test_closure_message_on_review(self):
        """Should generate review message."""
        state = {
            "submission_state": "reviewing",
            "form_schema": {"required_fields": [], "optional_fields": []},
        }
        result = response_generator(state)
        
        assert result["assistant_message"] is not None
    
    def test_ready_message_without_questions(self, valid_complete_state):
        """Should show ready message when no pending questions."""
        state = valid_complete_state.copy()
        state["ready_for_submission"] = True
        state["pending_question"] = None
        state["extraction_results"] = {}
        state["validation_summary"] = {"total_required": 3, "completed_required": 3, "missing_count": 0}
        
        result = response_generator(state)
        
        # Should mention ready/submit/complete
        msg = result["assistant_message"].lower()
        assert "submit" in msg or "complete" in msg or "ready" in msg


# ============================================================================
# END-TO-END TESTS
# ============================================================================

class TestEndToEndFlow:
    """End-to-end tests for submission flow."""
    
    def test_full_submission_flow(self, valid_complete_state):
        """Test complete submission flow: idle -> review -> submit."""
        # Step 1: Check readiness (idle)
        state = submission_controller(valid_complete_state)
        assert state["ready_for_submission"] is True
        assert state["submission_state"] == "idle"
        
        # Step 2: User requests review
        state["classification"] = {"type": "COMMAND", "command": "review"}
        state = submission_controller(state)
        assert state["submission_state"] == "reviewing"
        
        # Step 3: User submits
        state["classification"] = {"type": "COMMAND", "command": "submit"}
        state = submission_controller(state)
        assert state["submission_state"] == "pending_submission"
    
    def test_cancel_flow(self, valid_complete_state):
        """Test cancel flow."""
        # Ready state
        state = submission_controller(valid_complete_state)
        assert state["ready_for_submission"] is True
        
        # User cancels
        state["classification"] = {"type": "COMMAND", "command": "cancel"}
        state = submission_controller(state)
        
        assert state["submission_state"] == "cancelled"
        assert "continue_chat" in state["allowed_actions"]
    
    def test_edit_flow(self, valid_complete_state):
        """Test edit flow."""
        # Ready state
        state = submission_controller(valid_complete_state)
        
        # User wants to edit
        state["classification"] = {"type": "COMMAND", "command": "edit"}
        state = submission_controller(state)
        
        assert state["submission_state"] == "editing"


# ============================================================================
# RUN TESTS
# ============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
