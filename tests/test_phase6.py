"""
Phase 6 Test Suite: Field Merger with Invariant Enforcement

Tests the deterministic, rule-based merging of extracted fields into form state.
This is the LAST LINE OF DEFENSE between AI output and user data.

Run with: python test_phase6.py
"""

import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.nodes.field_merger import (
    field_merger,
    MergeDecision,
    CONFIDENCE_HIGH_THRESHOLD,
    CONFIDENCE_MEDIUM_THRESHOLD,
    _check_inv1_user_modified,
    _check_inv2_confidence_threshold,
    _check_inv3_existing_value,
    _evaluate_merge_decision,
)


def make_state(**overrides) -> dict:
    """Create a test state with defaults."""
    base = {
        'messages': [],
        'message_classification': {},
        'current_intent': 'ticket',
        'routing_decision': 'field_extractor',  # Required for merger to run
        'extracted_fields': {},
        'form_values': {},
        'required_field_ids': ['name', 'email', 'description'],
        'optional_field_ids': ['phone', 'device_id', 'location', 'priority', 'category'],
        'merge_audit': [],
        'form_schema': {'form_type': 'it_support'},
    }
    base.update(overrides)
    return base


# ============================================================================
# INV-1: USER-MODIFIED FIELD PROTECTION TESTS
# ============================================================================

class TestINV1UserModifiedProtection:
    """Tests for INV-1: NEVER overwrite user-modified fields."""
    
    def test_skip_user_modified_field(self):
        """User-modified fields must NEVER be overwritten, even with confidence 1.0."""
        state = make_state(
            extracted_fields={
                'email': {
                    'value': 'ai_extracted@example.com',
                    'confidence': 1.0,  # Maximum confidence
                }
            },
            form_values={
                'email': {
                    'value': 'user_typed@example.com',
                    'user_modified': True,  # User edited this!
                    'confidence': 0.0,
                }
            }
        )
        
        result = field_merger(state)
        
        # Form value must remain unchanged
        assert result['form_values']['email']['value'] == 'user_typed@example.com'
        assert result['form_values']['email']['user_modified'] == True
        
        # Audit must record the skip
        audit = result['merge_audit'][-1]
        assert 'email' in audit['fields_skipped']
        
        # Check specific audit entry
        email_audit = next(e for e in audit['audit_entries'] if e['field_id'] == 'email')
        assert email_audit['decision'] == MergeDecision.SKIPPED_USER_MODIFIED.value
        assert 'INV-1' in email_audit['reason']
        
        print("  [PASS] INV-1: User-modified field protected (confidence 1.0 rejected)")
    
    def test_user_modified_false_allows_merge(self):
        """Non-user-modified fields CAN be updated."""
        state = make_state(
            extracted_fields={
                'email': {
                    'value': 'new@example.com',
                    'confidence': 0.9,
                }
            },
            form_values={
                'email': {
                    'value': 'old@example.com',
                    'user_modified': False,  # System-filled, not user-modified
                    'confidence': 0.7,
                }
            }
        )
        
        result = field_merger(state)
        
        # Value should be updated (higher confidence, not user-modified)
        assert result['form_values']['email']['value'] == 'new@example.com'
        print("  [PASS] INV-1: Non-user-modified field can be updated")
    
    def test_simple_value_without_metadata(self):
        """Simple values without metadata should be treated as non-user-modified."""
        state = make_state(
            extracted_fields={
                'email': {
                    'value': 'new@example.com',
                    'confidence': 0.85,
                }
            },
            form_values={
                'email': 'simple_value@example.com'  # No metadata dict
            }
        )
        
        result = field_merger(state)
        
        # Should be updated since no user_modified flag exists
        assert result['form_values']['email']['value'] == 'new@example.com'
        print("  [PASS] INV-1: Simple value without metadata treated as non-user-modified")


# ============================================================================
# INV-2: CONFIDENCE-GATED AUTOFILL TESTS
# ============================================================================

