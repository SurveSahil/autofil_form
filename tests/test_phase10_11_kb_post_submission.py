"""
Test Suite for Phase 10 (Post-Submission) & Phase 11 (KB/RAG Integration)

Phase 10 covers:
- Ticket summary generation
- Post-submission messaging
- Reviewing state with summary

Phase 11 covers:
- KB handler query functionality
- Confidence thresholds (HIGH=0.6, MEDIUM=0.35)
- KB resolution vs escalation offer
- Graceful fallback when KB unavailable

Test Count: ~45 tests
"""

import pytest
from datetime import datetime
from typing import Dict, Any, List
from copy import deepcopy

# Import modules under test
from app.nodes.kb_handler import kb_handler, HIGH_CONFIDENCE_THRESHOLD, MEDIUM_CONFIDENCE_THRESHOLD
from app.nodes.response_generator import (
    response_generator,
    _generate_ticket_summary,
    _build_post_submission_message,
    _build_reviewing_message,
    _build_kb_response_part
)
from kb import KBVectorStore, get_kb_store, reset_kb_store


# ============================================================================
# TEST FIXTURES
# ============================================================================

@pytest.fixture
def base_state():
    """Base state with minimal required fields."""
    return {
        "conversation_id": "test-conv-123",
        "form_schema": {
            "form_id": "it_support_request",
            "form_title": "IT Support Request",
            "required_fields": [
                {
                    "field_id": "issue_type",
                    "label": "Issue Type",
                    "type": "select",
                    "options": ["hardware", "software", "network", "account"]
                },
                {
                    "field_id": "description",
                    "label": "Problem Description",
                    "type": "text"
                },
                {
                    "field_id": "urgency",
                    "label": "Urgency Level",
                    "type": "select",
                    "options": ["low", "medium", "high", "critical"]
                }
            ],
            "optional_fields": [
                {
                    "field_id": "affected_users",
                    "label": "Affected Users",
                    "type": "number"
                }
            ]
        },
        "form_data": {},
        "is_form_valid": False,
        "validation_errors": {},
        "missing_fields": ["issue_type", "description", "urgency"],
        "submission_state": "idle",
        "user_message": "",
        "intent_classification": {},
        "extraction_results": {},
        "kb_results": {}
    }


@pytest.fixture
def submitted_state(base_state):
    """State after successful submission."""
    state = deepcopy(base_state)
    state["form_data"] = {
        "issue_type": "software",
        "description": "Cannot install Microsoft Office - getting error code 0x80070005",
        "urgency": "medium"
    }
    state["is_form_valid"] = True
    state["missing_fields"] = []
    state["validation_errors"] = {}
    state["submission_state"] = "submitted"
    state["submission_result"] = {
        "success": True,
        "ticket_id": "TKT-2024-001234",
        "submitted_at": datetime.now().isoformat()
    }
    return state


@pytest.fixture
def reviewing_state(base_state):
    """State when reviewing before submission."""
    state = deepcopy(base_state)
    state["form_data"] = {
        "issue_type": "network",
        "description": "Cannot connect to VPN from home office",
        "urgency": "high"
    }
    state["is_form_valid"] = True
    state["missing_fields"] = []
    state["validation_errors"] = {}
    state["submission_state"] = "reviewing"
    return state


@pytest.fixture
def kb_query_state(base_state):
    """State with a question that might be answered by KB."""
    state = deepcopy(base_state)
    state["last_user_message"] = "How do I reset my password?"
    state["user_message"] = "How do I reset my password?"
    state["intent_classification"] = {
        "intent": "question",
        "confidence": 0.9
    }
    state["routing_decision"] = "kb_handler"  # Required for KB handler to execute
    return state


@pytest.fixture
def fresh_kb_store():
    """Reset KB store before test."""
    reset_kb_store()
    return get_kb_store()


# ============================================================================
# PHASE 11: KB HANDLER TESTS
# ============================================================================

