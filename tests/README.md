# Test Suite

This directory contains the complete test suite for the system.

## Planned Test Structure (Future Phases)

```
tests/
├── unit/                    # Unit tests for individual nodes
│   ├── test_chat_controller.py
│   ├── test_intent_router.py
│   ├── test_field_extractor.py
│   ├── test_field_merger.py
│   ├── test_validation_checker.py
│   └── ...
├── integration/             # Integration tests for node chains
│   ├── test_extraction_pipeline.py
│   ├── test_kb_flow.py
│   ├── test_missing_field_loop.py
│   └── ...
├── e2e/                     # End-to-end tests for complete user stories
│   ├── test_user_story_1.py  # Chat-first scenario
│   ├── test_user_story_2.py  # Form-first scenario
│   ├── test_user_story_3.py  # Validation scenarios
│   └── ...
├── invariant/               # Tests that validate system invariants
│   ├── test_inv_1_user_modification.py
│   ├── test_inv_2_confidence_gate.py
│   ├── test_inv_3_context_coherence.py
│   └── ...
└── fixtures/                # Test fixtures and mock data
    ├── messages.py
    ├── states.py
    └── forms.py
```

## Testing Principles

### 1. State-Based Testing
Tests verify state transitions, not implementation details.

**Good Test**:
```python
# Given initial state with user message
# When graph executes
# Then state should contain extracted field with confidence score
```

**Bad Test**:
```python
# Verify that specific LLM prompt was used
```

### 2. Invariant Validation
Every test must implicitly or explicitly validate system invariants:
- User-modified fields are never overwritten
- Low-confidence extractions are never autofilled
- Chat never asks for info already in form

### 3. Deterministic Tests
Tests must be:
- Repeatable (same input → same output)
- Independent (no shared state between tests)
- Fast (no external service calls except in integration tests)

### 4. Test Coverage Targets
- **Unit tests**: 100% coverage of node logic
- **Integration tests**: All control flow paths
- **E2E tests**: All user stories and acceptance criteria
- **Invariant tests**: All 7 system invariants

## Test Data Strategy

### Fixtures
- Pre-built state objects for various scenarios
- Sample messages representing different user intents
- Mock KB results
- Sample form schemas

### Mocking
- External KB service
- Ticket submission system
- LLM extraction (for unit tests)
- Time/timestamps (for session timeout tests)

## Current Status

**Phase 2**: Placeholder directory only
**Phase 3+**: Tests will be written in parallel with business logic implementation

## Test-Driven Development

Each phase will follow TDD:
1. Write failing tests for acceptance criteria
2. Implement minimum logic to pass tests
3. Refactor while keeping tests green
4. Add edge case tests
5. Validate invariants