class TestINV2ConfidenceThreshold:
    """Tests for INV-2: Only high-confidence extractions are applied."""
    
    def test_high_confidence_applied(self):
        """Fields with confidence >= 0.8 should be applied."""
        state = make_state(
            extracted_fields={
                'email': {
                    'value': 'high@example.com',
                    'confidence': 0.85,
                }
            },
            form_values={}
        )
        
        result = field_merger(state)
        
        assert 'email' in result['form_values']
        assert result['form_values']['email']['value'] == 'high@example.com'
        print(f"  [PASS] INV-2: High confidence (0.85 >= {CONFIDENCE_HIGH_THRESHOLD}) applied")
    
    def test_medium_confidence_skipped(self):
        """Fields with confidence 0.5-0.8 should NOT be applied."""
        state = make_state(
            extracted_fields={
                'email': {
                    'value': 'medium@example.com',
                    'confidence': 0.65,  # Medium confidence
                }
            },
            form_values={}
        )
        
        result = field_merger(state)
        
        # Should NOT be applied to form
        assert 'email' not in result['form_values'] or \
               result['form_values'].get('email', {}).get('value') != 'medium@example.com'
        
        # But should be recorded in audit
        audit = result['merge_audit'][-1]
        assert 'email' in audit['fields_skipped']
        
        email_audit = next(e for e in audit['audit_entries'] if e['field_id'] == 'email')
        assert email_audit['decision'] == MergeDecision.SKIPPED_LOW_CONFIDENCE.value
        assert 'INV-2' in email_audit['reason']
        
        print(f"  [PASS] INV-2: Medium confidence (0.65 < {CONFIDENCE_HIGH_THRESHOLD}) skipped")
    
    def test_low_confidence_skipped(self):
        """Fields with confidence < 0.5 should be ignored."""
        state = make_state(
            extracted_fields={
                'email': {
                    'value': 'low@example.com',
                    'confidence': 0.3,
                }
            },
            form_values={}
        )
        
        result = field_merger(state)
        
        assert 'email' not in result['form_values'] or \
               result['form_values'].get('email', {}).get('value') != 'low@example.com'
        print(f"  [PASS] INV-2: Low confidence (0.3 < {CONFIDENCE_MEDIUM_THRESHOLD}) ignored")
    
    def test_exact_threshold_applied(self):
        """Confidence exactly at threshold (0.8) should be applied."""
        state = make_state(
            extracted_fields={
                'email': {
                    'value': 'threshold@example.com',
                    'confidence': CONFIDENCE_HIGH_THRESHOLD,  # Exactly 0.8
                }
            },
            form_values={}
        )
        
        result = field_merger(state)
        
        assert 'email' in result['form_values']
        assert result['form_values']['email']['value'] == 'threshold@example.com'
        print(f"  [PASS] INV-2: Exact threshold ({CONFIDENCE_HIGH_THRESHOLD}) applied")


# ============================================================================
# INV-3: NO SILENT OVERWRITES TESTS
# ============================================================================