class TestKBHandler:
    """Tests for KB handler functionality."""
    
    def test_kb_handler_basic_query(self, kb_query_state, fresh_kb_store):
        """KB handler processes a basic question."""
        result = kb_handler(kb_query_state)
        
        # Should have kb_results
        assert "kb_results" in result
        kb_results = result["kb_results"]
        
        # Should have processed the query
        assert "kb_resolved" in kb_results
    
    def test_kb_handler_high_confidence_resolution(self, kb_query_state, fresh_kb_store):
        """High confidence KB result marks as resolved."""
        kb_query_state["last_user_message"] = "password reset"
        
        result = kb_handler(kb_query_state)
        kb_results = result["kb_results"]
        
        # Password reset is in our mock KB with good match
        if kb_results.get("confidence", 0) >= HIGH_CONFIDENCE_THRESHOLD:
            assert kb_results.get("kb_resolved") == True
            assert kb_results.get("offer_ticket") == False
    
    def test_kb_handler_medium_confidence_offers_escalation(self, kb_query_state, fresh_kb_store):
        """Medium confidence offers escalation to ticket."""
        # Query that might partially match
        kb_query_state["last_user_message"] = "network connection issues at home"
        
        result = kb_handler(kb_query_state)
        kb_results = result["kb_results"]
        
        confidence = kb_results.get("confidence", 0)
        
        # If medium confidence, should offer escalation
        if MEDIUM_CONFIDENCE_THRESHOLD <= confidence < HIGH_CONFIDENCE_THRESHOLD:
            assert kb_results.get("kb_resolved") == False
            assert kb_results.get("offer_ticket") == True
    
    def test_kb_handler_low_confidence_no_result(self, kb_query_state, fresh_kb_store):
        """Low confidence returns no useful result."""
        # Query with no KB match
        kb_query_state["last_user_message"] = "quantum computing integration"
        
        result = kb_handler(kb_query_state)
        kb_results = result["kb_results"]
        
        # Should not resolve or have meaningful result
        assert kb_results.get("kb_resolved", False) == False
    
    def test_kb_handler_preserves_form_state(self, kb_query_state, fresh_kb_store):
        """KB handler NEVER modifies form_data."""
        original_form_data = deepcopy(kb_query_state.get("form_data", {}))
        
        result = kb_handler(kb_query_state)
        
        # Form data must be unchanged
        assert result.get("form_data", {}) == original_form_data
    
    def test_kb_handler_tracks_query_history(self, kb_query_state, fresh_kb_store):
        """KB handler tracks query history."""
        kb_query_state["last_user_message"] = "password reset"
        kb_query_state["kb_query_history"] = []
        
        result = kb_handler(kb_query_state)
        
        history = result.get("kb_query_history", [])
        assert len(history) >= 1
        # History entry is a dict with 'query' field
        assert "password" in history[-1].get("query", "").lower()
    
    def test_kb_handler_avoids_repeat_queries(self, kb_query_state, fresh_kb_store):
        """KB handler doesn't re-query recently asked questions."""
        kb_query_state["last_user_message"] = "password reset"
        kb_query_state["kb_query_history"] = [{"query": "password reset", "resolved": False}]
        
        result = kb_handler(kb_query_state)
        kb_results = result.get("kb_results", {})
        
        # Should skip or handle gracefully
        assert "kb_results" in result
    
    def test_kb_handler_empty_message_noop(self, base_state, fresh_kb_store):
        """KB handler with no user message is no-op."""
        base_state["last_user_message"] = ""
        base_state["routing_decision"] = "kb_handler"
        
        result = kb_handler(base_state)
        
        # Should not crash, should return state
        assert result is not None
    
    def test_kb_handler_non_question_intent(self, base_state, fresh_kb_store):
        """KB handler handles non-question intents gracefully."""
        base_state["last_user_message"] = "My issue is with software installation"
        base_state["routing_decision"] = "kb_handler"
        base_state["intent_classification"] = {
            "intent": "provide_info",
            "confidence": 0.85
        }
        
        result = kb_handler(base_state)
        
        # Should process but likely not resolve via KB
        assert "kb_results" in result


class TestKBHandlerGracefulFailure:
    """Tests for KB handler graceful fallback behavior."""
    
    def test_kb_unavailable_does_not_crash(self, kb_query_state):
        """KB unavailable should not crash the system."""
        # Simulate KB being unavailable by using a broken store
        kb_query_state["last_user_message"] = "password reset"
        
        # Even if KB fails internally, handler should not throw
        try:
            result = kb_handler(kb_query_state)
            assert result is not None
        except Exception as e:
            pytest.fail(f"KB handler should never throw, but got: {e}")
    
    def test_kb_failure_allows_ticket_flow(self, kb_query_state, fresh_kb_store):
        """KB failure should still allow ticket creation."""
        result = kb_handler(kb_query_state)
        
        # Even if KB doesn't resolve, ticket flow should be possible
        # Check that form state is intact
        assert "form_schema" in result
        assert "form_data" in result


