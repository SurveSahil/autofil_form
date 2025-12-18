"""
Phase 4 & 5 Test Suite
Tests for Intent Router, Schema Manager, and Field Extractor

Run with: python test_phase4_5.py
"""

import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.nodes.intent_router import (
    intent_router,
    INTENT_QUESTION,
    INTENT_TICKET,
    ROUTE_KB_HANDLER,
    ROUTE_FIELD_EXTRACTOR,
    ROUTE_TOPIC_RESET,
    ROUTE_CONTINUE,
)
from app.nodes.schema_manager import (
    schema_manager,
    get_schema_by_type,
)
from app.nodes.field_extractor import field_extractor


def make_state(**overrides) -> dict:
    """Create a test state with defaults."""
    base = {
        'messages': [],
        'message_classification': {},  # Dict with classification flags
        'current_intent': None,
        'routing_decision': None,
        'intent_history': [],
        'topic_change_detected': False,
        'kb_interaction_count': 0,
        'kb_active': False,
        'active_form_type': None,
        'form_schema': {},
        'required_field_ids': [],
        'optional_field_ids': [],
        'extracted_fields': {},
        'extraction_history': [],
        'form_values': {},
        'last_user_message': None,
    }
    base.update(overrides)
    return base


# ============================================================================
# INTENT ROUTER TESTS
# ============================================================================

class TestIntentRouter:
    """Tests for intent routing logic."""
    
    def test_question_routes_to_kb(self):
        """QUESTION classification should route to KB handler."""
        state = make_state(
            message_classification={'is_question': True},
        )
        result = intent_router(state)
        
        assert result['current_intent'] == INTENT_QUESTION
        assert result['routing_decision'] == ROUTE_KB_HANDLER
        print("  [PASS] Question routes to KB handler")
    
    def test_information_routes_to_extractor(self):
        """INFORMATION classification should route to field extractor."""
        state = make_state(
            message_classification={'is_information': True},
        )
        result = intent_router(state)
        
        assert result['current_intent'] == INTENT_TICKET
        assert result['routing_decision'] == ROUTE_FIELD_EXTRACTOR
        print("  [PASS] Information routes to field extractor")
    
    def test_topic_change_routes_to_reset(self):
        """TOPIC_CHANGE should route to reset regardless of other signals."""
        state = make_state(
            message_classification={'is_topic_change': True, 'is_information': True},
        )
        result = intent_router(state)
        
        assert result['topic_change_detected'] == True
        assert result['routing_decision'] == ROUTE_TOPIC_RESET
        print("  [PASS] Topic change routes to reset")
    
    def test_command_routes_to_extractor(self):
        """COMMAND classification should route to field extractor."""
        state = make_state(
            message_classification={'is_command': True},
        )
        result = intent_router(state)
        
        assert result['routing_decision'] == ROUTE_FIELD_EXTRACTOR
        print("  [PASS] Command routes to field extractor")
    
    def test_affirmation_routes_to_continue(self):
        """AFFIRMATION with no current intent should route to continue."""
        state = make_state(
            message_classification={'is_affirmation': True},
            current_intent=None,
        )
        result = intent_router(state)
        
        assert result['routing_decision'] == ROUTE_CONTINUE
        print("  [PASS] Affirmation routes to continue")
    
    def test_negation_routes_to_continue(self):
        """NEGATION should route to continue."""
        state = make_state(
            message_classification={'is_negation': True},
            current_intent=None,
        )
        result = intent_router(state)
        
        assert result['routing_decision'] == ROUTE_CONTINUE
        print("  [PASS] Negation routes to continue")
    
    def test_intent_history_tracking(self):
        """Intent history should be preserved and appended."""
        initial_history = [{'intent': INTENT_QUESTION}]
        state = make_state(
            message_classification={'is_information': True},
            intent_history=initial_history.copy(),
        )
        result = intent_router(state)
        
        assert len(result['intent_history']) == 2
        assert result['intent_history'][0]['intent'] == INTENT_QUESTION
        assert result['intent_history'][1]['intent'] == INTENT_TICKET
        print("  [PASS] Intent history tracking works")
    
    def test_kb_interaction_increment(self):
        """KB handler routing should increment interaction count."""
        state = make_state(
            message_classification={'is_question': True},
            kb_interaction_count=2,
        )
        result = intent_router(state)
        
        assert result['kb_interaction_count'] == 3
        print("  [PASS] KB interaction count increments")
    
    def test_no_classification_fallback(self):
        """Missing classification should return original state unchanged."""
        state = make_state(
            message_classification={},  # Empty classification
        )
        result = intent_router(state)
        
        # With no classification, state should be returned unchanged
        assert result['routing_decision'] is None
        print("  [PASS] No classification falls back to unchanged state")