class TestINV3NoSilentOverwrites:
    """Tests for INV-3: Only update if new confidence is STRICTLY higher."""
    
    def test_higher_confidence_updates(self):
        """Higher confidence extraction should update existing value."""
        state = make_state(
            extracted_fields={
                'email': {
                    'value': 'better@example.com',
                    'confidence': 0.95,
                }
            },
            form_values={
                'email': {
                    'value': 'old@example.com',
                    'confidence': 0.85,
                    'user_modified': False,
                }
            }
        )
        
        result = field_merger(state)
        
        assert result['form_values']['email']['value'] == 'better@example.com'
        
        audit = result['merge_audit'][-1]
        email_audit = next(e for e in audit['audit_entries'] if e['field_id'] == 'email')
        assert email_audit['decision'] == MergeDecision.UPDATED_HIGHER_CONFIDENCE.value
        
        print("  [PASS] INV-3: Higher confidence (0.95 > 0.85) updates value")
    
    def test_equal_confidence_skipped(self):
        """Equal confidence should NOT overwrite existing value."""
        state = make_state(
            extracted_fields={
                'email': {
                    'value': 'new@example.com',
                    'confidence': 0.85,
                }
            },
            form_values={
                'email': {
                    'value': 'existing@example.com',
                    'confidence': 0.85,  # Same confidence
                    'user_modified': False,
                }
            }
        )
        
        result = field_merger(state)
        
        # Existing value should be preserved
        assert result['form_values']['email']['value'] == 'existing@example.com'
        
        audit = result['merge_audit'][-1]
        email_audit = next(e for e in audit['audit_entries'] if e['field_id'] == 'email')
        assert email_audit['decision'] == MergeDecision.SKIPPED_EXISTING_HIGHER.value
        
        print("  [PASS] INV-3: Equal confidence (0.85 == 0.85) does not overwrite")
    
    def test_lower_confidence_skipped(self):
        """Lower confidence should NOT overwrite existing value."""
        state = make_state(
            extracted_fields={
                'email': {
                    'value': 'worse@example.com',
                    'confidence': 0.80,
                }
            },
            form_values={
                'email': {
                    'value': 'better@example.com',
                    'confidence': 0.90,
                    'user_modified': False,
                }
            }
        )
        
        result = field_merger(state)
        
        # Higher confidence existing value preserved
        assert result['form_values']['email']['value'] == 'better@example.com'
        print("  [PASS] INV-3: Lower confidence (0.80 < 0.90) does not overwrite")


# ============================================================================
# INV-4: AUDITABILITY TESTS
# ============================================================================

class TestINV4Auditability:
    """Tests for INV-4: Every merge decision must be traceable."""
    
    def test_audit_entry_created_for_applied(self):
        """Applied fields should have audit entries."""
        state = make_state(
            extracted_fields={
                'email': {
                    'value': 'test@example.com',
                    'confidence': 0.9,
                }
            },
            form_values={}
        )
        
        result = field_merger(state)
        
        audit = result['merge_audit'][-1]
        assert 'audit_entries' in audit
        assert len(audit['audit_entries']) == 1
        
        entry = audit['audit_entries'][0]
        assert entry['field_id'] == 'email'
        assert entry['decision'] == MergeDecision.APPLIED.value
        assert 'timestamp' in entry
        assert entry['extracted_value'] == 'test@example.com'
        assert entry['extracted_confidence'] == 0.9
        
        print("  [PASS] INV-4: Applied field has complete audit entry")
    
    def test_audit_entry_created_for_skipped(self):
        """Skipped fields should also have audit entries."""
        state = make_state(
            extracted_fields={
                'email': {
                    'value': 'test@example.com',
                    'confidence': 0.5,  # Below threshold
                }
            },
            form_values={}
        )
        
        result = field_merger(state)
        
        audit = result['merge_audit'][-1]
        entry = audit['audit_entries'][0]
        
        assert entry['field_id'] == 'email'
        assert entry['decision'] == MergeDecision.SKIPPED_LOW_CONFIDENCE.value
        assert 'reason' in entry
        assert 'timestamp' in entry
        
        print("  [PASS] INV-4: Skipped field has complete audit entry")
    
    def test_merge_summary_complete(self):
        """Merge summary should include all relevant information."""
        state = make_state(
            extracted_fields={
                'email': {'value': 'applied@example.com', 'confidence': 0.9},
                'phone': {'value': '123', 'confidence': 0.4},  # Low confidence
            },
            form_values={}
        )
        
        result = field_merger(state)
        
        audit = result['merge_audit'][-1]
        assert 'timestamp' in audit
        assert audit['total_candidates'] == 2
        assert 'email' in audit['fields_applied']
        assert 'phone' in audit['fields_skipped']
        assert len(audit['audit_entries']) == 2
        
        print("  [PASS] INV-4: Merge summary is complete and accurate")


# ============================================================================
# SCHEMA VALIDATION TESTS
# ============================================================================

