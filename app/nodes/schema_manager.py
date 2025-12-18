"""
Schema Manager Node (Phase 4 Implementation)

Responsibility: Pure configuration provider that selects and provides form schemas
based on current intent. This node is PASSIVE - it provides data, not logic.

Schemas are deterministic, explicit, and replaceable on topic change.
"""

from typing import Dict, Any, List


# ============================================================================
# FORM SCHEMA DEFINITIONS
# ============================================================================
# These are declarative schema definitions. They describe WHAT fields exist,
# not HOW they should be processed.

SCHEMA_GENERAL_INQUIRY = {
    "form_type": "general_inquiry",
    "display_name": "General Inquiry",
    "description": "General questions and inquiries",
    "required_fields": [
        {
            "field_id": "name",
            "label": "Full Name",
            "type": "text",
            "constraints": {"min_length": 2, "max_length": 100}
        },
        {
            "field_id": "email",
            "label": "Email Address",
            "type": "email",
            "constraints": {"pattern": "email"}
        },
        {
            "field_id": "description",
            "label": "Description",
            "type": "textarea",
            "constraints": {"min_length": 10, "max_length": 2000}
        },
    ],
    "optional_fields": [
        {
            "field_id": "phone",
            "label": "Phone Number",
            "type": "phone",
            "constraints": {"pattern": "phone"}
        },
        {
            "field_id": "category",
            "label": "Category",
            "type": "select",
            "constraints": {"options": ["general", "billing", "technical", "other"]}
        },
        {
            "field_id": "priority",
            "label": "Priority",
            "type": "select",
            "constraints": {"options": ["low", "medium", "high"]}
        },
    ]
}

SCHEMA_IT_SUPPORT = {
    "form_type": "it_support",
    "display_name": "IT Support Request",
    "description": "Technical support and IT-related issues",
    "required_fields": [
        {
            "field_id": "category",
            "label": "Issue Category",
            "type": "select",
            "constraints": {"options": ["hardware", "software", "network", "access", "other"]}
        },
        {
            "field_id": "description",
            "label": "Issue Description",
            "type": "textarea",
            "constraints": {"min_length": 10, "max_length": 2000}
        },
        {
            "field_id": "priority",
            "label": "Priority",
            "type": "select",
            "constraints": {"options": ["low", "medium", "high", "critical"]}
        },
    ],
    "optional_fields": [
        {
            "field_id": "name",
            "label": "Full Name",
            "type": "text",
            "constraints": {"min_length": 2, "max_length": 100}
        },
        {
            "field_id": "email",
            "label": "Email Address",
            "type": "email",
            "constraints": {"pattern": "email"}
        },
        {
            "field_id": "phone",
            "label": "Phone Number",
            "type": "phone",
            "constraints": {"pattern": "phone"}
        },
        {
            "field_id": "device_id",
            "label": "Device/Asset ID",
            "type": "text",
            "constraints": {"pattern": "asset_id"}
        },
        {
            "field_id": "location",
            "label": "Location",
            "type": "text",
            "constraints": {"max_length": 200}
        },
    ]
}

SCHEMA_BUG_REPORT = {
    "form_type": "bug_report",
    "display_name": "Bug Report",
    "description": "Report software bugs and issues",
    "required_fields": [
        {
            "field_id": "name",
            "label": "Reporter Name",
            "type": "text",
            "constraints": {"min_length": 2, "max_length": 100}
        },
        {
            "field_id": "email",
            "label": "Email Address",
            "type": "email",
            "constraints": {"pattern": "email"}
        },
        {
            "field_id": "description",
            "label": "Bug Description",
            "type": "textarea",
            "constraints": {"min_length": 20, "max_length": 3000}
        },
        {
            "field_id": "steps_to_reproduce",
            "label": "Steps to Reproduce",
            "type": "textarea",
            "constraints": {"min_length": 10, "max_length": 2000}
        },
    ],
    "optional_fields": [
        {
            "field_id": "expected_behavior",
            "label": "Expected Behavior",
            "type": "textarea",
            "constraints": {"max_length": 1000}
        },
        {
            "field_id": "actual_behavior",
            "label": "Actual Behavior",
            "type": "textarea",
            "constraints": {"max_length": 1000}
        },
        {
            "field_id": "severity",
            "label": "Severity",
            "type": "select",
            "constraints": {"options": ["cosmetic", "minor", "major", "critical"]}
        },
    ]
}

