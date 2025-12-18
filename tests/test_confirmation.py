"""
Quick test for confirmation detection
"""

import re

CONFIRMATION_PATTERNS = [
    r'^ye+s+$',  # yes, yess, yesss, yeees, etc.
    r'^y+$',     # y, yy, yyy
    r'^ok+a+y+$', # okay, okkay
    r'^sure+$',  # sure
    r'^(go|do)\s*it$',  # go it, do it
]

test_cases = [
    "yess",
    "yes",
    "yesss",
    "y",
    "okay",
    "sure",
    "no",
    "maybe",
]

for msg in test_cases:
    matched = False
    for pattern in CONFIRMATION_PATTERNS:
        if re.search(pattern, msg.lower().strip()):
            matched = True
            break
    print(f"{msg:15} -> {'✓ MATCH' if matched else '✗ no match'}")