class TestSchemaValidation:
    """Tests for schema-based field validation."""
    
    def test_field_not_in_schema_skipped(self):
        """Fields not in schema should be skipped safely."""
        state = make_state(
            extracted_fields={
                'unknown_field': {
                    'value': 'some value',
                    'confidence': 0.95,
                }
            },
            form_values={},
            required_field_ids=['name', 'email'],
            optional_field_ids=['phone'],
        )
        
        result = field_merger(state)
        
        assert 'unknown_field' not in result['form_values']
        
        audit = result['merge_audit'][-1]
        entry = audit['audit_entries'][0]
        assert entry['decision'] == MergeDecision.SKIPPED_NOT_IN_SCHEMA.value
        
        print("  [PASS] Field not in schema is safely skipped")
    
    def test_required_field_applied(self):
        """Required fields in schema should be applied."""
        state = make_state(
            extracted_fields={
                'email': {'value': 'test@example.com', 'confidence': 0.85},
            },
            required_field_ids=['email'],
            optional_field_ids=[],
        )
        
        result = field_merger(state)
        
        assert 'email' in result['form_values']
        print("  [PASS] Required field in schema is applied")
    
    def test_optional_field_applied(self):
        """Optional fields in schema should be applied."""
        state = make_state(
            extracted_fields={
                'phone': {'value': '555-1234', 'confidence': 0.85},
            },
            required_field_ids=['email'],
            optional_field_ids=['phone'],
        )
        
        result = field_merger(state)
        
        assert 'phone' in result['form_values']
        print("  [PASS] Optional field in schema is applied")


# ============================================================================
# EDGE CASES AND INTEGRATION TESTS
# ============================================================================

class TestEdgeCases:
    """Tests for edge cases and integration scenarios."""
    
    def test_empty_extraction_no_changes(self):
        """Empty extractions should not modify form state."""
        state = make_state(
            extracted_fields={},
            form_values={'email': {'value': 'existing@example.com', 'user_modified': False}},
        )
        
        result = field_merger(state)
        
        # No merge audit should be added for empty extraction
        assert len(result.get('merge_audit', [])) == 0
        print("  [PASS] Empty extraction causes no changes")
    
    def test_wrong_routing_no_changes(self):
        """Wrong routing decision should skip merging."""
        state = make_state(
            routing_decision='kb_handler',  # Not field_extractor
            extracted_fields={
                'email': {'value': 'test@example.com', 'confidence': 0.9},
            },
        )
        
        result = field_merger(state)
        
        assert 'email' not in result.get('form_values', {})
        print("  [PASS] Wrong routing decision skips merging")
    
    def test_null_value_skipped(self):
        """Null or empty values should be skipped."""
        state = make_state(
            extracted_fields={
                'email': {'value': None, 'confidence': 0.9},
                'phone': {'value': '', 'confidence': 0.85},
                'name': {'value': '   ', 'confidence': 0.9},  # Whitespace only
            },
        )
        
        result = field_merger(state)
        
        # None of these should be applied
        for field in ['email', 'phone', 'name']:
            if field in result['form_values']:
                field_data = result['form_values'][field]
                if isinstance(field_data, dict):
                    assert field_data.get('value') not in [None, '', '   ']
        
        print("  [PASS] Null/empty values are skipped")
    
    def test_multiple_fields_processed(self):
        """Multiple fields should all be processed correctly."""
        state = make_state(
            extracted_fields={
                'email': {'value': 'test@example.com', 'confidence': 0.9},
                'phone': {'value': '555-1234', 'confidence': 0.85},
                'name': {'value': 'John Doe', 'confidence': 0.5},  # Below threshold
            },
            form_values={},
        )
        
        result = field_merger(state)
        
        # High confidence fields applied
        assert result['form_values']['email']['value'] == 'test@example.com'
        assert result['form_values']['phone']['value'] == '555-1234'
        
        # Low confidence field skipped
        assert 'name' not in result['form_values'] or \
               result['form_values'].get('name', {}).get('value') != 'John Doe'
        
        print("  [PASS] Multiple fields processed according to rules")
    
    def test_form_values_metadata_complete(self):
        """Applied values should have complete metadata."""
        state = make_state(
            extracted_fields={
                'email': {
                    'value': 'test@example.com',
                    'confidence': 0.9,
                    'source_message_index': 2,
                },
            },
        )
        
        result = field_merger(state)
        
        email_data = result['form_values']['email']
        assert email_data['value'] == 'test@example.com'
        assert email_data['confidence'] == 0.9
        assert email_data['source'] == 'chat'
        assert email_data['source_message_index'] == 2
        assert email_data['user_modified'] == False
        assert email_data['system_filled'] == True
        assert 'applied_timestamp' in email_data
        
        print("  [PASS] Applied values have complete metadata")