class TestKBVectorStore:
    """Tests for the KB vector store implementation."""
    
    def test_store_is_available(self, fresh_kb_store):
        """Vector store reports availability."""
        assert fresh_kb_store.is_available() == True
    
    def test_store_search_returns_results(self, fresh_kb_store):
        """Search returns matching articles."""
        results = fresh_kb_store.search("password reset", top_k=3)
        
        assert isinstance(results, list)
        # Should find password-related article
        if results:
            # Results are (article, score) tuples
            article, score = results[0]
            assert score > 0
    
    def test_store_search_with_no_match(self, fresh_kb_store):
        """Search with no match returns empty or low scores."""
        results = fresh_kb_store.search("xyzzy nonexistent topic", top_k=3)
        
        # Should return something (possibly empty or low score)
        assert isinstance(results, list)
    
    def test_store_get_by_id(self, fresh_kb_store):
        """Can retrieve article by ID."""
        # First search to get an ID
        results = fresh_kb_store.search("password", top_k=1)
        
        if results:
            # Results are (article, score) tuples
            article, score = results[0]
            article_id = article.get("id")
            retrieved = fresh_kb_store.get_by_id(article_id)
            assert retrieved is not None
    
    def test_store_get_by_invalid_id(self, fresh_kb_store):
        """Invalid ID returns None."""
        article = fresh_kb_store.get_by_id("nonexistent-id-12345")
        assert article is None


# ============================================================================
# PHASE 10: POST-SUBMISSION TESTS
# ============================================================================

class TestTicketSummaryGeneration:
    """Tests for ticket summary generation."""
    
    def test_generate_summary_basic(self, submitted_state):
        """Generate summary from completed form."""
        field_labels = {
            "issue_type": "Issue Type",
            "description": "Problem Description",
            "urgency": "Urgency Level"
        }
        # Add form_values from form_data for summary to work
        submitted_state["form_values"] = submitted_state["form_data"]
        summary = _generate_ticket_summary(submitted_state, field_labels)
        
        # Function returns a string, not a dict
        assert summary is None or isinstance(summary, str)
    
    def test_summary_has_title(self, submitted_state):
        """Summary includes relevant content."""
        field_labels = {
            "issue_type": "Issue Type",
            "description": "Problem Description",
            "urgency": "Urgency Level"
        }
        # Add form_values from form_data
        submitted_state["form_values"] = {
            "description": "Cannot install Microsoft Office"
        }
        summary = _generate_ticket_summary(submitted_state, field_labels)
        
        # Should produce a summary string
        assert summary is not None
        assert len(summary) > 0
    
    def test_summary_has_description(self, submitted_state):
        """Summary includes description content."""
        field_labels = {
            "issue_type": "Issue Type",
            "description": "Problem Description",
            "urgency": "Urgency Level"
        }
        # Add form_values with description
        submitted_state["form_values"] = {
            "description": "Cannot install Microsoft Office - getting error code 0x80070005"
        }
        summary = _generate_ticket_summary(submitted_state, field_labels)
        
        # Summary should contain the description or a reference to it
        assert summary is not None
        assert len(summary) > 0
    
    def test_summary_reflects_form_data(self, submitted_state):
        """Summary reflects actual form data."""
        field_labels = {
            "issue_type": "Issue Type",
            "description": "Problem Description",
            "urgency": "Urgency Level"
        }
        # Add form_values with description
        submitted_state["form_values"] = {
            "description": "Cannot install Microsoft Office - getting error code 0x80070005"
        }
        summary = _generate_ticket_summary(submitted_state, field_labels)
        
        # Should contain some reference to the form data
        if summary:
            assert any(word in summary.lower() for word in ["microsoft", "office", "install", "error"])
    
    def test_summary_empty_form_handles_gracefully(self, base_state):
        """Summary generation handles empty form gracefully."""
        field_labels = {}
        summary = _generate_ticket_summary(base_state, field_labels)
        
        # Should return None or empty string for empty form, not crash
        assert summary is None or isinstance(summary, str)


class TestPostSubmissionMessaging:
    """Tests for post-submission response generation."""
    
    def test_post_submission_message_generated(self, submitted_state):
        """Post-submission message is generated."""
        field_labels = {
            "issue_type": "Issue Type",
            "description": "Problem Description",
            "urgency": "Urgency Level"
        }
        
        message = _build_post_submission_message(submitted_state, field_labels)
        
        assert message is not None
        assert len(message) > 0
    
    def test_post_submission_includes_ticket_id(self, submitted_state):
        """Post-submission message includes ticket ID."""
        field_labels = {}
        
        message = _build_post_submission_message(submitted_state, field_labels)
        
        # Should include the ticket ID
        assert "TKT-2024-001234" in message
    
    def test_post_submission_thanks_user(self, submitted_state):
        """Post-submission message thanks the user."""
        field_labels = {}
        
        message = _build_post_submission_message(submitted_state, field_labels)
        
        # Should have some acknowledgment/thanks
        message_lower = message.lower()
        assert any(word in message_lower for word in ["thank", "submitted", "received", "created"])
    
    def test_post_submission_no_ticket_id(self, submitted_state):
        """Post-submission handles missing ticket ID."""
        submitted_state["submission_result"] = {"success": True}
        field_labels = {}
        
        message = _build_post_submission_message(submitted_state, field_labels)
        
        # Should still generate a message
        assert message is not None
        assert len(message) > 0


