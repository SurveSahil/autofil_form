"""
Manual Test Script for Escalation Flow

Run this to manually test the escalation confirmation flow.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.nodes.intent_router import (
    _detect_problem_statement,
    _detect_escalation_confirmation,
    _detect_resolution_confirmation,
)


def test_problem_statement_detection():
    """Test problem statement detection."""
    print("\n" + "="*60)
    print("Testing Problem Statement Detection")
    print("="*60)
    
    test_cases = [
        ("My laptop is not working", True),
        ("The printer is broken", True),
        ("How do I reset my password?", False),  # Question, not problem
        ("I'm having issues with email", True),
        ("What is the WiFi password?", False),  # Question
        ("The network is down", True),
    ]
    
    for message, expected in test_cases:
        result = _detect_problem_statement(message)
        status = "[PASS]" if result == expected else "[FAIL]"
        print(f"{status} '{message}' -> {result} (expected {expected})")


def test_escalation_confirmation():
    """Test escalation confirmation detection."""
    print("\n" + "="*60)
    print("Testing Escalation Confirmation Detection")
    print("="*60)
    
    context = {"pending_escalation_confirmation": True}
    
    test_cases = [
        ("no", True),
        ("nope", True),
        ("didn't help", True),
        ("still not working", True),
        ("need ticket", True),
        ("yes", False),  # This is resolution, not escalation
        ("that helped", False),
    ]
    
    for message, expected in test_cases:
        result = _detect_escalation_confirmation(message, context)
        status = "[PASS]" if result == expected else "[FAIL]"
        print(f"{status} '{message}' -> {result} (expected {expected})")


def test_resolution_confirmation():
    """Test resolution confirmation detection."""
    print("\n" + "="*60)
    print("Testing Resolution Confirmation Detection")
    print("="*60)
    
    context = {"pending_escalation_confirmation": True}
    
    test_cases = [
        ("yes", True),
        ("that helped", True),
        ("thanks", True),
        ("perfect", True),
        ("no", False),  # This is escalation, not resolution
        ("didn't help", False),
    ]
    
    for message, expected in test_cases:
        result = _detect_resolution_confirmation(message, context)
        status = "[PASS]" if result == expected else "[FAIL]"
        print(f"{status} '{message}' -> {result} (expected {expected})")


if __name__ == "__main__":
    print("\n" + "="*60)
    print("Escalation Flow Manual Tests")
    print("="*60)
    
    test_problem_statement_detection()
    test_escalation_confirmation()
    test_resolution_confirmation()
    
    print("\n" + "="*60)
    print("Tests Complete!")
    print("="*60)
    print("\nNext: Run the chatbot and test the full flow:")
    print("  python main.py")
    print("\nTry these inputs:")
    print("  1. 'My laptop is not working'")
    print("  2. 'How do I reset my password?'")
    print("  3. After KB response, say 'no' or 'yes'")