# ============================================================================
# COMBINED INVARIANT TESTS
# ============================================================================

class TestCombinedInvariants:
    """Tests for scenarios involving multiple invariants."""
    
    def test_user_modified_trumps_high_confidence(self):
        """INV-1 (user-modified) takes precedence over high confidence."""
        state = make_state(
            extracted_fields={
                'email': {'value': 'ai@example.com', 'confidence': 1.0},
            },
            form_values={
                'email': {
                    'value': 'user@example.com',
                    'user_modified': True,
                    'confidence': 0.0,  # Even zero confidence user value is protected
                }
            },
        )
        
        result = field_merger(state)
        
        assert result['form_values']['email']['value'] == 'user@example.com'
        print("  [PASS] INV-1 trumps INV-2: User-modified protected despite 1.0 confidence")
    
    def test_evaluation_order_correct(self):
        """
        Evaluation order should be:
        1. Schema check
        2. User-modified check (INV-1)
        3. Confidence check (INV-2)
        4. Existing value check (INV-3)
        """
        # Test that schema check happens first
        state1 = make_state(
            extracted_fields={
                'unknown': {'value': 'test', 'confidence': 1.0},
            },
            required_field_ids=[],
            optional_field_ids=[],
        )
        result1 = field_merger(state1)
        audit1 = result1['merge_audit'][-1]['audit_entries'][0]
        assert audit1['decision'] == MergeDecision.SKIPPED_NOT_IN_SCHEMA.value
        
        print("  [PASS] Evaluation order is correct (schema first)")


# ============================================================================
# TEST RUNNER
# ============================================================================

def run_all_tests():
    """Run all Phase 6 tests."""
    passed = 0
    failed = 0
    
    print("\n" + "=" * 70)
    print("PHASE 6 TEST SUITE: Field Merger with Invariant Enforcement")
    print("=" * 70)
    print(f"\nConfidence Thresholds: HIGH >= {CONFIDENCE_HIGH_THRESHOLD}, MEDIUM >= {CONFIDENCE_MEDIUM_THRESHOLD}")
    
    test_classes = [
        ("INV-1: User-Modified Protection", TestINV1UserModifiedProtection),
        ("INV-2: Confidence Threshold", TestINV2ConfidenceThreshold),
        ("INV-3: No Silent Overwrites", TestINV3NoSilentOverwrites),
        ("INV-4: Auditability", TestINV4Auditability),
        ("Schema Validation", TestSchemaValidation),
        ("Edge Cases", TestEdgeCases),
        ("Combined Invariants", TestCombinedInvariants),
    ]
    
    for section_name, test_class in test_classes:
        print(f"\n--- {section_name} ---")
        test_instance = test_class()
        
        for method in dir(test_instance):
            if method.startswith('test_'):
                try:
                    getattr(test_instance, method)()
                    passed += 1
                except AssertionError as e:
                    print(f"  [FAIL] {method}: {e}")
                    failed += 1
                except Exception as e:
                    print(f"  [ERROR] {method}: {e}")
                    failed += 1
    
    print("\n" + "=" * 70)
    print(f"RESULTS: {passed} passed, {failed} failed")
    print("=" * 70)
    
    if failed == 0:
        print("\n[OK] All Phase 6 tests passed!")
        print("\nInvariants Enforced:")
        print("  [X] INV-1: User-modified fields NEVER overwritten")
        print("  [X] INV-2: Only high-confidence fields applied")
        print("  [X] INV-3: No silent overwrites (higher confidence required)")
        print("  [X] INV-4: All decisions are auditable")
    else:
        print(f"\n[WARNING] {failed} test(s) failed!")
    
    return failed == 0


if __name__ == '__main__':
    success = run_all_tests()
    sys.exit(0 if success else 1)