# ============================================================================
# SCHEMA MANAGER TESTS
# ============================================================================

class TestSchemaManager:
    """Tests for schema management logic."""
    
    def test_ticket_intent_gets_it_support_schema(self):
        """INTENT_TICKET with IT keywords should get IT support schema."""
        state = make_state(
            current_intent=INTENT_TICKET,
            messages=[
                {'role': 'user', 'content': 'My laptop is not working'}
            ],
        )
        result = schema_manager(state)
        
        assert result['form_schema'].get('form_type') == 'it_support'
        assert 'email' in result['required_field_ids']
        assert 'description' in result['required_field_ids']
        print("  [PASS] Ticket intent gets IT support schema")
    
    def test_question_intent_gets_default_schema(self):
        """INTENT_QUESTION should get default schema."""
        state = make_state(
            current_intent=INTENT_QUESTION,
        )
        result = schema_manager(state)
        
        assert result['form_schema'].get('form_type') == 'default'
        print("  [PASS] Question intent gets default schema")
    
    def test_schema_has_required_fields(self):
        """Schema should populate required field IDs."""
        state = make_state(
            current_intent=INTENT_TICKET,
            messages=[{'role': 'user', 'content': 'Computer problem'}],
        )
        result = schema_manager(state)
        
        assert len(result['required_field_ids']) > 0
        assert isinstance(result['required_field_ids'], list)
        print("  [PASS] Schema populates required field IDs")
    
    def test_schema_has_optional_fields(self):
        """Schema should populate optional field IDs."""
        state = make_state(
            current_intent=INTENT_TICKET,
            messages=[{'role': 'user', 'content': 'Computer problem'}],
        )
        result = schema_manager(state)
        
        assert isinstance(result['optional_field_ids'], list)
        print("  [PASS] Schema populates optional field IDs")
    
    def test_get_schema_by_type(self):
        """get_schema_by_type should return correct schema."""
        schema = get_schema_by_type('bug_report')
        
        assert schema is not None
        assert schema.get('form_type') == 'bug_report'
        assert 'steps_to_reproduce' in [f['field_id'] for f in schema.get('required_fields', [])]
        print("  [PASS] get_schema_by_type returns correct schema")
    
    def test_default_schema_on_no_intent(self):
        """Missing intent should fall back to general inquiry schema."""
        state = make_state(
            current_intent=None,
        )
        result = schema_manager(state)
        
        # With no intent, should default to general_inquiry
        assert result['form_schema'].get('form_type') == 'general_inquiry'
        print("  [PASS] Default schema on no intent")
    
    def test_schema_field_constraints(self):
        """Schema fields should include constraints."""
        schema = get_schema_by_type('it_support')
        email_field = next(
            (f for f in schema['required_fields'] if f['field_id'] == 'email'),
            None
        )
        
        assert email_field is not None
        assert 'constraints' in email_field
        assert email_field['constraints'].get('pattern') == 'email'
        print("  [PASS] Schema fields include constraints")


# ============================================================================
# FIELD EXTRACTOR TESTS
# ============================================================================

