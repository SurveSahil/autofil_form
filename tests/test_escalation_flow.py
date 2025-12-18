"""
Test Escalation Flow - Verify "Resolve First, File Later" Workflow

This test suite verifies the escalation confirmation flow works correctly.
"""

import pytest
from app.nodes.intent_router import (
    INTENT_PROBLEM_STATEMENT,
    INTENT_ESCALATION_CONFIRMED,
    INTENT_RESOLUTION_CONFIRMED,
    _detect_problem_statement,
    _detect_escalation_confirmation,
    _detect_resolution_confirmation,
)


class TestProblemStatementDetection:
    """Test problem statement detection."""
    
    def test_detects_problem_statements(self):
        """Test that problem statements are detected."""
        assert _detect_problem_statement("My laptop is not working")
        assert _detect_problem_statement("The printer is broken")
        assert _detect_problem_statement("I'm having issues with my email")
        assert _detect_problem_statement("The network is down")
    
    def test_does_not_detect_questions(self):
        """Test that questions are not detected as problem statements."""
        assert not _detect_problem_statement("How do I reset my password?")
        assert not _detect_problem_statement("What is the WiFi password?")
    
    def test_detects_various_problem_patterns(self):
        """Test various problem statement patterns."""
        problems = [
            "My computer crashed",
            "The software is freezing",
            "I cannot access my account",
            "The internet is slow",
            "My monitor stopped working",
        ]
        for problem in problems:
            assert _detect_problem_statement(problem), f"Failed to detect: {problem}"


class TestEscalationConfirmation:
    """Test escalation confirmation detection."""
    
    def test_detects_escalation_responses(self):
        """Test that escalation responses are detected."""
        context = {"pending_escalation_confirmation": True}
        
        assert _detect_escalation_confirmation("no", context)
        assert _detect_escalation_confirmation("nope", context)
        assert _detect_escalation_confirmation("didn't help", context)
        assert _detect_escalation_confirmation("still not working", context)
        assert _detect_escalation_confirmation("need ticket", context)
    
    def test_requires_confirmation_context(self):
        """Test that escalation detection requires confirmation context."""
        context = {"pending_escalation_confirmation": False}
        
        assert not _detect_escalation_confirmation("no", context)
    
    def test_detects_resolution_responses(self):
        """Test that resolution responses are detected."""
        context = {"pending_escalation_confirmation": True}
        
        assert _detect_resolution_confirmation("yes", context)
        assert _detect_resolution_confirmation("that helped", context)
        assert _detect_resolution_confirmation("thanks", context)
        assert _detect_resolution_confirmation("perfect", context)


class TestEscalationFlow:
    """Test full escalation flow."""
    
    def test_problem_to_kb_to_escalation(self):
        """Test problem statement → KB → escalation flow."""
        # This would require full state machine testing
        # For now, we test individual components
        pass
    
    def test_problem_to_kb_to_resolution(self):
        """Test problem statement → KB → resolution flow."""
        # This would require full state machine testing
        pass


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