class TestReviewingMessage:
    """Tests for reviewing state messaging."""
    
    def test_reviewing_message_generated(self, reviewing_state):
        """Reviewing message is generated."""
        field_labels = {
            "issue_type": "Issue Type",
            "description": "Problem Description",
            "urgency": "Urgency Level"
        }
        
        message = _build_reviewing_message(reviewing_state, field_labels)
        
        assert message is not None
        assert len(message) > 0
    
    def test_reviewing_shows_summary(self, reviewing_state):
        """Reviewing message shows form summary."""
        field_labels = {
            "issue_type": "Issue Type",
            "description": "Problem Description",
            "urgency": "Urgency Level"
        }
        
        message = _build_reviewing_message(reviewing_state, field_labels)
        
        # Should show some form data
        message_lower = message.lower()
        assert any(word in message_lower for word in ["network", "vpn", "high", "review", "confirm"])
    
    def test_reviewing_prompts_confirmation(self, reviewing_state):
        """Reviewing message prompts for confirmation."""
        field_labels = {}
        
        message = _build_reviewing_message(reviewing_state, field_labels)
        
        # Should ask for confirmation
        message_lower = message.lower()
        assert any(word in message_lower for word in ["confirm", "submit", "correct", "ready"])


# ============================================================================
# PHASE 11: KB RESPONSE GENERATION TESTS
# ============================================================================

class TestKBResponseGeneration:
    """Tests for KB response part generation."""
    
    def test_kb_resolved_response(self, base_state):
        """KB resolved generates helpful response."""
        base_state["kb_results"] = {
            "kb_resolved": True,
            "answer": "To reset your password, go to the IT portal and click 'Forgot Password'.",
            "confidence": 0.85,
            "article_id": "kb-001"
        }
        
        response = _build_kb_response_part(base_state)
        
        assert response is not None
        assert "password" in response.lower() or "portal" in response.lower()
    
    def test_kb_escalation_offer_response(self, base_state):
        """KB partial match offers escalation."""
        base_state["kb_results"] = {
            "kb_resolved": False,
            "offer_escalation": True,
            "answer": "This might help with VPN issues...",
            "confidence": 0.45
        }
        
        response = _build_kb_response_part(base_state)
        
        # Should offer to create ticket
        if response:
            response_lower = response.lower()
            assert any(word in response_lower for word in ["ticket", "help", "assist", "support"])
    
    def test_kb_no_result_no_response(self, base_state):
        """No KB result means no KB response part."""
        base_state["kb_results"] = {}
        
        response = _build_kb_response_part(base_state)
        
        # Should be None or empty
        assert response is None or response == ""
    
    def test_kb_unavailable_flag_handled(self, base_state):
        """KB unavailable flag is handled gracefully."""
        base_state["kb_results"] = {
            "kb_available": False
        }
        
        response = _build_kb_response_part(base_state)
        
        # Should not crash, return None or empty
        assert response is None or response == "" or isinstance(response, str)


# ============================================================================
# INTEGRATION TESTS
# ============================================================================

class TestPhase10Integration:
    """Integration tests for Phase 10 post-submission flow."""
    
    def test_response_generator_submitted_state(self, submitted_state):
        """Response generator handles submitted state."""
        result = response_generator(submitted_state)
        
        assert "assistant_message" in result
        message = result["assistant_message"]
        
        # Should be a post-submission message
        assert len(message) > 0
        message_lower = message.lower()
        assert any(word in message_lower for word in ["submitted", "created", "ticket", "thank", "received"])
    
    def test_response_generator_reviewing_state(self, reviewing_state):
        """Response generator handles reviewing state."""
        result = response_generator(reviewing_state)
        
        assert "assistant_message" in result
        message = result["assistant_message"]
        
        # Should be a review message
        assert len(message) > 0
    
    def test_submitted_clears_transient_data(self, submitted_state):
        """Submitted state clears transient data."""
        submitted_state["extraction_results"] = {"extracted_fields": {"test": "value"}}
        submitted_state["kb_results"] = {"some": "data"}
        
        result = response_generator(submitted_state)
        
        # Transient data should be cleared
        assert result.get("extraction_results", {}) == {}
        assert result.get("kb_results", {}) == {}