class TestFieldExtractor:
    """Tests for field extraction logic."""
    
    def test_extracts_email(self):
        """Should extract email addresses."""
        state = make_state(
            messages=[
                {'role': 'user', 'content': 'My email is john.doe@example.com'}
            ],
            routing_decision='field_extractor',
        )
        result = field_extractor(state)
        
        assert 'email' in result['extracted_fields']
        assert 'john.doe@example.com' == result['extracted_fields']['email']['value']
        assert result['extracted_fields']['email']['confidence'] > 0.5
        print("  [PASS] Extracts email addresses")
    
    def test_extracts_phone(self):
        """Should extract phone numbers."""
        state = make_state(
            messages=[
                {'role': 'user', 'content': 'Call me at 555-123-4567'}
            ],
            routing_decision='field_extractor',
        )
        result = field_extractor(state)
        
        assert 'phone' in result['extracted_fields']
        assert '5551234567' == result['extracted_fields']['phone']['value']
        print("  [PASS] Extracts phone numbers")
    
    def test_extracts_name(self):
        """Should extract names with indicators (requires first + last name)."""
        state = make_state(
            messages=[
                {'role': 'user', 'content': 'My name is John Smith'}
            ],
            routing_decision='field_extractor',
        )
        result = field_extractor(state)
        
        assert 'name' in result['extracted_fields']
        assert 'John Smith' in result['extracted_fields']['name']['value']
        print("  [PASS] Extracts names")
    
    def test_extracts_device_id(self):
        """Should extract device/asset IDs."""
        state = make_state(
            messages=[
                {'role': 'user', 'content': 'The laptop is ENG-LT-4498'}
            ],
            routing_decision='field_extractor',
        )
        result = field_extractor(state)
        
        assert 'device_id' in result['extracted_fields']
        assert 'ENG-LT-4498' in result['extracted_fields']['device_id']['value']
        print("  [PASS] Extracts device IDs")
    
    def test_extracts_category(self):
        """Should extract issue category."""
        state = make_state(
            messages=[
                {'role': 'user', 'content': 'My laptop is not working, hardware issue'}
            ],
            routing_decision='field_extractor',
        )
        result = field_extractor(state)
        
        assert 'category' in result['extracted_fields']
        assert result['extracted_fields']['category']['value'] == 'hardware'
        print("  [PASS] Extracts category")
    
    def test_extracts_priority(self):
        """Should extract priority indicators."""
        state = make_state(
            messages=[
                {'role': 'user', 'content': 'This is urgent, I need help immediately!'}
            ],
            routing_decision='field_extractor',
        )
        result = field_extractor(state)
        
        assert 'priority' in result['extracted_fields']
        assert result['extracted_fields']['priority']['value'] == 'critical'
        print("  [PASS] Extracts priority")
    
    def test_extracts_location(self):
        """Should extract location information."""
        state = make_state(
            messages=[
                {'role': 'user', 'content': 'I am in Room 205 on the second floor'}
            ],
            routing_decision='field_extractor',
        )
        result = field_extractor(state)
        
        assert 'location' in result['extracted_fields']
        print("  [PASS] Extracts location")
    
    def test_builds_description(self):
        """Should build description from conversation."""
        state = make_state(
            messages=[
                {'role': 'user', 'content': 'I have a problem with my laptop. It keeps crashing when I open Chrome.'}
            ],
            routing_decision='field_extractor',
        )
        result = field_extractor(state)
        
        assert 'description' in result['extracted_fields']
        assert 'crashing' in result['extracted_fields']['description']['value']
        print("  [PASS] Builds description from conversation")
    
    def test_confidence_boost_for_repeated(self):
        """Repeated values should get confidence boost."""
        state = make_state(
            messages=[
                {'role': 'user', 'content': 'My email is john@example.com'},
                {'role': 'user', 'content': 'Yes, john@example.com is correct'},
            ],
            routing_decision='field_extractor',
        )
        result = field_extractor(state)
        
        assert 'email' in result['extracted_fields']
        # Repeated email should have higher confidence
        assert result['extracted_fields']['email']['confidence'] > 0.7
        print("  [PASS] Confidence boost for repeated values")
    
    def test_extraction_history_tracked(self):
        """Extraction history should be appended."""
        state = make_state(
            messages=[
                {'role': 'user', 'content': 'My email is test@example.com'}
            ],
            routing_decision='field_extractor',
            extraction_history=[{'timestamp': '2024-01-01', 'fields_extracted': []}],
        )
        result = field_extractor(state)
        
        assert len(result['extraction_history']) == 2
        assert 'email' in result['extraction_history'][-1]['fields_extracted']
        print("  [PASS] Extraction history is tracked")
    
    def test_skips_non_user_messages(self):
        """Should only extract from user messages."""
        state = make_state(
            messages=[
                {'role': 'assistant', 'content': 'My email is bot@example.com'},
                {'role': 'user', 'content': 'My email is user@example.com'},
            ],
            routing_decision='field_extractor',
        )
        result = field_extractor(state)
        
        assert 'email' in result['extracted_fields']
        assert result['extracted_fields']['email']['value'] == 'user@example.com'
        print("  [PASS] Only extracts from user messages")
    
    def test_no_extraction_without_routing(self):
        """Should not extract if not routed to field_extractor."""
        state = make_state(
            messages=[
                {'role': 'user', 'content': 'My email is test@example.com'}
            ],
            routing_decision='kb_handler',  # Not routed to extractor
        )
        result = field_extractor(state)
        
        assert result.get('extracted_fields', {}) == {}
        print("  [PASS] No extraction without proper routing")
    
    def test_multiple_fields_in_one_message(self):
        """Should extract multiple fields from single message."""
        state = make_state(
            messages=[
                {'role': 'user', 'content': 'My name is Jane Doe, email jane@test.com, phone 123-456-7890'}
            ],
            routing_decision='field_extractor',
        )
        result = field_extractor(state)
        
        # Name requires at least first + last name
        assert 'name' in result['extracted_fields']
        assert 'email' in result['extracted_fields']
        assert 'phone' in result['extracted_fields']
        print("  [PASS] Extracts multiple fields from single message")