# Default schema for unknown/question intents
SCHEMA_DEFAULT = {
    "form_type": "default",
    "display_name": "Support Request",
    "description": "General support request",
    "required_fields": [
        {
            "field_id": "name",
            "label": "Full Name",
            "type": "text",
            "constraints": {"min_length": 2, "max_length": 100}
        },
        {
            "field_id": "email",
            "label": "Email Address",
            "type": "email",
            "constraints": {"pattern": "email"}
        },
        {
            "field_id": "description",
            "label": "Description",
            "type": "textarea",
            "constraints": {"min_length": 10, "max_length": 2000}
        },
    ],
    "optional_fields": [
        {
            "field_id": "phone",
            "label": "Phone Number",
            "type": "phone",
            "constraints": {"pattern": "phone"}
        },
    ]
}

# Schema registry - maps intent/keywords to schemas
SCHEMA_REGISTRY = {
    "general_inquiry": SCHEMA_GENERAL_INQUIRY,
    "it_support": SCHEMA_IT_SUPPORT,
    "bug_report": SCHEMA_BUG_REPORT,
    "default": SCHEMA_DEFAULT,
}


def _select_schema_for_intent(intent: str, messages: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Select appropriate schema based on intent and conversation context.
    
    Selection logic:
    1. If intent is "question" -> default schema (may escalate later)
    2. If intent is "ticket" -> analyze messages for category hints
    3. Default -> general inquiry schema
    
    Future enhancement: Use NLU to detect category from conversation.
    For now, use simple keyword matching.
    
    Args:
        intent: Current user intent
        messages: Conversation history
        
    Returns:
        Selected schema definition
    """
    # Default to general inquiry for questions (may not need form yet)
    if intent == "question":
        return SCHEMA_REGISTRY["default"]
    
    # For ticket intent (ticket_info or file_ticket), try to detect category from conversation
    if intent in ("ticket", "ticket_info", "file_ticket"):
        if messages:
            # Analyze recent messages for category hints
            recent_text = " ".join([
                msg.get('content', '').lower() 
                for msg in messages[-5:]  # Look at last 5 messages
                if msg.get('role') == 'user'
            ])
            
            # IT Support detection
            it_keywords = ['laptop', 'computer', 'network', 'wifi', 'password', 
                           'login', 'access', 'software', 'hardware', 'device',
                           'printer', 'monitor', 'system', 'error', 'crash']
            if any(keyword in recent_text for keyword in it_keywords):
                return SCHEMA_REGISTRY["it_support"]
            
            # Bug report detection
            bug_keywords = ['bug', 'issue', 'broken', 'not working', 'error message',
                            'crash', 'freeze', 'reproduce', 'steps']
            if any(keyword in recent_text for keyword in bug_keywords):
                return SCHEMA_REGISTRY["bug_report"]
        
        # Default to IT support for ticket intents
        return SCHEMA_REGISTRY["it_support"]
    
    # Default to general inquiry
    return SCHEMA_REGISTRY["general_inquiry"]


def schema_manager(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Provides form schema configuration based on current intent.
    
    PHASE 4 IMPLEMENTATION:
    - Reads current intent from state
    - Selects appropriate form schema
    - Populates state with schema definition
    - Does NOT validate or enforce constraints (that's later phases)
    
    ALLOWED TO:
    - Read current intent
    - Read conversation history (for category detection)
    - Select appropriate schema
    - Populate state with schema definition
    
    NOT ALLOWED TO:
    - Validate fields
    - Merge data
    - Ask questions
    - Extract values
    - Modify form values
    
    WHY SEPARATED:
    Schema is configuration, not logic. This node provides declarative
    definitions that other nodes consume. Keeps form definitions portable
    and easily maintainable.
    
    Args:
        state: Current global state
        
    Returns:
        Updated global state with schema information
    """
    current_intent = state.get('current_intent')
    messages = state.get('messages', [])
    topic_change_detected = state.get('topic_change_detected', False)
    current_form_type = state.get('active_form_type')
    
    # STATE-OF-THE-ART: Check if topic was already detected (from topic_detector)
    detected_topic = state.get("detected_topic")
    form_schema = state.get("form_schema")
    
    # If topic was detected and schema already retrieved, use it
    if detected_topic and form_schema:
        updated_state = state.copy()
        updated_state["form_schema"] = form_schema
        updated_state['active_form_type'] = form_schema.get('form_type', detected_topic)
        
        # Extract convenience lists
        updated_state['required_field_ids'] = [
            f['field_id'] for f in form_schema.get('required_fields', [])
        ]
        updated_state['optional_field_ids'] = [
            f['field_id'] for f in form_schema.get('optional_fields', [])
        ]
        return updated_state
    
    # Try to use form repository if available (fallback topic detection)
    try:
        from app.db.form_repository import get_form_repository
        form_repo = get_form_repository()
        
        # Try to detect topic from conversation if not already detected
        if not detected_topic:
            recent_text = " ".join([
                msg.get("content", "").lower()
                for msg in messages[-3:]
                if msg.get("role") == "user"
            ])
            keywords = recent_text.split()
            matching_forms = form_repo.search_forms_by_keywords(keywords)
            
            if matching_forms and matching_forms[0]["relevance"] > 0.3:
                form_data = form_repo.get_form_by_topic(matching_forms[0]["topic_id"])
                if form_data:
                    updated_state = state.copy()
                    updated_state["form_schema"] = form_data["form_schema"]
                    updated_state["detected_topic"] = form_data["topic_id"]
                    updated_state['active_form_type'] = form_data["topic_id"]
                    
                    # Extract convenience lists
                    updated_state['required_field_ids'] = [
                        f['field_id'] for f in form_data["form_schema"].get('required_fields', [])
                    ]
                    updated_state['optional_field_ids'] = [
                        f['field_id'] for f in form_data["form_schema"].get('optional_fields', [])
                    ]
                    return updated_state
    except Exception as e:
        # Form repository not available or error - fall back to hardcoded schemas
        pass
    
    # Fallback: Select schema based on intent (backward compatibility)
    selected_schema = _select_schema_for_intent(current_intent, messages)
    new_form_type = selected_schema.get('form_type')
    
    # Check if schema has changed
    schema_changed = current_form_type != new_form_type
    
    # Build updated state
    updated_state = state.copy()
    updated_state['active_form_type'] = new_form_type
    updated_state['form_schema'] = selected_schema
    
    # Extract convenience lists for downstream nodes
    updated_state['required_field_ids'] = [
        f['field_id'] for f in selected_schema.get('required_fields', [])
    ]
    updated_state['optional_field_ids'] = [
        f['field_id'] for f in selected_schema.get('optional_fields', [])
    ]
    
    # TODO: Phase 6+ - If schema_changed and has existing form data,
    # may need to handle migration or clearing
    
    # IMPORTANT: We do NOT validate fields here
    # IMPORTANT: We do NOT merge data here
    # IMPORTANT: We do NOT ask questions here
    # This node ONLY provides schema configuration
    
    return updated_state


def get_schema_by_type(form_type: str) -> Dict[str, Any]:
    """
    Utility function to get schema by type (for testing/external use).
    
    Args:
        form_type: Form type identifier
        
    Returns:
        Schema definition or default schema
    """
    return SCHEMA_REGISTRY.get(form_type, SCHEMA_DEFAULT)
