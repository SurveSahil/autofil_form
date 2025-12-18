"""
Phase 3 Test Suite - Message Classification

This script demonstrates the deterministic message classification implemented
in chat_controller.py. It tests all message types defined in the Phase 3 spec.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.graph import graph
from app.state import GlobalState


def test_message_classification(test_message: str, expected_type: str):
    """
    Test a single message and verify classification.
    
    Args:
        test_message: The user message to classify
        expected_type: Expected classification flag (e.g., 'is_question')
    """
    state: GlobalState = {
        "messages": [],
        "current_intent": None,
        "extracted_fields": {},
        "active_form_type": None,
        "form_values": {},
        "missing_fields": [],
        "active_tab": "chat",
        "validation_status": "incomplete",
        "kb_active": False,
        "session_status": "active",
        "last_user_message": test_message,
        "message_classification": {},
    }
    
    # Run through graph
    result = graph.invoke(state)
    classification = result.get('message_classification', {})
    
    # Find which flag is True
    actual_type = [k for k, v in classification.items() if v]
    actual_type = actual_type[0] if actual_type else "none"
    
    # Check if it matches expected
    passed = expected_type in [k for k, v in classification.items() if v]
    status = "[PASS]" if passed else "[FAIL]"
    
    print(f"{status} | {expected_type:20s} | {test_message}")
    if not passed:
        print(f"       Expected: {expected_type}, Got: {actual_type}")
    
    return passed


def run_all_tests():
    """Run comprehensive test suite for all message types."""
    
    print("=" * 80)
    print("PHASE 3: MESSAGE CLASSIFICATION TEST SUITE")
    print("=" * 80)
    print()
    
    total_tests = 0
    passed_tests = 0
    
    # Test Questions
    print("[QUESTIONS] Testing QUESTION Classification:")
    print("-" * 80)
    question_tests = [
        ("How do I reset my password?", "is_question"),
        ("What is the student safety policy?", "is_question"),
        ("Where can I find help?", "is_question"),
        ("When does the system update?", "is_question"),
        ("Why is my account locked?", "is_question"),
        ("Can you help me with this?", "is_question"),
        ("Could you explain the process?", "is_question"),
        ("Tell me about network issues", "is_question"),
    ]
    for msg, expected in question_tests:
        total_tests += 1
        if test_message_classification(msg, expected):
            passed_tests += 1
    
    print()
    
    # Test Commands
    print("[COMMANDS] Testing COMMAND Classification:")
    print("-" * 80)
    command_tests = [
        ("Create a ticket", "is_command"),
        ("Submit the form", "is_command"),
        ("Cancel this request", "is_command"),
        ("Reset everything", "is_command"),
        ("Clear the form", "is_command"),
        ("Start over", "is_command"),
        ("Show me the form", "is_command"),
    ]
    for msg, expected in command_tests:
        total_tests += 1
        if test_message_classification(msg, expected):
            passed_tests += 1
    
    print()
    
    # Test Topic Changes
    print("[TOPIC CHANGE] Testing TOPIC_CHANGE Classification:")
    print("-" * 80)
    topic_change_tests = [
        ("Actually, I want to report a bug instead", "is_topic_change"),
        ("Never mind, let's talk about something else", "is_topic_change"),
        ("Wait, this is not about transport", "is_topic_change"),
        ("Forget what I said, I need help with attendance", "is_topic_change"),
        ("Let's talk about a different issue", "is_topic_change"),
    ]
    for msg, expected in topic_change_tests:
        total_tests += 1
        if test_message_classification(msg, expected):
            passed_tests += 1
    
    print()
    
    # Test Affirmations
    print("[AFFIRMATIONS] Testing AFFIRMATION Classification:")
    print("-" * 80)
    affirmation_tests = [
        ("Yes", "is_affirmation"),
        ("Yeah", "is_affirmation"),
        ("Sure", "is_affirmation"),
        ("OK", "is_affirmation"),
        ("Correct", "is_affirmation"),
        ("That's right", "is_affirmation"),
    ]
    for msg, expected in affirmation_tests:
        total_tests += 1
        if test_message_classification(msg, expected):
            passed_tests += 1
    
    print()
    
    # Test Negations
    print("[NEGATIONS] Testing NEGATION Classification:")
    print("-" * 80)
    negation_tests = [
        ("No", "is_negation"),
        ("Nope", "is_negation"),
        ("Not really", "is_negation"),
        ("Incorrect", "is_negation"),
        ("That's not right", "is_negation"),
    ]
    for msg, expected in negation_tests:
        total_tests += 1
        if test_message_classification(msg, expected):
            passed_tests += 1
    
    print()
    
    # Test Information
    print("[INFORMATION] Testing INFORMATION Classification:")
    print("-" * 80)
    information_tests = [
        ("My laptop keeps overheating", "is_information"),
        ("The device ID is ENG-LT-4498", "is_information"),
        ("I am a student in grade 10", "is_information"),
        ("The error started yesterday morning", "is_information"),
        ("My email is student@school.edu", "is_information"),
    ]
    for msg, expected in information_tests:
        total_tests += 1
        if test_message_classification(msg, expected):
            passed_tests += 1
    
    print()
    print("=" * 80)
    print(f"TEST RESULTS: {passed_tests}/{total_tests} tests passed")
    print("=" * 80)
    
    if passed_tests == total_tests:
        print("\n[SUCCESS] ALL TESTS PASSED - Chat Controller classification is working correctly!")
    else:
        print(f"\n[FAILED] {total_tests - passed_tests} tests failed - Review classification logic")
    
    print("\nPhase 3 Implementation Characteristics:")
    print("  • Deterministic: Same input always produces same output")
    print("  • Transparent: Pattern-based rules, no black box")
    print("  • Testable: Clear pass/fail criteria")
    print("  • Maintainable: Easy to add/modify patterns")
    print("  • Sensor-only: No routing decisions, no extraction, no side effects")
    print()


if __name__ == "__main__":
    run_all_tests()
