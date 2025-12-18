# 🏗️ PHASE 0: SYSTEM DESIGN DOCUMENT
## LangGraph Autofill Form with AI

---

## 1️⃣ SYSTEM MENTAL MODEL

### Core Paradigm
This is a **deterministic state machine**, not a conversational AI agent. The system orchestrates state transitions in response to discrete user actions (chat messages, form edits, tab switches). Every decision is traceable, reversible, and bound by explicit rules.

### Fundamental Truths
- **State is the single source of truth**: All system knowledge lives in a unified state object that evolves through explicit transitions
- **UI is a projection layer**: The frontend reflects state; it does not drive business logic
- **Separation of concerns**: Conversation (understanding user intent) ≠ Extraction (deriving structured data) ≠ Validation (ensuring completeness)
- **Determinism over intelligence**: When in doubt, ask—never guess, never overwrite, never assume
- **Synchronization is mandatory**: Chat context and form state must always be coherent; divergence is a system failure

---

## 2️⃣ SYSTEM INVARIANTS (NON-NEGOTIABLE RULES)

These rules can **NEVER** be violated under any circumstance:

### **INV-1: User Modification Sanctity**
Once a user manually edits a form field, that field becomes **locked** to automated updates. Only explicit user action (re-typing or clearing) can unlock it.

- **Why**: Trust and user control are paramount
- **Maps to**: Acceptance Criteria for field protection in spec
- **Enforcement**: A `modified_by_user` flag per field that blocks merge operations

### **INV-2: Confidence-Gated Autofill**
Only extractions meeting a **confidence threshold** (e.g., ≥ 0.8) can autofill form fields. Low-confidence extractions are stored but never applied automatically.

- **Why**: Prevents incorrect data pollution
- **Maps to**: Confidence-based autofill requirements
- **Enforcement**: Explicit confidence check before any merge operation

### **INV-3: Conversational Context Coherence**
The chatbot must **never** ask for information that:
  - Already exists in a non-empty form field (user-filled or autofilled)
  - Was previously extracted with high confidence and stored

- **Why**: Prevents frustrating redundant questions
- **Maps to**: User Story 2 (form-first scenario)
- **Enforcement**: Pre-query context check before generating prompts

### **INV-4: Topic Change = State Reset**
When the user indicates a topic/intent change (e.g., "actually, I want to report a bug, not ask a question"), **all extracted fields and form state** must be cleared and reset to the new schema.

- **Why**: Prevents data contamination across different form types
- **Maps to**: Multi-intent handling scenarios
- **Enforcement**: Intent change detection triggers explicit state reset transition

### **INV-5: Required Field Completeness Gate**
Submission readiness requires **all required fields** to be populated with high-confidence values. Missing required fields **must** trigger conversational collection loops.

- **Why**: Ensures data quality and form validity
- **Maps to**: User Story 1 acceptance criteria (completeness check)
- **Enforcement**: Explicit validation node that blocks submission transitions

### **INV-6: Chat ↔ Form Bidirectional Sync**
- When **form is edited**: Chat context must immediately reflect the change
- When **extraction occurs**: Form fields (if eligible) must immediately update
- At **any moment**: The system must be able to explain field sources (chat vs. form vs. user)

- **Why**: Maintains system coherence and user mental model
- **Maps to**: Core synchronization requirement throughout spec
- **Enforcement**: State update hooks that propagate changes bidirectionally

### **INV-7: No Phantom Data**
Extracted values that fail validation or are overridden must remain **auditable** but never re-surface as "current" data unless explicitly re-confirmed.

- **Why**: Prevents stale data from polluting decisions
- **Enforcement**: Versioned extraction history with "active" vs "archived" states

---

## 3️⃣ GLOBAL STATE RESPONSIBILITIES (CONCEPTUAL)

The global state is a **living document** that evolves through graph transitions. It holds:

### **3.1 Conversation Memory**
- **What**: Full message history (user + assistant), turn-by-turn
- **Why**: Maintains conversational continuity; enables context-aware responses
- **Solves**: User Story 1 (multi-turn refinement), coherent follow-up questions

### **3.2 Intent Tracking**
- **What**: Current active intent(s), intent history, intent confidence scores
- **Why**: Determines which form schema to use, when to reset, when to route to KB
- **Solves**: Topic change detection (INV-4), KB routing logic, schema selection

### **3.3 Canonical Extracted Fields**
- **What**: Structured data extracted from conversation (fields + values + confidence + source message)
- **Why**: The "ground truth" of what the system learned from the user
- **Solves**: Autofill source, submission payload, context coherence (INV-3)

