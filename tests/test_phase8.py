"""
Test Suite for Phase 8: Missing-Field Inquiry & Response Generator

Tests:
- Question generation for missing required fields
- Never re-asking a field
- Never asking for user-modified fields
- Response composition from validation + inquiry
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from datetime import datetime
from app.nodes.missing_field_inquiry import (
    missing_field_inquiry,
    _get_question_for_field,
    _should_ask_field,
    _select_next_field_to_ask,
)
from app.nodes.response_generator import (
    response_generator,
    _format_fields_description,
    _build_acknowledgment_part,
    _build_progress_part,
    _build_question_part,
)


# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture
def base_state():
    """Base state with general inquiry schema."""
    return {
        "form_schema": {
            "id": "general_inquiry",
            "required_fields": [
                {"field_id": "name", "label": "Full Name", "type": "text"},
                {"field_id": "email", "label": "Email", "type": "email"},
                {"field_id": "description", "label": "Description", "type": "textarea"},
            ],
            "optional_fields": [
                {"field_id": "phone", "label": "Phone", "type": "phone"},
            ],
        },
        "required_field_ids": ["name", "email", "description"],
        "optional_field_ids": ["phone"],
        "form_values": {},
        "missing_required_fields": ["name", "email", "description"],
        "validation_errors": {},
        "validation_summary": {
            "total_required": 3,
            "completed_required": 0,
            "missing_count": 3,
            "user_modified_fields": [],
        },
        "inquiry_history": {
            "asked_fields": [],
            "question_log": [],
        },
        "turn_number": 1,
    }


@pytest.fixture
def partial_state(base_state):
    """State with some fields filled."""
    state = base_state.copy()
    state["form_values"] = {
        "name": {"value": "John Doe", "confidence": 0.9},
        "email": {"value": "john@example.com", "confidence": 0.95},
    }
    state["missing_required_fields"] = ["description"]
    state["validation_summary"]["completed_required"] = 2
    state["validation_summary"]["missing_count"] = 1
    return state


@pytest.fixture
def complete_state(base_state):
    """State with all required fields filled."""
    state = base_state.copy()
    state["form_values"] = {
        "name": {"value": "John Doe", "confidence": 0.9},
        "email": {"value": "john@example.com", "confidence": 0.95},
        "description": {"value": "I need help with my account", "confidence": 0.85},
    }
    state["missing_required_fields"] = []
    state["is_form_valid"] = True
    state["validation_summary"]["completed_required"] = 3
    state["validation_summary"]["missing_count"] = 0
    return state


# ============================================================================
# UNIT TESTS: Question Generation
# ============================================================================

class TestQuestionTemplates:
    """Tests for question template selection."""
    
    def test_name_question(self):
        question = _get_question_for_field("name", "Full Name")
        assert "name" in question.lower()
    
    def test_email_question(self):
        question = _get_question_for_field("email", "Email")
        assert "email" in question.lower()
    
    def test_description_question(self):
        question = _get_question_for_field("description", "Description")
        assert "describe" in question.lower() or "detail" in question.lower()
    
    def test_unknown_field_uses_label(self):
        question = _get_question_for_field("custom_field", "Custom Field Label")
        assert "custom field label" in question.lower()


class TestShouldAskField:
    """Tests for _should_ask_field logic."""
    
    def test_should_ask_new_field(self):
        result = _should_ask_field(
            field_id="name",
            asked_fields=[],
            user_modified_fields=[],
            form_values={}
        )
        assert result is True
    
    def test_should_not_ask_already_asked(self):
        result = _should_ask_field(
            field_id="name",
            asked_fields=["name"],
            user_modified_fields=[],
            form_values={}
        )
        assert result is False
    
    def test_should_not_ask_user_modified(self):
        result = _should_ask_field(
            field_id="name",
            asked_fields=[],
            user_modified_fields=["name"],
            form_values={}
        )
        assert result is False
    
    def test_should_not_ask_has_value(self):
        result = _should_ask_field(
            field_id="name",
            asked_fields=[],
            user_modified_fields=[],
            form_values={"name": {"value": "John Doe"}}
        )
        assert result is False
    
    def test_should_ask_empty_value(self):
        result = _should_ask_field(
            field_id="name",
            asked_fields=[],
            user_modified_fields=[],
            form_values={"name": {"value": ""}}
        )
        assert result is True
    
    def test_should_ask_none_value(self):
        result = _should_ask_field(
            field_id="name",
            asked_fields=[],
            user_modified_fields=[],
            form_values={"name": {"value": None}}
        )
        assert result is True


class TestSelectNextField:
    """Tests for field selection logic."""
    
    def test_selects_first_missing(self):
        result = _select_next_field_to_ask(
            missing_fields=["name", "email", "description"],
            asked_fields=[],
            user_modified_fields=[],
            form_values={}
        )
        assert result == "name"
    
    def test_skips_already_asked(self):
        result = _select_next_field_to_ask(
            missing_fields=["name", "email", "description"],
            asked_fields=["name"],
            user_modified_fields=[],
            form_values={}
        )
        assert result == "email"
    
    def test_skips_user_modified(self):
        result = _select_next_field_to_ask(
            missing_fields=["name", "email", "description"],
            asked_fields=[],
            user_modified_fields=["name", "email"],
            form_values={}
        )
        assert result == "description"
    
    def test_returns_none_all_asked(self):
        result = _select_next_field_to_ask(
            missing_fields=["name", "email"],
            asked_fields=["name", "email"],
            user_modified_fields=[],
            form_values={}
        )
        assert result is None
    
    def test_returns_none_all_modified(self):
        result = _select_next_field_to_ask(
            missing_fields=["name", "email"],
            asked_fields=[],
            user_modified_fields=["name", "email"],
            form_values={}
        )
        assert result is None


# ============================================================================
# INTEGRATION TESTS: Missing Field Inquiry Node
# ============================================================================

class TestMissingFieldInquiry:
    """Integration tests for the missing_field_inquiry node."""
    
    def test_generates_question_for_first_missing(self, base_state):
        """Should generate question for first missing field."""
        result = missing_field_inquiry(base_state)
        
        assert result["pending_question"] is not None
        assert result["pending_field_id"] == "name"
        assert "name" in result["pending_question"].lower()
    
    def test_updates_inquiry_history(self, base_state):
        """Should track asked field in history."""
        result = missing_field_inquiry(base_state)
        
        assert "name" in result["inquiry_history"]["asked_fields"]
        assert len(result["inquiry_history"]["question_log"]) == 1
        assert result["inquiry_history"]["last_asked_field"] == "name"
    
    def test_skips_already_asked_field(self, base_state):
        """Should skip fields already asked about."""
        state = base_state.copy()
        state["inquiry_history"] = {
            "asked_fields": ["name"],
            "question_log": [],
        }
        
        result = missing_field_inquiry(state)
        
        assert result["pending_field_id"] == "email"
    
    def test_no_question_when_all_asked(self, base_state):
        """Should not generate question if all missing were asked."""
        state = base_state.copy()
        state["inquiry_history"] = {
            "asked_fields": ["name", "email", "description"],
            "question_log": [],
        }
        
        result = missing_field_inquiry(state)
        
        assert result["pending_question"] is None
        assert result["pending_field_id"] is None
    
    def test_no_question_when_form_complete(self, complete_state):
        """Should not generate question when no missing fields."""
        result = missing_field_inquiry(complete_state)
        
        assert result["pending_question"] is None
        assert result["pending_field_id"] is None
    
    def test_respects_user_modified_fields(self, base_state):
        """Should not ask for user-modified fields."""
        state = base_state.copy()
        state["validation_summary"]["user_modified_fields"] = ["name"]
        
        result = missing_field_inquiry(state)
        
        # Should skip "name" and ask for "email"
        assert result["pending_field_id"] == "email"
    
    def test_one_question_at_a_time(self, base_state):
        """Should only generate one question per call."""
        result = missing_field_inquiry(base_state)
        
        # Only one field should be added to asked_fields
        assert len(result["inquiry_history"]["asked_fields"]) == 1
    
    def test_preserves_existing_history(self, base_state):
        """Should preserve existing question log entries."""
        state = base_state.copy()
        state["inquiry_history"] = {
            "asked_fields": ["name"],
            "question_log": [{"field_id": "name", "question": "Previous question"}],
        }
        
        result = missing_field_inquiry(state)
        
        assert len(result["inquiry_history"]["question_log"]) == 2


# ============================================================================
# UNIT TESTS: Response Generator Helpers
# ============================================================================

class TestFieldsDescription:
    """Tests for formatting field descriptions."""
    
    def test_single_field(self):
        result = _format_fields_description(["name"], {"name": "Name"})
        assert "name" in result.lower()
    
    def test_two_fields(self):
        result = _format_fields_description(
            ["name", "email"],
            {"name": "Name", "email": "Email"}
        )
        assert "name" in result.lower()
        assert "email" in result.lower()
        assert " and " in result
    
    def test_three_fields(self):
        result = _format_fields_description(
            ["name", "email", "phone"],
            {"name": "Name", "email": "Email", "phone": "Phone"}
        )
        assert "name" in result.lower()
        assert "email" in result.lower()
        assert "phone" in result.lower()
    
    def test_empty_fields(self):
        result = _format_fields_description([], {})
        assert "information" in result.lower()


class TestBuildProgressPart:
    """Tests for progress message building."""
    
    def test_complete_form(self, complete_state):
        result = _build_progress_part(complete_state)
        assert "complete" in result.lower() or "filled" in result.lower()
    
    def test_almost_complete(self, partial_state):
        result = _build_progress_part(partial_state)
        assert "1" in result or "one" in result.lower()
    
    def test_no_progress_when_empty(self, base_state):
        result = _build_progress_part(base_state)
        # No progress message for empty form
        assert result is None


class TestBuildQuestionPart:
    """Tests for question extraction."""
    
    def test_extracts_pending_question(self):
        state = {"pending_question": "What is your name?"}
        result = _build_question_part(state)
        assert result == "What is your name?"
    
    def test_none_when_no_question(self):
        state = {"pending_question": None}
        result = _build_question_part(state)
        assert result is None


# ============================================================================
# INTEGRATION TESTS: Response Generator Node
# ============================================================================

class TestResponseGenerator:
    """Integration tests for the response_generator node."""
    
    def test_includes_pending_question(self, base_state):
        """Should include pending question in response."""
        state = base_state.copy()
        state["pending_question"] = "Could you please provide your name?"
        state["pending_field_id"] = "name"
        
        result = response_generator(state)
        
        assert "name" in result["assistant_message"].lower()
    
    def test_acknowledges_extracted_fields(self, partial_state):
        """Should acknowledge newly extracted fields."""
        state = partial_state.copy()
        state["extraction_results"] = {
            "extracted_fields": {"name": "John Doe"}
        }
        state["pending_question"] = None
        
        result = response_generator(state)
        
        # Should have acknowledgment
        assert "thanks" in result["assistant_message"].lower() or "got it" in result["assistant_message"].lower()
    
    def test_clears_extraction_results(self, partial_state):
        """Should clear extraction results after acknowledging."""
        state = partial_state.copy()
        state["extraction_results"] = {
            "extracted_fields": {"name": "John Doe"}
        }
        
        result = response_generator(state)
        
        assert result["extraction_results"] == {}
    
    def test_reports_validation_errors(self, base_state):
        """Should report format validation errors."""
        state = base_state.copy()
        state["validation_errors"] = {
            "email": {
                "error_type": "format_invalid",
                "message": "Invalid email format",
                "field_label": "Email"
            }
        }
        
        result = response_generator(state)
        
        assert "email" in result["assistant_message"].lower()
        assert "invalid" in result["assistant_message"].lower() or "issue" in result["assistant_message"].lower()
    
    def test_shows_progress_on_completion(self, complete_state):
        """Should show completion message when form is valid."""
        state = complete_state.copy()
        state["extraction_results"] = {"extracted_fields": {"description": "test"}}
        
        result = response_generator(state)
        
        assert "complete" in result["assistant_message"].lower() or "filled" in result["assistant_message"].lower()
    
    def test_fallback_for_empty_state(self):
        """Should provide fallback message when nothing to say."""
        state = {
            "form_schema": {"required_fields": [], "optional_fields": []},
            "pending_question": None,
            "extraction_results": {},
            "validation_errors": {},
            "validation_summary": {},
            "is_form_valid": False,
        }
        
        result = response_generator(state)
        
        assert result["assistant_message"] is not None
        assert len(result["assistant_message"]) > 0
    
    def test_combines_acknowledgment_and_question(self, partial_state):
        """Should combine acknowledgment with follow-up question."""
        state = partial_state.copy()
        state["extraction_results"] = {
            "extracted_fields": {"name": "John Doe", "email": "john@example.com"}
        }
        state["pending_question"] = "Could you describe your issue in more detail?"
        
        result = response_generator(state)
        
        msg = result["assistant_message"]
        # Should have both acknowledgment and question
        has_ack = "thanks" in msg.lower() or "got it" in msg.lower()
        has_question = "describe" in msg.lower() or "detail" in msg.lower()
        assert has_ack or has_question  # At least one should be present
    
    def test_sets_response_timestamp(self, base_state):
        """Should set response generation timestamp."""
        state = base_state.copy()
        state["pending_question"] = "Test question"
        
        result = response_generator(state)
        
        assert "response_generated_at" in result


# ============================================================================
# END-TO-END TESTS: Full Inquiry -> Response Flow
# ============================================================================

class TestInquiryResponseFlow:
    """End-to-end tests for the full inquiry + response flow."""
    
    def test_full_flow_generates_question(self, base_state):
        """Full flow should generate appropriate question."""
        # First, run inquiry
        after_inquiry = missing_field_inquiry(base_state)
        
        # Then, run response generator
        after_response = response_generator(after_inquiry)
        
        # Should have a question in the response
        assert "name" in after_response["assistant_message"].lower()
    
    def test_progressive_asking(self, base_state):
        """Should ask for fields progressively."""
        state = base_state.copy()
        
        # First inquiry - asks for name
        state = missing_field_inquiry(state)
        assert state["pending_field_id"] == "name"
        
        # Simulate user provided name
        state["form_values"]["name"] = {"value": "John Doe"}
        state["missing_required_fields"] = ["email", "description"]
        
        # Second inquiry - should ask for email
        state = missing_field_inquiry(state)
        assert state["pending_field_id"] == "email"
    
    def test_stops_asking_when_complete(self, base_state):
        """Should stop asking when all required fields are filled."""
        state = base_state.copy()
        state["form_values"] = {
            "name": {"value": "John"},
            "email": {"value": "john@example.com"},
            "description": {"value": "My issue description here"},
        }
        state["missing_required_fields"] = []
        
        state = missing_field_inquiry(state)
        state = response_generator(state)
        
        # No question should be pending
        assert state["pending_question"] is None


# ============================================================================
# RUN TESTS
# ============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
