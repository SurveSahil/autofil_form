# LangGraph Autofill Form with AI

## What This System Is

This is a **state-driven, deterministic conversational system** for intelligent form autofill, built entirely on **LangGraph**. 

**This is NOT**:
- A request/response API
- An autonomous AI agent
- A chatbot with heuristics

**This IS**:
- A state machine with explicit transitions
- A deterministic orchestration engine
- A conversational form-filling assistant with strict rules

## Why LangGraph?

LangGraph provides:
- **Explicit state management**: State is the single source of truth
- **Visual graph structure**: Control flow is clear and auditable
- **Deterministic execution**: Same inputs → same outputs
- **Modular node design**: Single-responsibility components
- **Built-in loop handling**: Supports missing-field inquiry loops

## System Architecture

```
User Message → Chat Controller → Intent Router
                                      ↓
                           ┌──────────┴──────────┐
                           ↓                     ↓
                    KB Handler            Field Extractor
                           ↓                     ↓
                  Response Generator      Field Merger
                           ↓                     ↓
                           └─────→ Chat    Validation Checker
                                     ↑           ↓
                                     │    ┌─────┴─────┐
                                     │    ↓           ↓
                            Missing Field Inquiry  Submission
                                     │              Controller
                                     └──────────→     ↓
                                   Response Gen    END
```

## Phase-Based Development Approach

### ✅ Phase 0: System Design (Complete)
- Mental model definition
- System invariants
- Agent responsibility boundaries
- Control flow philosophy
- Failure modes

### ✅ Phase 1: Global State Design (Complete)
- State categories definition
- Canonical field representation
- Form state modeling
- Chat ↔ form synchronization metadata
- Intent & control flags

### ✅ Phase 2: Repository Structure & Skeleton (Complete)
- Directory structure
- Node placeholders
- Graph wiring
- State placeholders
- **NO BUSINESS LOGIC YET**

### ✅ Phase 3: Chat Controller Message Classification (Complete)
- Rule-based message classification
- 6 message types (QUESTION, INFORMATION, COMMAND, TOPIC_CHANGE, AFFIRMATION, NEGATION)
- Deterministic pattern matching
- Conversation history management
- State signal updates
- 36/36 test cases passing
- **SENSOR-ONLY: Labels actions, doesn't make decisions**

### 🔜 Phase 4+: Remaining Business Logic (Upcoming)
- Phase 3: Chat controller logic
- Phase 4: Intent routing & schema management
- Phase 5: Field extraction with NLU
- Phase 6: Field merge with protection rules
- Phase 7: Validation & completeness checking
- Phase 8: Missing field inquiry generation
- Phase 9: Submission flow
- Phase 10: Response generation

## Repository Structure

```
lang-autofil/
├── app/
│   ├── graph.py              # LangGraph definition & wiring
│   ├── state.py              # Global state schema
│   └── nodes/                # Single-responsibility node functions
│       ├── chat_controller.py
│       ├── kb_handler.py
│       ├── intent_router.py
│       ├── schema_manager.py
│       ├── field_extractor.py
│       ├── field_merger.py
│       ├── validation_checker.py
│       ├── missing_field_inquiry.py
│       ├── submission_controller.py
│       └── response_generator.py
├── core/                     # Core utilities (future)
├── kb/                       # Knowledge base integration (future)
├── adapters/                 # External system adapters (future)
├── tests/                    # Test suite (future)
├── docs/
│   ├── phase_0_design.md     # System design document
│   └── phase_1_state_design.md  # State model document
├── main.py                   # Entry point
└── README.md                 # This file
```

## Running the System

### Phase 3 Demo (Current)

The system now includes message classification functionality:

```bash
python main.py
```

Expected output:
```
LangGraph Autofill Form System - Phase 3
Test message: "How do I reset my password?"

Classification Results:
  ✓ is_question: True
  
Conversation History:
  [user]: How do I reset my password?
```

### Running Tests

Comprehensive test suite for message classification:

```bash
python test_phase3.py
```

Expected: 36/36 tests pass

## Core Design Principles

### 1. State is the Single Source of Truth
- UI does not "own" data - state does
- All decisions are made by inspecting state
- State is immutable per transition

### 2. Single-Responsibility Nodes
- Each node has ONE job
- No logic leakage between nodes
- Clear boundaries prevent coupling

### 3. Deterministic Execution
- Same initial state + same inputs = same outputs
- No randomness in core logic
- Predictable, testable behavior

### 4. Explicit Invariants
- **INV-1**: Never overwrite user-modified fields
- **INV-2**: Only autofill high-confidence extractions
- **INV-3**: Never ask for information already in form
- **INV-4**: Topic changes reset form state
- **INV-5**: All required fields must be filled before submission
- **INV-6**: Chat and form must remain synchronized
- **INV-7**: No phantom data (stale extractions cannot re-surface)

## Dependencies

```bash
pip install langgraph langchain-core
```

## Development Status

**Current Phase**: Phase 3 (Chat Controller Classification)

**Status**: ✅ Complete - Message classification working, 36/36 tests passing

**Implemented**:
- ✅ Rule-based message classification
- ✅ 6 message types detected (QUESTION, INFORMATION, COMMAND, TOPIC_CHANGE, AFFIRMATION, NEGATION)
- ✅ Conversation history tracking
- ✅ State signal updates
- ✅ Deterministic, transparent, testable

**Next Phase**: Phase 4 - Intent Router & Schema Selection

---

**Business logic starts in Phase 3**

This skeleton exists to validate:
- ✅ Graph structure mirrors Phase 0 design
- ✅ All nodes are present and callable
- ✅ State schema reflects Phase 1 categories
- ✅ No premature implementation has leaked in

The foundation is solid. Logic implementation begins next.