### **3.4 Form State Snapshot**
- **What**: Current form values, per-field metadata (user_modified, source, timestamp, validation status)
- **Why**: Represents the actual UI state; determines what's eligible for merge
- **Solves**: INV-1 (user modification protection), INV-6 (sync), submission readiness

### **3.5 UI Synchronization Metadata**
- **What**: Active tab, focused field, pending validations, user interaction timestamps
- **Why**: Enables context-aware behavior (e.g., don't interrupt form filling with chat prompts)
- **Solves**: User experience coherence, interaction timing

### **3.6 Validation State**
- **What**: Required field checklist, missing fields, validation errors, field-level constraints
- **Why**: Determines submission readiness and drives missing-field inquiry loops
- **Solves**: INV-5 (completeness gate), User Story 3 (validation scenarios)

### **3.7 Control Flags**
- **What**: Boolean/enum states (session_active, submission_ready, waiting_for_user, kb_query_active)
- **Why**: Guards transitions; prevents invalid state progressions
- **Solves**: Loop control, termination conditions, race condition prevention

### **3.8 Knowledge Base Interaction Log**
- **What**: KB queries issued, results returned, user satisfaction signals (helpful/not helpful)
- **Why**: Prevents redundant KB queries; enables conversational KB refinement
- **Solves**: KB loop control, user feedback integration

### **3.9 Session Lifecycle Metadata**
- **What**: Session ID, creation time, last activity, timeout warnings
- **Why**: Enables session management, timeout handling, audit trails
- **Solves**: Failure Mode 5 (timeout), analytics, debugging

---

## 4️⃣ AGENT & NODE RESPONSIBILITY BOUNDARIES

Each role is a **single-responsibility LangGraph node**. Responsibilities must never overlap.

### **4.1 Conversational Controller** (Entry Point)
**Allowed to**:
- Receive raw user messages
- Classify message type (question, answer, command, edit notification)
- Route to appropriate downstream node
- Maintain conversation turn order

**NOT allowed to**:
- Extract structured fields (that's 4.5's job)
- Query knowledge base (that's 4.2's job)
- Validate forms (that's 4.7's job)
- Merge data into form (that's 4.6's job)

**Why separated**: Routing logic must be independent of domain logic to enable reusable flow control.

---

### **4.2 Knowledge Base Handler**
**Allowed to**:
- Detect when user asks a question (vs. providing ticket info)
- Query external knowledge base with user question
- Return KB results to conversation
- Track query history to prevent loops

**NOT allowed to**:
- Extract ticket fields from KB content
- Decide when to exit KB mode (that's 4.3's job)
- Modify form state

**Why separated**: KB is a distinct capability; ticket extraction should not be contaminated with KB retrieval logic.

---

### **4.3 Intent Router**
**Allowed to**:
- Determine current user intent (question, ticket creation, topic change)
- Compare current intent to previous intent
- Trigger schema reset on topic change
- Decide whether to route to KB, extraction, or missing-field inquiry

**NOT allowed to**:
- Perform extraction itself
- Generate conversational responses
- Validate fields

**Why separated**: Intent classification is a distinct ML/rule-based task; conflating it with extraction leads to fragile logic.

---

### **4.4 Schema Manager** (Passive Node)
**Allowed to**:
- Provide form schema definitions for each intent type
- Define required fields, optional fields, validation rules
- Define field types and constraints

**NOT allowed to**:
- Perform extraction
- Perform validation (it defines rules, not enforces them)

**Why separated**: Schema is configuration, not logic. Keeps form definitions declarative and portable.

---

### **4.5 Field Extraction Logic**
**Allowed to**:
- Parse conversation history and extract structured fields
- Assign confidence scores to each extraction
- Identify which message provided each value
- Return extracted data WITHOUT modifying state

**NOT allowed to**:
- Write directly to form state (that's 4.6's job)
- Skip extraction for low-confidence values (extracts all, flags confidence)
- Make merge decisions

**Why separated**: Extraction is pure transformation (text → structured data). Merge decisions require business rules (INV-1, INV-2).

---

### **4.6 Field Merge & Protection Logic**
**Allowed to**:
- Compare extracted fields to current form state
- Apply INV-1 (skip user-modified fields)
- Apply INV-2 (confidence threshold check)
- Update form state with eligible fields
- Record merge audit trail (what changed, why)

**NOT allowed to**:
- Perform extraction itself
- Generate conversational prompts
- Validate completeness (that's 4.7's job)

**Why separated**: Merge is a stateful, rule-heavy operation. Extraction must remain pure and reusable.

---

### **4.7 Validation & Completeness Checker**
**Allowed to**:
- Check if all required fields are populated
- Validate field formats (email, phone, etc.)
- Return list of missing required fields
- Return list of validation errors
- Determine submission readiness

**NOT allowed to**:
- Ask the user for missing fields (that's 4.8's job)
- Modify form state
- Perform extraction

**Why separated**: Validation is a pure, declarative check. Conversational follow-up is a separate concern.

---

### **4.8 Missing-Field Inquiry Generator**
**Allowed to**:
- Take list of missing fields from 4.7
- Generate natural language questions to collect missing data
- Track which fields have been asked for (prevent re-asking)
- Determine optimal question order

**NOT allowed to**:
- Validate fields
- Extract fields
- Merge fields

**Why separated**: Question generation is a conversational skill. Mixing it with validation creates tangled logic.

---

### **4.9 Submission Readiness Controller**
**Allowed to**:
- Determine if system is ready to submit
- Trigger final validation
- Prepare submission payload
- Handle submission success/failure

**NOT allowed to**:
- Modify form data
- Re-ask for fields (loop back to 4.8 if incomplete)

**Why separated**: Submission is a terminal state. It should only occur when all guards pass.

---

### **4.10 Chat Response Generator**
**Allowed to**:
- Generate natural language responses based on current state
- Format KB results for user
- Ask follow-up questions
- Confirm actions

**NOT allowed to**:
- Perform extraction
- Modify form state
- Make routing decisions

**Why separated**: Response generation is presentation logic. Business logic must happen upstream.

---

## 5️⃣ CONTROL FLOW PHILOSOPHY

### **5.1 Chat → Ticket Progression**
The system follows a **DAG (Directed Acyclic Graph) with explicit loops**:

1. **Entry**: User sends message → **Conversational Controller**
2. **Intent Classification**: **Intent Router** determines type (question / ticket / topic change)
3. **Branch A (Question Path)**:
   - Route to **KB Handler**
   - KB Handler queries and returns results
   - **Chat Response Generator** formats response
   - Loop back to Entry (stay in question mode until user shifts intent)

4. **Branch B (Ticket Path)**:
   - Route to **Field Extraction Logic**
   - Extract fields with confidence scores
   - Pass to **Field Merge & Protection Logic**
   - Merge eligible fields into form state
   - Pass to **Validation & Completeness Checker**
   
5. **Conditional Sub-Loop (Missing Fields)**:
   - If required fields missing → **Missing-Field Inquiry Generator** creates questions
   - **Chat Response Generator** sends questions to user
   - Loop back to Entry and wait for user response
   - On next message, re-enter extraction → merge → validation cycle

6. **Terminal State (Submission)**:
   - When validation passes AND user confirms → **Submission Readiness Controller**
   - Submit ticket
   - Exit loop

### **5.2 Loop Handling**
- **KB Loop**: Exits when user intent shifts from "question" to "ticket"
- **Missing-Field Loop**: Exits when all required fields are populated and validated
- **Ambiguity Loop**: Low-confidence extractions trigger clarifying questions; loop until confidence threshold met

### **5.3 Termination Conditions**
- Explicit user command ("submit", "done")
- All required fields valid + user confirmation
- User abandons session (timeout)
- User resets/cancels

### **5.4 Form-First vs. Chat-First Scenarios**

**Chat-First (User Story 1)**:
- User starts in chat tab, provides info conversationally
- Extraction → merge happens after each message
- Form auto-populates as extractions occur
- User can switch to form tab to review/edit at any time

**Form-First (User Story 2)**:
- User starts in form tab, manually fills fields
- When user switches to chat: form state is immediately loaded into context
- Chat prompts are generated with **awareness of already-filled fields** (INV-3)
- Chat only asks for **missing or ambiguous** information

### **5.5 Ambiguity & Low Confidence Resolution**
- Low-confidence extractions are **stored but not applied**
- System generates **clarifying questions** to increase confidence
- User response triggers re-extraction with updated context
- Once confidence threshold met, normal merge flow proceeds

---

## 6️⃣ FAILURE MODES & GUARDRAILS

### **FM-1: Low Extraction Confidence**
**Scenario**: Extraction produces confidence < threshold (e.g., 0.6)

**System Response**:
- Store extraction in "pending" state (not merged to form)
- Generate clarifying question to increase confidence
- Re-extract on next user message
- If confidence still low after N attempts, mark field as "needs manual entry" and proceed

**Guardrails**:
- Never auto-fill low-confidence data (INV-2)
- Never enter infinite clarification loop (max 2 retries per field)

---

### **FM-2: User Changes Mind (Topic Change)**
**Scenario**: User says "actually, I want to report a bug, not ask a question"

**System Response**:
- **Intent Router** detects topic shift
- Trigger **explicit state reset** (INV-4):
  - Clear all extracted fields
  - Clear form state
  - Switch to new schema
  - Notify user: "I've reset the form to bug report mode"

**Guardrails**:
- Preserve conversation history (for audit/context)
- Do not attempt to "migrate" fields between incompatible schemas

---

### **FM-3: User Deletes Form Data**
**Scenario**: User manually clears a form field that was previously filled

**System Response**:
- Detect field clear event (form snapshot comparison)
- Mark field as "user_deleted" in state
- Remove from "canonical extracted fields" active set
- If field is required, add back to "missing fields" list
- On next chat interaction, system may re-ask for this field

**Guardrails**:
- Do not re-autofill a user-deleted field without explicit confirmation
- Treat deletion as intentional signal (not data loss)

---

### **FM-4: Validation Failure**
**Scenario**: User provides invalid data (e.g., malformed email, phone number with letters)

**System Response**:
- **Validation & Completeness Checker** flags error
- **Chat Response Generator** explains error: "The email format appears invalid. Could you double-check?"
- Block submission (submission_ready = False)
- Loop back to missing-field inquiry or allow user to fix via form

**Guardrails**:
- Never silently discard invalid data (store in history for debugging)
- Never proceed to submission with validation errors

---

### **FM-5: Session Timeout**
**Scenario**: User is inactive for X minutes (e.g., 30 min)

**System Response**:
- Display timeout warning after Y minutes (e.g., 25 min)
- On timeout:
  - Persist state to recoverable storage (if possible)
  - Mark session as "suspended"
  - Clear sensitive data from active memory

**Guardrails**:
- Do not lose user-provided data due to timeout
- On session resume, restore previous state and notify user

---

### **FM-6: Extraction Contradictions**
**Scenario**: User says "My email is user@example.com" then later "Actually, it's user@domain.com"

**System Response**:
- **Field Extraction Logic** detects second extraction for same field
- Compare timestamps and confidence scores
- If newer extraction has higher/equal confidence, **replace** old value in canonical state
- If field was already user-modified in form, **do not auto-merge** (INV-1)
- Optionally prompt: "I see you mentioned a different email. Should I update it?"

**Guardrails**:
- Always preserve extraction history (audit trail)
- Prefer explicit confirmation over silent overwrite when ambiguous

---

## 7️⃣ DESIGN VALIDATION CHECKLIST

This design ensures:

✅ **Chat ↔ Form Synchronization**: INV-6, State structure 3.4, Node 4.6, Control Flow 5.4  
✅ **Confidence-Based Autofill**: INV-2, Node 4.6, FM-1  
✅ **User-Modified Field Protection**: INV-1, State 3.4, Node 4.6, FM-3  
✅ **Deterministic Slot Filling**: Node responsibilities 4.5-4.9, Control Flow 5.1  
✅ **No Redundant Questions**: INV-3, Node 4.8, Control Flow 5.4  
✅ **Topic Change Handling**: INV-4, Node 4.3, FM-2  
✅ **Missing Field Collection**: INV-5, Node 4.8, Control Flow 5.2  

---

## 8️⃣ PHASE 1 READINESS

This design document provides:

1. ✅ **Clear invariants** that can be encoded as guards in LangGraph
2. ✅ **State structure** that can be directly translated to TypedDict schemas
3. ✅ **Node boundaries** that map 1:1 to LangGraph node functions
4. ✅ **Control flow logic** that defines edge conditions and routing
5. ✅ **Failure handling** that specifies error states and recovery paths

**Next Step**: Phase 1 will translate this conceptual design into:
- Typed state schemas (Pydantic/TypedDict)
- Node function signatures
- Edge condition definitions
- Guard function specifications

---

## 📋 SUMMARY

This is a **state-driven, deterministic, LangGraph-orchestrated system** with:
- **7 invariants** that ensure data integrity and user trust
- **9 state categories** that capture all system knowledge
- **10 single-responsibility nodes** that enforce clean separation
- **Explicit control flow** with defined loops and termination
- **6 failure modes** with documented recovery strategies

The design prioritizes **predictability, auditability, and user control** over AI autonomy. Every transition is traceable; every decision is explainable; every failure is recoverable.

**Phase 0 complete. Ready for Phase 1 schema implementation.**
