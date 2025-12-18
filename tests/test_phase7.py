"""
Test Suite for Phase 7: Validation Checker

Tests the deterministic validation of form fields against schema.

INVARIANTS TESTED:
- Missing required fields are correctly identified
- Format validation (email, phone, asset_id) works correctly
- Length constraints are enforced
- Select option validation works
- User-modified fields are tracked but still validated
- is_form_valid reflects overall state
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from datetime import datetime
from app.nodes.validation_checker import (
    validation_checker,
    _validate_email,
    _validate_phone,
    _validate_asset_id,
    _validate_text_length,
    _validate_select_option,
    _is_field_empty,
    _get_field_value,
    ValidationErrorType,
)


# ============================================================================
# FIXTURE: Base State with IT Support Schema
# ============================================================================

@pytest.fixture
def base_state_it_support():
    """Base state with IT Support schema (most complex)."""
    return {
        "form_schema": {
            "id": "it_support",
            "required_fields": [
                {"field_id": "name", "label": "Full Name", "type": "text", "constraints": {"min_length": 2, "max_length": 100}},
                {"field_id": "email", "label": "Email", "type": "email", "constraints": {"pattern": "email"}},
                {"field_id": "description", "label": "Issue Description", "type": "textarea", "constraints": {"min_length": 10, "max_length": 2000}},
                {"field_id": "category", "label": "Category", "type": "select", "constraints": {"options": ["hardware", "software", "network", "other"]}},
            ],
            "optional_fields": [
                {"field_id": "phone", "label": "Phone", "type": "phone", "constraints": {"pattern": "phone"}},
                {"field_id": "device_id", "label": "Device ID", "type": "text", "constraints": {"pattern": "asset_id"}},
                {"field_id": "priority", "label": "Priority", "type": "select", "constraints": {"options": ["low", "medium", "high", "urgent"]}},
            ],
        },
        "required_field_ids": ["name", "email", "description", "category"],
        "optional_field_ids": ["phone", "device_id", "priority"],
        "form_values": {},
    }


@pytest.fixture
def base_state_general():
    """Base state with general inquiry schema (simpler)."""
    return {
        "form_schema": {
            "id": "general_inquiry",
            "required_fields": [
                {"field_id": "name", "label": "Full Name", "type": "text", "constraints": {"min_length": 2, "max_length": 100}},
                {"field_id": "email", "label": "Email", "type": "email", "constraints": {"pattern": "email"}},
                {"field_id": "description", "label": "Description", "type": "textarea", "constraints": {"min_length": 10, "max_length": 2000}},
            ],
            "optional_fields": [
                {"field_id": "phone", "label": "Phone", "type": "phone", "constraints": {"pattern": "phone"}},
            ],
        },
        "required_field_ids": ["name", "email", "description"],
        "optional_field_ids": ["phone"],
        "form_values": {},
    }


# ============================================================================
# UNIT TESTS: Format Validators
# ============================================================================

class TestEmailValidation:
    """Tests for email format validation."""
    
    def test_valid_email_simple(self):
        valid, error = _validate_email("user@example.com")
        assert valid is True
        assert error is None
    
    def test_valid_email_with_dots(self):
        valid, error = _validate_email("john.doe@company.co.uk")
        assert valid is True
        assert error is None
    
    def test_valid_email_with_plus(self):
        valid, error = _validate_email("user+tag@example.com")
        assert valid is True
        assert error is None
    
    def test_invalid_email_no_at(self):
        valid, error = _validate_email("userexample.com")
        assert valid is False
        assert "Invalid email" in error
    
    def test_invalid_email_no_domain(self):
        valid, error = _validate_email("user@")
        assert valid is False
    
    def test_invalid_email_empty(self):
        valid, error = _validate_email("")
        assert valid is False
    
    def test_invalid_email_none(self):
        valid, error = _validate_email(None)
        assert valid is False


class TestPhoneValidation:
    """Tests for phone format validation."""
    
    def test_valid_phone_us_format(self):
        valid, error = _validate_phone("555-123-4567")
        assert valid is True
    
    def test_valid_phone_with_parens(self):
        valid, error = _validate_phone("(555) 123-4567")
        assert valid is True
    
    def test_valid_phone_international(self):
        valid, error = _validate_phone("+1 555 123 4567")
        assert valid is True
    
    def test_valid_phone_digits_only(self):
        valid, error = _validate_phone("5551234567")
        assert valid is True
    
    def test_invalid_phone_too_short(self):
        valid, error = _validate_phone("123")
        assert valid is False
    
    def test_valid_phone_empty_is_ok(self):
        # Empty phone is OK (might be optional)
        valid, error = _validate_phone("")
        assert valid is True
    
    def test_invalid_phone_with_letters(self):
        valid, error = _validate_phone("555-ABC-1234")
        assert valid is False


class TestAssetIdValidation:
    """Tests for asset/device ID format validation."""
    
    def test_valid_asset_id_simple(self):
        valid, error = _validate_asset_id("ABC-123")
        assert valid is True
    
    def test_valid_asset_id_no_dash(self):
        valid, error = _validate_asset_id("ABCD1234")
        assert valid is True
    
    def test_valid_asset_id_laptop(self):
        valid, error = _validate_asset_id("LAP-001234")
        assert valid is True
    
    def test_invalid_asset_id_lowercase(self):
        # Our validator uppercases, so this should pass
        valid, error = _validate_asset_id("abc-123")
        assert valid is True
    
    def test_invalid_asset_id_wrong_format(self):
        valid, error = _validate_asset_id("12345")
        assert valid is False
    
    def test_valid_asset_id_empty_is_ok(self):
        # Empty is OK (might be optional)
        valid, error = _validate_asset_id("")
        assert valid is True


class TestTextLengthValidation:
    """Tests for text length constraints."""
    
    def test_valid_length_within_bounds(self):
        valid, error = _validate_text_length("Hello World", 2, 100)
        assert valid is True
    
    def test_invalid_length_too_short(self):
        valid, error = _validate_text_length("A", 2, 100)
        assert valid is False
        assert "at least 2" in error
    
    def test_invalid_length_too_long(self):
        valid, error = _validate_text_length("A" * 101, 2, 100)
        assert valid is False
        assert "no more than 100" in error
    
    def test_valid_length_exact_min(self):
        valid, error = _validate_text_length("AB", 2, 100)
        assert valid is True
    
    def test_valid_length_exact_max(self):
        valid, error = _validate_text_length("A" * 100, 2, 100)
        assert valid is True


class TestSelectValidation:
    """Tests for select option validation."""
    
    def test_valid_option(self):
        valid, error = _validate_select_option("hardware", ["hardware", "software", "network"])
        assert valid is True
    
    def test_valid_option_case_insensitive(self):
        valid, error = _validate_select_option("Hardware", ["hardware", "software", "network"])
        assert valid is True
    
    def test_invalid_option_not_in_list(self):
        valid, error = _validate_select_option("unknown", ["hardware", "software", "network"])
        assert valid is False
        assert "Must be one of" in error


# ============================================================================
# INTEGRATION TESTS: Full Validation
# ============================================================================

class TestValidationChecker:
    """Integration tests for the validation_checker node."""
    
    def test_empty_form_all_required_missing(self, base_state_it_support):
        """Empty form should report all required fields as missing."""
        result = validation_checker(base_state_it_support)
        
        assert "missing_required_fields" in result
        assert set(result["missing_required_fields"]) == {"name", "email", "description", "category"}
        assert result["is_form_valid"] is False
    
    def test_partial_form_some_missing(self, base_state_it_support):
        """Partial form should only report missing fields."""
        state = base_state_it_support.copy()
        state["form_values"] = {
            "name": {"value": "John Doe", "confidence": 0.9},
            "email": {"value": "john@example.com", "confidence": 0.95},
        }
        
        result = validation_checker(state)
        
        assert "description" in result["missing_required_fields"]
        assert "category" in result["missing_required_fields"]
        assert "name" not in result["missing_required_fields"]
        assert "email" not in result["missing_required_fields"]
    
    def test_complete_valid_form(self, base_state_it_support):
        """Complete form with valid values should pass."""
        state = base_state_it_support.copy()
        state["form_values"] = {
            "name": {"value": "John Doe", "confidence": 0.9},
            "email": {"value": "john@example.com", "confidence": 0.95},
            "description": {"value": "My computer won't start up properly", "confidence": 0.8},
            "category": {"value": "hardware", "confidence": 0.85},
        }
        
        result = validation_checker(state)
        
        assert result["missing_required_fields"] == []
        assert result["validation_errors"] == {}
        assert result["is_form_valid"] is True
    
    def test_invalid_email_format(self, base_state_general):
        """Invalid email format should be reported."""
        state = base_state_general.copy()
        state["form_values"] = {
            "name": {"value": "John Doe"},
            "email": {"value": "not-an-email"},
            "description": {"value": "This is my detailed description here"},
        }
        
        result = validation_checker(state)
        
        assert "email" in result["validation_errors"]
        assert result["validation_errors"]["email"]["error_type"] == ValidationErrorType.FORMAT_INVALID
        assert result["is_form_valid"] is False
    
    def test_text_too_short(self, base_state_general):
        """Text below min_length should fail."""
        state = base_state_general.copy()
        state["form_values"] = {
            "name": {"value": "John Doe"},
            "email": {"value": "john@example.com"},
            "description": {"value": "Short"},  # Below 10 char min
        }
        
        result = validation_checker(state)
        
        assert "description" in result["validation_errors"]
        assert "at least" in result["validation_errors"]["description"]["message"]
    
    def test_invalid_select_option(self, base_state_it_support):
        """Invalid select option should be reported."""
        state = base_state_it_support.copy()
        state["form_values"] = {
            "name": {"value": "John Doe"},
            "email": {"value": "john@example.com"},
            "description": {"value": "My computer won't start up properly"},
            "category": {"value": "invalid_category"},
        }
        
        result = validation_checker(state)
        
        assert "category" in result["validation_errors"]
        assert "Must be one of" in result["validation_errors"]["category"]["message"]
    
    def test_optional_field_valid_when_present(self, base_state_it_support):
        """Optional fields should be validated when present."""
        state = base_state_it_support.copy()
        state["form_values"] = {
            "name": {"value": "John Doe"},
            "email": {"value": "john@example.com"},
            "description": {"value": "My computer won't start up properly"},
            "category": {"value": "hardware"},
            "phone": {"value": "invalid-phone-xxx"},  # Optional but invalid
        }
        
        result = validation_checker(state)
        
        # Form is complete but has validation error
        assert result["missing_required_fields"] == []
        assert "phone" in result["validation_errors"]
        assert result["is_form_valid"] is False
    
    def test_optional_field_empty_is_valid(self, base_state_it_support):
        """Empty optional fields should not cause errors."""
        state = base_state_it_support.copy()
        state["form_values"] = {
            "name": {"value": "John Doe"},
            "email": {"value": "john@example.com"},
            "description": {"value": "My computer won't start up properly"},
            "category": {"value": "hardware"},
            # phone not provided - optional
        }
        
        result = validation_checker(state)
        
        assert result["is_form_valid"] is True
        assert "phone" not in result["validation_errors"]
    
    def test_user_modified_field_tracked(self, base_state_general):
        """User-modified fields should be tracked in validation."""
        state = base_state_general.copy()
        state["form_values"] = {
            "name": {"value": "John Doe", "user_modified": True},
            "email": {"value": "john@example.com"},
            "description": {"value": "Here is my detailed description"},
        }
        
        result = validation_checker(state)
        
        assert "user_modified_fields" in result["validation_summary"]
        assert "name" in result["validation_summary"]["user_modified_fields"]
    
    def test_validation_summary_counts(self, base_state_it_support):
        """Validation summary should have correct counts."""
        state = base_state_it_support.copy()
        state["form_values"] = {
            "name": {"value": "John Doe"},
            "email": {"value": "john@example.com"},
            # description and category missing
        }
        
        result = validation_checker(state)
        
        summary = result["validation_summary"]
        assert summary["total_required"] == 4
        assert summary["completed_required"] == 2
        assert summary["missing_count"] == 2


class TestEdgeCases:
    """Edge case tests for validation."""
    
    def test_empty_string_is_missing(self, base_state_general):
        """Empty string should count as missing."""
        state = base_state_general.copy()
        state["form_values"] = {
            "name": {"value": ""},
            "email": {"value": "john@example.com"},
            "description": {"value": "Detailed description here"},
        }
        
        result = validation_checker(state)
        
        assert "name" in result["missing_required_fields"]
    
    def test_whitespace_only_is_missing(self, base_state_general):
        """Whitespace-only value should count as missing."""
        state = base_state_general.copy()
        state["form_values"] = {
            "name": {"value": "   "},
            "email": {"value": "john@example.com"},
            "description": {"value": "Detailed description here"},
        }
        
        result = validation_checker(state)
        
        assert "name" in result["missing_required_fields"]
    
    def test_none_value_is_missing(self, base_state_general):
        """None value should count as missing."""
        state = base_state_general.copy()
        state["form_values"] = {
            "name": {"value": None},
            "email": {"value": "john@example.com"},
            "description": {"value": "Detailed description here"},
        }
        
        result = validation_checker(state)
        
        assert "name" in result["missing_required_fields"]
    
    def test_simple_value_format(self, base_state_general):
        """Should handle simple value format (not dict)."""
        state = base_state_general.copy()
        state["form_values"] = {
            "name": "John Doe",  # Simple string, not dict
            "email": "john@example.com",
            "description": "This is my detailed description here",
        }
        
        result = validation_checker(state)
        
        assert result["is_form_valid"] is True
    
    def test_handles_missing_schema_gracefully(self):
        """Should handle missing schema without crashing."""
        state = {
            "form_values": {"name": "John"},
            "form_schema": {},
            "required_field_ids": ["name"],
            "optional_field_ids": [],
        }
        
        # Should not raise
        result = validation_checker(state)
        
        # Field not in schema - skipped
        assert "missing_required_fields" in result


class TestAssetIdValidationIntegration:
    """Test asset ID validation in full context."""
    
    def test_valid_asset_id_passes(self, base_state_it_support):
        """Valid asset ID should pass validation."""
        state = base_state_it_support.copy()
        state["form_values"] = {
            "name": {"value": "John Doe"},
            "email": {"value": "john@example.com"},
            "description": {"value": "My laptop screen is broken"},
            "category": {"value": "hardware"},
            "device_id": {"value": "LAP-001234"},
        }
        
        result = validation_checker(state)
        
        assert "device_id" not in result["validation_errors"]
    
    def test_invalid_asset_id_fails(self, base_state_it_support):
        """Invalid asset ID should fail validation."""
        state = base_state_it_support.copy()
        state["form_values"] = {
            "name": {"value": "John Doe"},
            "email": {"value": "john@example.com"},
            "description": {"value": "My laptop screen is broken"},
            "category": {"value": "hardware"},
            "device_id": {"value": "12345"},  # Missing letters
        }
        
        result = validation_checker(state)
        
        assert "device_id" in result["validation_errors"]


# ============================================================================
# RUN TESTS
# ============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