# ============================================================================
# TEST RUNNER
# ============================================================================

def run_all_tests():
    """Run all Phase 4 & 5 tests."""
    passed = 0
    failed = 0
    
    print("\n" + "=" * 60)
    print("PHASE 4 & 5 TEST SUITE")
    print("=" * 60)
    
    # Run Intent Router tests
    print("\n--- Intent Router Tests ---")
    router_tests = TestIntentRouter()
    for method in dir(router_tests):
        if method.startswith('test_'):
            try:
                getattr(router_tests, method)()
                passed += 1
            except AssertionError as e:
                print(f"  [FAIL] {method}: {e}")
                failed += 1
            except Exception as e:
                print(f"  [ERROR] {method}: {e}")
                failed += 1
    
    # Run Schema Manager tests
    print("\n--- Schema Manager Tests ---")
    schema_tests = TestSchemaManager()
    for method in dir(schema_tests):
        if method.startswith('test_'):
            try:
                getattr(schema_tests, method)()
                passed += 1
            except AssertionError as e:
                print(f"  [FAIL] {method}: {e}")
                failed += 1
            except Exception as e:
                print(f"  [ERROR] {method}: {e}")
                failed += 1
    
    # Run Field Extractor tests
    print("\n--- Field Extractor Tests ---")
    extractor_tests = TestFieldExtractor()
    for method in dir(extractor_tests):
        if method.startswith('test_'):
            try:
                getattr(extractor_tests, method)()
                passed += 1
            except AssertionError as e:
                print(f"  [FAIL] {method}: {e}")
                failed += 1
            except Exception as e:
                print(f"  [ERROR] {method}: {e}")
                failed += 1
    
    # Summary
    print("\n" + "=" * 60)
    print(f"RESULTS: {passed} passed, {failed} failed")
    print("=" * 60)
    
    if failed == 0:
        print("\n[OK] All Phase 4 & 5 tests passed!")
    else:
        print(f"\n[WARNING] {failed} test(s) failed!")
    
    return failed == 0


if __name__ == '__main__':
    success = run_all_tests()
    sys.exit(0 if success else 1)
