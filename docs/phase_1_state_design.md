# 🏗️ PHASE 1: GLOBAL STATE DESIGN DOCUMENT
## LangGraph Autofill Form with AI - State Model

---

## OVERVIEW

The Global State is a **monolithic, versioned data structure** that represents the complete system knowledge at any point in time. It is:

- **Immutable per transition**: Each LangGraph node produces a new state version
- **Self-contained**: No external dependencies to understand current system status
- **Auditable**: Every state field traces back to a specific invariant or functional requirement
- **UI-agnostic**: The state describes reality; UI renders it

The state enables **deterministic replay**: given identical initial state and user inputs, the system will always produce the same outputs and transitions.

---

## 1️⃣ GLOBAL STATE CATEGORIES (TOP-LEVEL)

### **Category 1.1: Conversation Memory**

**What it stores**:
- Chronological sequence of all messages exchanged between user and system
- Each message contains: content (text), role (user/assistant), timestamp, message ID
- Message metadata: which fields were mentioned, which intents were detected, which KB queries were triggered

**Why it exists**:
- Enables context-aware multi-turn conversations
- Allows extraction logic to analyze full conversation history for field refinement
- Provides audit trail for debugging and compliance

**Which rules it supports**:
- FR-002 (corrections across multiple messages)
- FR-004 (multi-turn conversation support)
- AC1.3 (ask follow-up questions based on context)

**Which user stories it enables**:
- User Story 1: Multi-turn chat-first flow where user provides information gradually
- User Story 3: Validation scenarios where system references previous statements

**Critical Design Note**: Messages must be **append-only**. Edits or deletions violate auditability. If a user corrects information, that's a new message referencing the old one, not a mutation.

---

### **Category 1.2: Intent Tracking State**

**What it stores**:
- **Current active intent**: The user's present goal (question/KB-seeking, ticket-creation, topic-switch command)
- **Intent history**: Timestamped log of previous intents to detect transitions
- **Intent confidence score**: System's certainty about current intent classification
- **Topic markers**: Flags indicating when user explicitly changed topics (e.g., "actually, I want to...")

**Why it exists**:
- Determines which form schema to activate
- Triggers state resets on topic changes (INV-4)
- Routes messages to appropriate handler (KB vs extraction)

**Which rules it supports**:
- FR-007 (topic change resets form state)
- FR-013 (KB fallback when question detected)
- INV-4 (topic change = state reset)

**Which user stories it enables**:
- User Story 1: Detects shift from exploration (KB) to ticket creation
- Scenario A: Routes hardware question to KB, then detects switch to ticket intent

**Critical Design Note**: Intent must be **re-evaluated per message**, not cached. A user can shift intent mid-sentence ("I have a question about X, but also I need to report Y").

---

### **Category 1.3: Canonical Extracted Fields**

**What it stores**:
- **Structured representation of all information extracted from conversation**
- Each field entry contains:
  - **Field identifier** (e.g., "user_email", "issue_description")
  - **Current value** (the extracted data)
  - **Confidence score** (0.0-1.0 indicating extraction certainty)
  - **Source message ID** (which message provided this value)
  - **Extraction timestamp**
  - **Active status** (is this the current truth, or has it been superseded)
  - **Extraction method** (LLM-based, regex, entity recognition)

**Why it exists**:
- This is the **ground truth** of what the system learned from conversation
- Separates "what was said" from "what's in the form" (critical for INV-1, INV-2)
- Enables correction tracking (FR-002) by storing extraction history

**Which rules it supports**:
- FR-001 (real-time NLU extraction)
- FR-002 (corrections replace previous values)
- FR-003 (confidence thresholds for autofill)
- INV-2 (confidence-gated autofill)
- INV-7 (no phantom data)

**Which user stories it enables**:
- User Story 1: Enables gradual information gathering across messages
- User Story 2: Provides context awareness when user switches from form to chat

**Critical Design Note**: This category is **conversation-centric**. It represents what the AI understood, NOT what's currently in the form. A field can exist here with high confidence but still not be in the form if the user manually cleared it (INV-1).