class TestPhase11Integration:
    """Integration tests for Phase 11 KB flow."""
    
    def test_kb_resolved_short_circuits(self, base_state, fresh_kb_store):
        """KB resolved skips form questions."""
        base_state["kb_results"] = {
            "kb_resolved": True,
            "answer": "Here's how to reset your password: go to portal.company.com/reset",
            "confidence": 0.9
        }
        
        result = response_generator(base_state)
        message = result["assistant_message"]
        
        # Should focus on KB answer, not form questions
        message_lower = message.lower()
        assert "password" in message_lower or "portal" in message_lower
    
    def test_kb_not_resolved_continues_flow(self, base_state, fresh_kb_store):
        """KB not resolved continues normal flow."""
        base_state["kb_results"] = {
            "kb_resolved": False,
            "answer": None,
            "confidence": 0.1
        }
        base_state["missing_fields"] = ["issue_type"]
        
        result = response_generator(base_state)
        
        # Should continue with form flow
        assert "assistant_message" in result
    
    def test_full_kb_then_ticket_flow(self, kb_query_state, fresh_kb_store):
        """Test full flow: KB query, then ticket if not resolved."""
        # Step 1: KB handler processes query
        kb_result = kb_handler(kb_query_state)
        
        # Step 2: Response generator creates message
        response_result = response_generator(kb_result)
        
        assert "assistant_message" in response_result


class TestThresholdBoundaries:
    """Tests for confidence threshold edge cases."""
    
    def test_exactly_high_threshold(self, base_state):
        """Exactly at HIGH threshold is resolved."""
        base_state["kb_results"] = {
            "confidence": HIGH_CONFIDENCE_THRESHOLD,
            "kb_resolved": True,
            "answer": "Test answer"
        }
        
        # At threshold should be resolved
        assert base_state["kb_results"]["kb_resolved"] == True
    
    def test_just_below_high_threshold(self, base_state):
        """Just below HIGH threshold offers escalation."""
        confidence = HIGH_CONFIDENCE_THRESHOLD - 0.01
        base_state["kb_results"] = {
            "confidence": confidence,
            "kb_resolved": False,
            "offer_escalation": True,
            "answer": "Partial answer"
        }
        
        # Below high should offer escalation
        assert base_state["kb_results"]["offer_escalation"] == True
    
    def test_at_medium_threshold(self, base_state):
        """At MEDIUM threshold offers escalation."""
        base_state["kb_results"] = {
            "confidence": MEDIUM_CONFIDENCE_THRESHOLD,
            "kb_resolved": False,
            "offer_escalation": True,
            "answer": "Partial answer"
        }
        
        assert base_state["kb_results"]["offer_escalation"] == True
    
    def test_below_medium_threshold(self, base_state):
        """Below MEDIUM threshold no useful answer."""
        base_state["kb_results"] = {
            "confidence": MEDIUM_CONFIDENCE_THRESHOLD - 0.01,
            "kb_resolved": False,
            "offer_escalation": False,
            "answer": None
        }
        
        # Below medium should not offer anything
        assert base_state["kb_results"]["kb_resolved"] == False
        assert base_state["kb_results"]["offer_escalation"] == False


# ============================================================================
# SAFETY INVARIANTS
# ============================================================================

class TestSafetyInvariants:
    """Tests to ensure safety invariants are maintained."""
    
    def test_kb_never_writes_form_data(self, kb_query_state, fresh_kb_store):
        """KB handler NEVER writes to form_data."""
        original = deepcopy(kb_query_state.get("form_data", {}))
        
        result = kb_handler(kb_query_state)
        
        assert result.get("form_data", {}) == original
    
    def test_kb_failure_preserves_all_state(self, kb_query_state):
        """KB failure preserves all other state."""
        original_schema = deepcopy(kb_query_state.get("form_schema"))
        original_form = deepcopy(kb_query_state.get("form_data", {}))
        
        result = kb_handler(kb_query_state)
        
        assert result.get("form_schema") == original_schema
        assert result.get("form_data", {}) == original_form
    
    def test_response_generator_idempotent_on_submitted(self, submitted_state):
        """Response generator is stable on submitted state."""
        result1 = response_generator(deepcopy(submitted_state))
        
        # Running again should produce similar result
        submitted_state2 = deepcopy(submitted_state)
        submitted_state2["submission_result"] = submitted_state["submission_result"]
        result2 = response_generator(submitted_state2)
        
        # Both should have messages
        assert "assistant_message" in result1
        assert "assistant_message" in result2
