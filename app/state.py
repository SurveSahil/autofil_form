"""
Global State Definition for LangGraph Autofill Form System

This module defines the single source of truth for the entire system.
State is immutable per transition and evolves through LangGraph nodes.

State Categories (Phase 1 Design):
- Category 1.1: Conversation Memory
- Category 1.2: Intent Tracking State
- Category 1.3: Canonical Extracted Fields
- Category 1.4: Form Schema Registry
- Category 1.5: Form Field Values & Protection Metadata
- Category 1.6: Missing Field Inquiry Tracking
- Category 1.7: Chat ↔ Form Synchronization Metadata
- Category 1.8: Validation & Completeness State
- Category 1.9: Knowledge Base Interaction State
- Category 1.10: Session Lifecycle & Control Flags
"""

from typing import TypedDict, List, Dict, Any, Optional


class GlobalState(TypedDict, total=False):
    """
    Global state container for the LangGraph system.
    
    This is a placeholder structure. Concrete fields will be added in later phases
    as business logic requirements become clear.
    
    Design Principle: State is the single source of truth.
    UI does not own data - state does.
    
    Note: total=False allows optional fields (not all need to be present)
    """
    
    # Category 1.1: Conversation Memory
    # - Message history (user + assistant)
    # - Turn-by-turn chronological sequence
    # - Message metadata (intents detected, fields mentioned, KB queries)
    messages: List[Dict[str, Any]]
    conversation_id: Optional[str]
    
    # Phase 3: Message Classification Signals
    # - Last user message for processing
    # - Classification flags set by chat_controller
    last_user_message: Optional[str]
    user_message: Optional[str]
    assistant_message: Optional[str]  # Generated response for user
    message_classification: Dict[str, bool]  # is_question, is_command, is_topic_change, etc.
    
    # Category 1.2: Intent Tracking State
    # - Current active intent (question/ticket/mixed/unclear)
    # - Intent history and confidence scores
    # - Topic change markers
    current_intent: Optional[str]
    
    # Phase 4: Intent Routing Metadata
    # - Routing decision for downstream nodes
    # - Topic change signals
    # - Intent history tracking
    routing_decision: Optional[str]  # "kb_handler", "field_extractor", "topic_reset"
    intent_history: List[Dict[str, Any]]  # Track intent changes over time
    intent_classification: Dict[str, Any]  # Intent classification results
    topic_change_detected: bool  # Signal for topic reset handling
    kb_interaction_count: int  # Track KB attempts for escalation logic
    
    # Category 1.3: Canonical Extracted Fields
    # - Structured data extracted from conversation
    # - Fields + values + confidence + source + timestamps
    # - Ground truth of what system learned from user
    extracted_fields: Dict[str, Any]
    extraction_results: Dict[str, Any]  # Transient extraction results from current turn
    
    # Phase 5: Extraction History & Candidates
    # - All extraction attempts with confidence scores
    # - Supports correction tracking (later extractions can override earlier)
    # - Source attribution (which message provided this value)
    extraction_history: List[Dict[str, Any]]  #  history of all extractions
    
    # Category 1.4: Form Schema Registry
    # - Active form type identifier
    # - Field definitions for active form
    # - Required vs optional designations
    active_form_type: Optional[str]
    
    # Phase 4: Schema Definition Storage
    # - Loaded schema from schema_manager
    # - Required fields, optional fields, constraints
    form_schema: Dict[str, Any]  #  schema definition for active form
    
    # Category 1.5: Form Field Values & Protection Metadata
    # - Current form values visible in UI
    # - Per-field metadata (user_modified, source, validation status)
    # - Represents actual form UI state
    form_values: Dict[str, Any]
    form_data: Dict[str, Any]  # Alias for form_values
    
    # Phase 6: Field Merge Tracking
    merge_audit: List[Dict[str, Any]]  # Audit trail of merge decisions
    
    # Category 1.6: Missing Field Inquiry Tracking
    # - List of required fields currently missing
    # - Inquiry history per field (attempts, user responses)
    # - Prevents infinite re-asking
    missing_fields: List[str]
    missing_required_fields: List[str]  # Required fields that are missing
    required_field_ids: List[str]  # All required field IDs
    optional_field_ids: List[str]  # All optional field IDs
    inquiry_history: Dict[str, Any]  # Track asked fields and questions
    pending_question: Optional[str]  # Question to ask user
    pending_field_id: Optional[str]  # Field ID for pending question
    
    # Category 1.7: Chat ↔ Form Synchronization Metadata
    # - Active UI tab (chat/form)
    # - Form snapshot at last chat message
    # - Fields acknowledged in conversation
    # - Tab switch detection
    active_tab: str
    
    # Category 1.8: Validation & Completeness State
    # - Overall form validation status
    # - List of validation errors
    # - Submission eligibility flag
    validation_status: str
    is_form_valid: bool  # Whether form is complete and valid
    validation_errors: Dict[str, Any]  # Field -> error mapping
    validation_summary: Dict[str, Any]  # Summary of validation state
    response_generated_at: Optional[str]  # Timestamp of response generation
    
    # Category 1.9: Knowledge Base Interaction State
    # - KB session active flag
    # - KB query history and results
    # - Transition from KB to ticket tracking
    kb_active: bool
    kb_results: Dict[str, Any]  # KB query results
    kb_query_history: List[Dict[str, Any]]  # History of KB queries
    kb_resolved: bool  # Whether KB resolved the question
    pending_escalation_confirmation: bool  # Waiting for user to confirm if KB helped
    escalation_confirmed: bool  # User confirmed escalation needed
    resolution_confirmed: bool  # User confirmed KB resolved issue
    escalation_attempts: int  # Number of KB resolution attempts
    
    # Category 1.10: Session Lifecycle & Control Flags
    # - Session ID, timestamps
    # - Session status (active/idle/suspended)
    # - Submission status
    # - System readiness flags
    session_status: str
    submission_state: str  # idle, reviewing, pending_submission, submitted, cancelled
    submission_result: Dict[str, Any]  # Result of submission
    submission_summary: Dict[str, Any]  # Summary for display
    ticket_id: Optional[str]  # Generated ticket ID
    ready_for_submission: bool  # Whether ready to submit
    last_command: Optional[str]  # Last special command (submit, edit, cancel)
    last_user_command: Optional[str]  # Last user command