---

### **Category 1.4: Form Schema Registry**

**What it stores**:
- **Active form type identifier** (e.g., "general_inquiry", "bug_report", "feature_request")
- **Field definitions for active form**:
  - Field identifiers and display labels
  - Required vs optional designations
  - Data types and validation rules (format, length, allowed values)
  - Field dependencies (e.g., "if priority=high, then justification required")
- **Schema version** (for future compatibility)

**Why it exists**:
- Defines the **contract** between conversation and form structure
- Enables validation logic to know what to check
- Supports topic change by swapping schemas (INV-4)

**Which rules it supports**:
- FR-007 (topic-specific form schemas)
- FR-010 (required field validation)
- AC1.7 (validate required fields)

**Which user stories it enables**:
- All user stories: Provides structural backbone for all form-related operations

**Critical Design Note**: Schema is **declarative configuration**, not mutable state. When topic changes, we swap schemas entirely; we don't modify the schema itself.

---

### **Category 1.5: Form Field Values & Protection Metadata**

**What it stores**:
For **each field in the active form schema**:
- **Current value** (what's visible in the form, may be null)
- **Value source** (enum: "extracted_high_confidence", "extracted_low_confidence", "user_typed", "pre-filled", "system_default")
- **User modification flag** (boolean: has user manually edited this field)
- **User modification timestamp** (when last manually changed)
- **Validation status** (enum: "valid", "invalid", "pending", "not_validated")
- **Validation error message** (if invalid)
- **Last sync timestamp** (when this field was last synchronized with extraction state)

**Why it exists**:
- Represents the **actual form UI state** as single source of truth
- Enforces INV-1 (user modification protection) via the modification flag
- Enables INV-6 (chat ↔ form sync) via source and sync tracking
- Enables FR-005 (autofill with restrictions) by checking modification flag before merge

**Which rules it supports**:
- FR-005 (populate form without overwriting user data)
- FR-006 (user input overrides AI suggestions)
- FR-010 (validate required fields before submission)
- INV-1 (user modification sanctity)
- INV-2 (confidence-gated autofill)
- INV-6 (bidirectional sync)
- AC2.6 (manual edits override autofill)

**Which user stories it enables**:
- User Story 2: Form-first scenario where user manually fills fields
- User Story 3: Validation scenarios where errors are tracked per field

**Critical Design Note**: This is **form-centric** state, distinct from extraction state (1.3). A field can have value="user@example.com" in extraction state but value=null in form state if the user hasn't switched tabs yet or if autofill was blocked by low confidence.

---

### **Category 1.6: Missing Field Inquiry Tracking**

**What it stores**:
- **List of required fields currently missing values**
- **Inquiry history per field**:
  - How many times we've asked for this field
  - Which messages contained those inquiries
  - Whether user ignored the question
  - Whether user explicitly declined to provide it
- **Inquiry strategy state**:
  - Current inquiry approach (direct question, conversational prompt, multiple fields at once)
  - Fields to ask about in next message
  - Fields to skip (user indicated they don't have this info)

**Why it exists**:
- Drives the missing-field collection loop (INV-5)
- Prevents infinite re-asking by tracking inquiry attempts
- Enables graceful degradation (if user can't provide optional info, move on)

**Which rules it supports**:
- FR-010 (required field validation)
- FR-012 (collect missing fields conversationally)
- INV-5 (required field completeness gate)
- AC1.7 (validate required fields before submission)

**Which user stories it enables**:
- User Story 1: Multi-turn collection of missing information
- Scenario C: Auto-submission validation scenario where system collects missing priority field

**Critical Design Note**: This category **prevents anti-patterns** like asking for the same field repeatedly. It's a learning memory that improves inquiry quality over time within a session.

---

### **Category 1.7: Chat ↔ Form Synchronization Metadata**

**What it stores**:
- **Active UI tab** (enum: "chat", "form")
- **Last viewed tab** (to detect tab switches)
- **Tab switch timestamp**
- **Form snapshot at last chat message**: A lightweight copy of form values when user last interacted with chat
  - Used to compute delta when user returns to chat after form edits
- **Fields acknowledged in conversation**: List of fields the chatbot has explicitly mentioned or asked about
  - Prevents redundant questions (INV-3)
- **Pending form changes not yet reflected in chat**: List of fields modified in form but not yet announced to user in chat
  - Enables proactive acknowledgment: "I see you've filled in your email address"

**Why it exists**:
- Enforces INV-3 (never ask for info already in form)
- Enables INV-6 (bidirectional sync)
- Supports AC2.1–AC2.7 (form-first scenario requirements)
- Prevents conversational incoherence when user switches contexts

**Which rules it supports**:
- FR-008 (chat ↔ form synchronization)
- FR-009 (context awareness when switching tabs)
- AC2.1 (retain manually entered data)
- AC2.2 (chat aware of form state)
- AC2.3 (ask only for missing information)
- AC2.4 (do not ask for info already in form)
- INV-3 (conversational context coherence)

**Which user stories it enables**:
- User Story 2: Form-first flow where user fills form then switches to chat

**Critical Design Note**: This metadata is **ephemeral synchronization state**, not core data. It's consumed by conversational logic to maintain coherence. If this is missing, the system defaults to safe behavior (assume user has provided nothing conversationally).

---

### **Category 1.8: Validation & Completeness State**

**What it stores**:
- **Overall form validation status** (enum: "incomplete", "complete_but_invalid", "valid_ready_for_review", "submitted")
- **List of required fields missing values** (derived from schema + current form state)
- **List of fields with validation errors** (with error details)
- **Validation attempt history**: Timestamps of when validation was triggered
- **Submission eligibility flag** (boolean: can we proceed to submission)
- **User confirmation status** (has user reviewed and confirmed before submission)

**Why it exists**:
- Gates submission (INV-5: required field completeness gate)
- Provides clear system status for users
- Supports FR-011 (review before submit)

**Which rules it supports**:
- FR-010 (required field validation)
- FR-011 (user reviews before submit)
- FR-021 / FR-022 (auto vs manual submission logic)
- INV-5 (required field completeness gate)
- AC1.7 (validate required fields before submission)
- AC3.2 (show validation errors clearly)

**Which user stories it enables**:
- User Story 3: Validation scenarios (Scenario B, C)
- All user stories: Submission depends on validation passing

**Critical Design Note**: Validation state is **computed per transition**, not stored permanently. It's recalculated whenever form state changes. Storing validation results prevents stale data bugs.

---

### **Category 1.9: Knowledge Base Interaction State**

**What it stores**:
- **Active KB session flag** (boolean: is user currently in KB question-answering mode)
- **KB query history**:
  - User questions asked
  - KB results returned (with relevance scores)
  - User feedback on results (helpful/not helpful)
- **KB exit condition**: How did user leave KB mode (found answer, gave up, switched to ticket creation)
- **Transition from KB to ticket flag**: Did the current ticket creation follow a KB interaction

**Why it exists**:
- Supports FR-013 (KB fallback for questions)
- Prevents redundant KB queries
- Enables intelligent transition from "I have a question" to "okay, I'll report this issue"

**Which rules it supports**:
- FR-013 (fallback to KB when question detected)
- Scenario A (hardware question → KB → ticket creation)

**Which user stories it enables**:
- User Story 1: User starts with question, gets KB results, then decides to create ticket
- Scenario A explicitly

**Critical Design Note**: KB state is **separate from ticket state** to prevent contamination. A KB query about "password reset" should not pre-fill a bug report form with password-related fields.

---

### **Category 1.10: Session Lifecycle & Control Flags**

**What it stores**:
- **Session ID** (unique identifier for this interaction)
- **Session creation timestamp**
- **Last activity timestamp** (updated on any user interaction)
- **Session status** (enum: "active", "idle_warning", "suspended", "terminated")
- **Inactivity timeout threshold** (e.g., 30 minutes)
- **Submission status** (enum: "not_started", "in_progress", "submitted", "failed")
- **Post-submission cleanup flag** (has state been reset after successful submission)
- **System readiness flags**:
  - Can accept new messages
  - Is waiting for external validation
  - Is in terminal state (session ended)

**Why it exists**:
- Manages session lifecycle (INV-6 partial: session continuity)
- Handles inactivity timeout (FM-5: session timeout)
- Prevents state corruption from concurrent operations
- Supports AC3.1 (no data loss), AC3.3 (session restore)

**Which rules it supports**:
- FR-019 (session management)
- FR-020 (save incomplete forms)
- AC3.1 (no data loss on timeout)
- AC3.3 (session restore on return)

**Which user stories it enables**:
- All user stories: Session management is universal requirement

**Critical Design Note**: Lifecycle flags are **guards for state transitions**. A node cannot process a new message if `session_status = "suspended"` without first restoring the session.

---

## 2️⃣ CANONICAL FIELD REPRESENTATION (DEEP DIVE)

Each extracted field is conceptually a **versioned entity** with the following properties:

### **Property 2.1: Value Storage**
- **Current value**: The latest extracted data (string, number, boolean, structured object)
- **Value type**: Data type metadata for validation
- **Null vs. empty**: Explicitly distinguish "user said nothing" (null) from "user said 'N/A'" (empty string)

### **Property 2.2: Confidence Scoring**
- **Confidence score** (0.0 - 1.0): How certain is the extraction
- **Confidence source**: How was confidence determined (LLM self-assessment, multiple mention correlation, external validator)
- **Confidence threshold for autofill**: Per-field or global threshold (e.g., 0.8)

**Maps to**: FR-003 (confidence thresholds), INV-2 (confidence-gated autofill)

### **Property 2.3: Source Tracking**
- **Source type** (enum):
  - `"conversation"`: Extracted from user chat message
  - `"form_manual"`: User typed directly into form
  - `"system_default"`: Pre-filled default value
  - `"pre_existing"`: Loaded from saved session
  
- **Source message ID**: If source is conversation, which message provided this value
- **Source timestamp**: When this value was obtained

**Maps to**: INV-6 (chat ↔ form sync), AC1.6 (show source of autofilled data)

### **Property 2.4: User Modification Tracking**
- **User modified flag** (boolean): Has user manually edited this field in the form
- **Modification timestamp**: When was it last manually changed
- **Override lock**: If true, this field cannot be auto-updated (enforces INV-1)

**Maps to**: FR-006 (user input overrides AI), INV-1 (user modification sanctity), AC2.6 (manual edits override autofill)

### **Property 2.5: Overwrite Protection Mechanism**
The merge logic follows this decision tree:

1. Check if field is user-modified:
   - If YES → **BLOCK autofill** (INV-1 enforced)
   - If NO → proceed to step 2

2. Check extraction confidence:
   - If confidence < threshold → **BLOCK autofill** (INV-2 enforced)
   - If confidence ≥ threshold → proceed to step 3

3. Check if field already has value:
   - If YES → check if new extraction has **higher confidence** or is a **correction** (based on temporal analysis)
   - If NO → **ALLOW autofill**

**Maps to**: FR-005 (populate without overwriting), FR-006 (user override), INV-1, INV-2

### **Property 2.6: Correction Handling Over Time**
When a user provides contradictory information:
- **Extract new value** with new confidence and timestamp
- **Mark previous extraction as "superseded"** (active status = false)
- **Store correction relationship**: Link new extraction to old one
- **Do NOT auto-merge if field is user-modified** (user must manually update)
- **If field is NOT user-modified**: Replace with new extraction IF confidence ≥ threshold

Example Timeline:
- Turn 1: User says "My email is old@example.com" → Extract with confidence 0.9
- Turn 2: System autofills form field (not user-modified yet)
- Turn 3: User manually edits field to "new@example.com" → User-modified flag = true
- Turn 4: User says in chat "Actually my email is corrected@example.com" → Extract with confidence 0.95
- **Result**: Extraction state has "corrected@example.com", but form still shows "new@example.com" because user-modified flag blocks autofill

**Maps to**: FR-002 (corrections across messages), FR-006 (user override), INV-1

---

## 3️⃣ FORM STATE MODELING

### **Model 3.1: Active Form Identity**
- **Form type identifier**: Which schema is currently active (e.g., "general_inquiry")
- **Form version**: Schema versioning for future migrations
- **Form instantiation timestamp**: When this form session started

**Why needed**: Determines which fields to validate, which schema to apply, which submission endpoint to use (if any).

**Maps to**: FR-007 (topic-specific forms), INV-4 (topic change resets form)

---

### **Model 3.2: Required vs. Optional Field Designation**
For each field in the form:
- **Required status** (boolean or enum: "required", "optional", "conditional")
- **Conditional requirements**: If this field is conditionally required, what are the conditions
  - Example: "justification" field is required IF "priority" = "high"

**Why needed**: Drives validation logic and missing-field inquiry loops.

**Maps to**: FR-010 (required field validation), INV-5 (completeness gate), AC1.7

---

### **Model 3.3: Validation Error Representation**
For each field with validation errors:
- **Error type** (enum: "required_missing", "format_invalid", "constraint_violation", "dependency_unsatisfied")
- **Error message** (user-friendly explanation)
- **Error severity** (blocking vs. warning)

**Why needed**: Provides clear feedback, blocks submission when errors exist.

**Maps to**: FR-010 (validation), AC3.2 (show validation errors)

---

### **Model 3.4: Form-First vs. Chat-First Flow Distinction**
State must capture:
- **Initial interaction mode**: Did user start in chat tab or form tab
- **Form pre-fill status**: Were any fields pre-filled before first chat interaction
  - If YES, chat must be aware of these fields (INV-3)

**Why needed**: Changes conversational behavior. Form-first users should not be asked for info they already typed.

**Maps to**: User Story 2, AC2.1–AC2.7

---

### **Model 3.5: Partial Completion Tracking**
State represents:
- **Completion percentage**: How many required fields are filled
- **Completion milestones**: Flags indicating progress (e.g., "basic_info_complete", "details_complete")
- **Abandonment risk score**: Heuristic indicating if user is likely to abandon (many empty fields, long inactivity)

**Why needed**: Enables proactive prompts ("You're almost done!"), prioritizes missing fields.

**Maps to**: FR-020 (save incomplete forms), AC3.1 (no data loss)

---

### **Model 3.6: Session State Restoration**
When restoring a session:
- **Restore form values**: Reload all field values and metadata
- **Restore conversation history**: Reload messages
- **Restore extraction state**: Reload canonical fields
- **Restore sync metadata**: Reload last-acknowledged fields
- **Invalidate time-sensitive data**: If session was suspended > X hours, may need to re-validate certain fields

**Why needed**: Enables AC3.3 (session restore after timeout).

**Maps to**: FR-020 (save incomplete forms), AC3.1, AC3.3

---

## 4️⃣ CHAT ↔ FORM SYNCHRONIZATION METADATA (DETAILED DESIGN)

### **Metadata 4.1: Tab Switch Detection**
State must track:
- **Current active tab** (chat / form)
- **Previous active tab**
- **Tab switch event timestamp**
- **Tab switch counter**: How many times user has toggled (indicates engagement level)

**Why needed**: Triggers synchronization routines. When user switches from form → chat, system must compute delta and acknowledge changes.

**Maps to**: FR-009 (context awareness when switching), INV-6 (bidirectional sync)

---

### **Metadata 4.2: Form Delta Computation**
When user switches from form → chat:
- **Compute delta**: Compare current form values to `form_snapshot_at_last_chat_message`
- **Identify new values**: Fields that were empty and are now filled
- **Identify changed values**: Fields that had values and were edited
- **Identify cleared values**: Fields that had values and are now empty

**Why needed**: Enables proactive acknowledgment ("I see you've updated your email") and prevents redundant questions.

**Maps to**: AC2.2 (chat aware of form state), AC2.4 (don't ask for info already in form), INV-3

---

### **Metadata 4.3: Acknowledged Field Registry**
State tracks:
- **List of fields explicitly mentioned in conversation**: Fields the chatbot has asked about or confirmed
- **Per-field acknowledgment timestamp**
- **Acknowledgment type** (enum: "asked_for", "user_provided", "confirmed", "system_announced")

**Why needed**: Prevents redundant questions. If chatbot asked "What's your email?" and user provided it, don't ask again later.

**Maps to**: INV-3 (never ask for info already present), AC2.3 (ask only for missing info)

---

### **Metadata 4.4: Pending Announcement Queue**
When form is edited but user hasn't returned to chat:
- **Queue of form changes not yet acknowledged in conversation**
- When user next sends chat message, system can say: "Before we continue, I noticed you've filled in [fields]. Thanks!"

**Why needed**: Maintains conversational continuity, makes user feel "heard" even when editing form silently.

**Maps to**: FR-008 (synchronization), INV-6 (bidirectional sync)

---

## 5️⃣ INTENT & CONTROL FLAGS

### **Flag 5.1: Current Intent Classification**
- **Intent type** (enum):
  - `"question_only"`: User is asking KB questions, no ticket intent detected
  - `"ticket_creation"`: User intends to create a ticket
  - `"mixed"`: User is both asking questions and providing ticket info
  - `"unclear"`: Intent ambiguous, need clarification

- **Intent confidence**: How certain is the classification (0.0 - 1.0)

**Why needed**: Routes messages to correct handler (KB vs. extraction), determines which prompts to generate.

**Maps to**: FR-013 (KB fallback), Scenario A

---

### **Flag 5.2: Topic Change Detection**
- **Previous topic/form type**: What was the last active form schema
- **Topic change flag**: Boolean indicating explicit topic switch detected
- **Topic change trigger message ID**: Which message caused the reset

**Why needed**: Triggers state reset (INV-4: topic change = state reset).

**Maps to**: FR-007 (topic-specific forms), INV-4

---

### **Flag 5.3: KB to Ticket Escalation**
- **Escalation triggered flag**: User decided to create ticket after KB interaction
- **KB context to preserve**: Summary of KB results that might be relevant to ticket description
  - Example: If user asked "How do I reset password?" in KB, then creates ticket, system might suggest "Issue related to: Password Reset"

**Why needed**: Enables smooth transition from exploration to ticket creation.

**Maps to**: Scenario A (hardware question → ticket), FR-013

---

### **Flag 5.4: Submission Readiness**
- **Ready for submission** (boolean): All required fields valid, user reviewed
- **Submission blocked reasons** (list): What's preventing submission (missing fields, validation errors, user hasn't confirmed)
- **Auto-submission eligibility** (boolean): If all fields valid, can system auto-submit per FR-021
- **Manual submission requested** (boolean): User explicitly clicked submit

**Why needed**: Gates submission transitions, provides clear status to user.

**Maps to**: FR-021 (auto-submission), FR-022 (manual submission flow), INV-5 (completeness gate)

---

### **Flag 5.5: Post-Submission Reset Behavior**
- **Submission success flag**: Was ticket created successfully
- **Ticket ID returned**: External system's reference number
- **Reset triggered flag**: Has post-submission cleanup started
- **Session continuation option**: Does user want to create another ticket or end session

**Why needed**: Manages post-submission flow, prevents state corruption from reusing old state.

**Maps to**: FR-023 (post-submission confirmation), FR-007 (reset for new topic)

---

## 6️⃣ EXPLICIT NON-GOALS OF STATE

The state must **NOT** contain:

### **❌ Presentation-Specific UI Details**
- Button colors, font sizes, layout configurations
- CSS class names, styling metadata
- Scroll positions, animation states

**Why excluded**: State describes domain logic, not presentation. UI framework consumes state and renders appropriately.

---

### **❌ LLM Prompts or Prompt Templates**
- Pre-built conversational prompts
- Prompt engineering instructions
- Few-shot examples for LLM

**Why excluded**: Prompts are **functions of state**, not state itself. Prompt generation logic consumes state to build prompts dynamically.

---

### **❌ Business Logic or Computation**
- Validation rules (these live in schema)
- Merge decision algorithms (these are graph node logic)
- Confidence threshold values (these are configuration)

**Why excluded**: State is **data**, not behavior. Logic operates on state; it doesn't live in state.

---

### **❌ Transient UI-Only Flags**
- Loading spinners, toast notification visibility
- Modal open/close states
- Hover states, focus indicators

**Why excluded**: These are ephemeral UI concerns that don't affect domain logic. If UI crashes and restarts, these can be recalculated; they're not "truth."

---

### **❌ External System State**
- KB service availability status
- Ticket system response times
- Network latency metrics

**Why excluded**: State represents **this system's knowledge**, not external system health. External failures are handled via error states, not preemptive status tracking.

---

### **❌ User Authentication/Authorization Data**
- User passwords, tokens, session cookies
- Permissions, roles, access control lists

**Why excluded**: These are security-layer concerns, orthogonal to conversational autofill logic. Assume authentication happens upstream.

---

### **❌ Historical Analytics/Telemetry**
- Usage patterns, feature adoption metrics
- Performance profiling data
- A/B test assignments

**Why excluded**: These are observability concerns. They may **derive from** state but don't drive state transitions.

---

## 7️⃣ STATE-TO-REQUIREMENT TRACEABILITY MATRIX

To validate completeness, here's how state categories map to requirements:

| **Requirement** | **State Category** | **Specific Property** |
|-----------------|-------------------|----------------------|
| FR-001 (real-time NLU) | 1.3 Canonical Extracted Fields | Extraction + confidence |
| FR-002 (corrections) | 1.3 Canonical Extracted Fields | Versioned field values |
| FR-003 (confidence threshold) | 1.3 Canonical Extracted Fields | Confidence scoring |
| FR-004 (multi-turn) | 1.1 Conversation Memory | Message history |
| FR-005 (autofill without overwrite) | 1.5 Form Field Values | User modification flag |
| FR-006 (user override) | 1.5 Form Field Values | Override lock |
| FR-007 (topic reset) | 1.2 Intent Tracking | Topic change flag |
| FR-008 (chat ↔ form sync) | 1.7 Sync Metadata | Delta computation |
| FR-009 (context awareness) | 1.7 Sync Metadata | Tab switch detection |
| FR-010 (validation) | 1.8 Validation State | Validation errors |
| FR-011 (review before submit) | 1.8 Validation State | User confirmation |
| FR-012 (collect missing fields) | 1.6 Missing Field Inquiry | Inquiry history |
| FR-013 (KB fallback) | 1.9 KB Interaction State | KB session flag |
| FR-019 (session management) | 1.10 Session Lifecycle | Session status |
| FR-020 (save incomplete) | All categories | State persistence |
| FR-021 (auto-submission) | 5.4 Submission Readiness | Auto-submit eligibility |
| FR-022 (manual submission) | 5.4 Submission Readiness | Manual submit flag |
| FR-023 (post-submit confirm) | 5.5 Post-Submission | Ticket ID, reset flag |
| INV-1 (user modification sanctity) | 1.5 Form Field Values | User modified flag |
| INV-2 (confidence-gated autofill) | 1.3 + 1.5 | Confidence + merge logic |
| INV-3 (context coherence) | 1.7 Sync Metadata | Acknowledged fields |
| INV-4 (topic change = reset) | 1.2 Intent Tracking | Topic change trigger |
| INV-5 (completeness gate) | 1.8 Validation State | Missing required fields |
| INV-6 (bidirectional sync) | 1.7 Sync Metadata | Form snapshot + delta |
| INV-7 (no phantom data) | 1.3 Canonical Extracted Fields | Active status flag |

**Validation Result**: ✅ All requirements and invariants are representable in state.

---

## 8️⃣ STATE EVOLUTION PRINCIPLES

### **Principle 8.1: State is Append-Only Where Possible**
- Conversation history: Append new messages, never delete
- Extraction history: Add new extractions, mark old ones superseded
- Inquiry history: Append inquiry attempts, never erase

**Why**: Enables debugging, audit trails, and correction detection.

---

### **Principle 8.2: State is Computed On-Demand Where Feasible**
- Validation status: Computed from current form values + schema (not stored stale)
- Missing field list: Derived from required fields - populated fields
- Completion percentage: Calculated from filled fields / total required fields

**Why**: Prevents stale data, ensures consistency, reduces storage.

---

### **Principle 8.3: State Mutations are Atomic per Transition**
- Each LangGraph node receives immutable input state
- Each node produces new output state (functional paradigm)
- No partial updates across multiple nodes simultaneously

**Why**: Ensures determinism, enables state replay, prevents race conditions.

---

### **Principle 8.4: State Versions are Timestamped**
- Every state transition includes timestamp
- Enables temporal queries ("What was form state at 10:32 AM?")
- Supports timeout detection, session restoration

**Why**: Enables session management, inactivity detection, debugging.

---

## 9️⃣ STATE INTEGRITY CONSTRAINTS

The state must satisfy these invariants at all times:

### **Constraint 9.1: Active Form Schema Consistency**
If `active_form_type = "bug_report"`, then ALL field identifiers in `form_field_values` must match the `bug_report` schema definition.

**Violation scenario**: User switches from "general_inquiry" to "bug_report" but old field values persist → INVALID STATE.

**Enforcement**: Topic change resets ALL form fields (INV-4).

---

### **Constraint 9.2: User-Modified Flag Persistence**
If `user_modified = true` for a field, that flag CANNOT be set to false unless:
- User manually clears the field (explicit action)
- Topic change resets entire form (INV-4)

**Violation scenario**: System auto-corrects a user-modified field by setting flag to false → INVALID STATE.

**Enforcement**: User-modified flag is write-once per form session.

---

### **Constraint 9.3: Extraction-Form Value Divergence is Always Explainable**
If a field exists in `canonical_extracted_fields` with high confidence but NOT in `form_field_values`, there must be a reason:
- Field is user-modified (INV-1 blocks merge)
- User hasn't switched to form tab yet (lazy sync)
- Extraction happened after last form update (pending sync)

**Violation scenario**: High-confidence extraction exists, field is not user-modified, form is empty, user has viewed form → INVALID STATE (sync failure).

**Enforcement**: Synchronization metadata tracks last sync timestamp.

---

### **Constraint 9.4: Submission Readiness vs. Validation Coherence**
If `submission_ready = true`, then:
- `validation_status = "valid_ready_for_review"`
- `missing_required_fields = []`
- `validation_errors = []`

**Violation scenario**: Submission ready but missing fields exist → INVALID STATE.

**Enforcement**: Submission readiness is computed, not manually set.

---

## 🔒 PHASE 2 READINESS CHECKLIST

This design provides:

✅ **Complete state categories**: All domain concepts represented  
✅ **Canonical field model**: Extraction, confidence, source, protection all defined  
✅ **Form state model**: Values, validation, metadata, sync all covered  
✅ **Synchronization metadata**: Tab switches, deltas, acknowledgments all tracked  
✅ **Intent & control flags**: Intent, topic change, submission, session all managed  
✅ **Explicit exclusions**: Non-goals clearly defined to prevent scope creep  
✅ **Traceability matrix**: Every requirement maps to state  
✅ **Integrity constraints**: State validity rules defined  

**Next Step**: Phase 2 will define the LangGraph skeleton:
- State schema as TypedDict/Pydantic
- Node function signatures
- Edge conditions and routing logic
- Guard functions

---

## 📋 SUMMARY

The Global State is a **comprehensive, self-contained, immutable-per-transition data structure** that:

- Represents **10 major categories** covering conversation, intent, extraction, form, sync, validation, KB, and session
- Enforces **7 invariants** through explicit flags and metadata
- Supports **all 23 functional requirements** and **all acceptance criteria**
- Maintains **bidirectional chat ↔ form synchronization** through delta tracking
- Enables **deterministic, auditable, testable behavior** through append-only history and versioning

Every design decision traces back to a requirement, invariant, or user story. No state property exists "just in case"—everything has a purpose.

**Phase 1 complete. Ready for Phase 2 LangGraph skeleton design.**
