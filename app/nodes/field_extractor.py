"""
Field Extraction Node (Phase B Implementation)

Responsibility: Extracts structured field candidates from conversation history
using OpenAI-powered structured extraction.

This is a PURE TRANSFORMATION - same input always produces same output.
The extractor produces CANDIDATES, not final values. Merging decisions
happen in field_merger.

PHASE B: OpenAI Integration
- All extraction is now powered by OpenAI
- Regex-based extraction is completely removed
- Confidence scores are advisory only
- Extraction is READ-ONLY (outputs go through field_merger)
- Graceful fallback to empty extraction if OpenAI fails

CRITICAL: OpenAI proposes structured data. Deterministic code decides what is accepted.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import os
import logging
import json

logger = logging.getLogger(__name__)


# ============================================================================
# OPENAI CONFIGURATION
# ============================================================================

OPENAI_ENABLED = False
_openai_client = None

try:
    from openai import OpenAI
    
    if os.environ.get("OPENAI_API_KEY"):
        _openai_client = OpenAI()
        OPENAI_ENABLED = True
        logger.info("OpenAI integration enabled for field extraction")
    else:
        logger.info("OpenAI API key not found, field extraction disabled")
except ImportError:
    logger.info("OpenAI package not installed, field extraction disabled")


OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")


# ============================================================================
# EXTRACTION SCHEMA DEFINITION
# ============================================================================

EXTRACTION_SCHEMA = {
    "type": "object",
    "properties": {
        "extractions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "field_name": {
                        "type": "string",
                        "description": "The canonical field identifier (e.g., 'email', 'name', 'phone', 'description', 'category', 'priority', 'device_id', 'location')"
                    },
                    "value": {
                        "type": "string",
                        "description": "The extracted value"
                    },
                    "confidence": {
                        "type": "number",
                        "minimum": 0.0,
                        "maximum": 1.0,
                        "description": "Confidence score (0.0-1.0). High (0.8+) for explicit mentions, medium (0.5-0.8) for inferences, low (<0.5) for guesses."
                    },
                    "source": {
                        "type": "string",
                        "enum": ["chat", "inferred"],
                        "description": "'chat' if explicitly stated by user, 'inferred' if derived from context"
                    },
                    "reasoning": {
                        "type": "string",
                        "description": "Brief explanation of why this was extracted (for debugging only)"
                    }
                },
                "required": ["field_name", "value", "confidence", "source"]
            }
        }
    },
    "required": ["extractions"]
}


# ============================================================================
# SYSTEM PROMPT FOR EXTRACTION
# ============================================================================

EXTRACTION_SYSTEM_PROMPT = """You are a structured data extraction agent for a support ticket system.
Your job is to extract field values from conversation history.

EXTRACTION RULES:
1. Extract ONLY values explicitly stated or clearly implied by the user
2. Assign confidence scores honestly:
   - 0.9-1.0: User explicitly stated the value (e.g., "my email is john@example.com")
   - 0.7-0.9: Value is clearly present but not explicitly labeled (e.g., "john@example.com" alone)
   - 0.5-0.7: Value is inferred from context (e.g., "laptop issue" -> category: hardware)
   - 0.3-0.5: Value is a reasonable guess but uncertain
   - Below 0.3: Don't extract, too uncertain

3. Handle corrections naturally:
   - If user corrects a previous value, extract the NEW value with high confidence
   - Example: "Actually my email is jane@example.com" -> extract jane@example.com

4. Field types to look for:
   - email: Email address
   - phone: Phone number (any format)
   - name: User's full name
   - description: Issue description or request details
   - category: Issue category (hardware, software, network, access, general)
   - priority: Priority level (critical, high, medium, low)
   - device_id: Device or asset ID (e.g., ENG-LT-4498, ABC123)
   - location: Physical location (room, building, floor)

5. For descriptions:
   - Combine relevant information from the conversation
   - Focus on the user's actual issue or request
   - Don't include small talk or pleasantries

6. Be conservative - it's better to extract fewer fields with high confidence
   than many fields with low confidence.

Return a JSON object with an "extractions" array containing your findings."""


def _build_extraction_prompt(
    messages: List[Dict[str, Any]],
    form_schema: Dict[str, Any],
    previous_extractions: Dict[str, Any]
) -> str:
    """
    Build the extraction prompt with conversation context.
    
    Args:
        messages: Conversation history
        form_schema: Active form schema with field definitions
        previous_extractions: Previously extracted fields (for correction handling)
        
    Returns:
        User prompt for OpenAI
    """
    # Format conversation history
    conversation_lines = []
    for msg in messages[-10:]:  # Last 10 messages for context
        role = msg.get("role", "user")
        content = msg.get("content", "")
        if content:
            speaker = "User" if role == "user" else "Assistant"
            conversation_lines.append(f"{speaker}: {content}")
    
    conversation_text = "\n".join(conversation_lines)
    
    # Extract schema field definitions
    schema_fields = []
    for field in form_schema.get("required_fields", []):
        field_id = field.get("field_id", "")
        label = field.get("label", field_id)
        field_type = field.get("type", "text")
        schema_fields.append(f"- {field_id} ({label}): {field_type} [REQUIRED]")
    
    for field in form_schema.get("optional_fields", []):
        field_id = field.get("field_id", "")
        label = field.get("label", field_id)
        field_type = field.get("type", "text")
        schema_fields.append(f"- {field_id} ({label}): {field_type} [optional]")
    
    schema_text = "\n".join(schema_fields) if schema_fields else "Standard support ticket fields"
    
    # Format previous extractions (for correction handling)
    prev_text = ""
    if previous_extractions:
        prev_lines = []
        for field_id, data in previous_extractions.items():
            value = data.get("value") if isinstance(data, dict) else data
            if value:
                prev_lines.append(f"- {field_id}: {value}")
        if prev_lines:
            prev_text = f"\n\nPreviously extracted (user may correct these):\n" + "\n".join(prev_lines)
    
    prompt = f"""Conversation:
{conversation_text}

Form fields to extract:
{schema_text}{prev_text}

Extract all relevant field values from the conversation. Return JSON with the "extractions" array."""
    
    return prompt


def _extract_with_openai(
    messages: List[Dict[str, Any]],
    form_schema: Dict[str, Any],
    previous_extractions: Dict[str, Any]
) -> Optional[Dict[str, Any]]:
    """
    Use OpenAI to extract structured fields from conversation.
    
    PHASE B: This is the primary extraction method.
    Output is READ-ONLY - goes through field_merger for validation.
    
    Args:
        messages: Conversation history
        form_schema: Active form schema
        previous_extractions: Previously extracted fields
        
    Returns:
        Dict with extracted fields, or None if extraction fails
    """
    if not OPENAI_ENABLED or not _openai_client:
        logger.debug("OpenAI not available for extraction")
        return None
    
    if not messages:
        return None
    
    try:
        user_prompt = _build_extraction_prompt(messages, form_schema, previous_extractions)
        
        response = _openai_client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": EXTRACTION_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.1,  # Low temperature for consistent extraction
            max_tokens=1000,
            response_format={"type": "json_object"}
        )
        
        if not response.choices or not response.choices[0].message:
            logger.warning("OpenAI returned empty response for extraction")
            return None
        
        content = response.choices[0].message.content
        if not content:
            return None
        
        # Parse JSON response
        try:
            result = json.loads(content)
            extractions = result.get("extractions", [])
            
            if not isinstance(extractions, list):
                logger.warning("OpenAI returned invalid extractions format")
                return None
            
            # Convert to field dict format - handle multiple response formats
            extracted_fields = {}
            for extraction in extractions:
                if not isinstance(extraction, dict):
                    continue
                
                # Try to get field_name and value (expected format)
                field_name = extraction.get("field_name", "").lower().strip()
                value = extraction.get("value", "")
                confidence = extraction.get("confidence", 0.5)
                source = extraction.get("source", "chat")
                reasoning = extraction.get("reasoning", "")
                
                # Handle alternate format where field name is a key directly
                # e.g., {"category": "software", "confidence": 0.9}
                if not field_name or not value:
                    for key in extraction:
                        if key not in ["confidence", "source", "reasoning", "field_name", "value"]:
                            field_name = key.lower().strip()
                            value = extraction[key]
                            break
                
                # Validate extraction
                if not field_name or not value:
                    continue
                
                # Ensure confidence is in valid range
                confidence = max(0.0, min(1.0, float(confidence)))
                
                # Ensure source is valid
                if source not in ("chat", "inferred"):
                    source = "inferred"
                
                extracted_fields[field_name] = {
                    "value": value,
                    "confidence": confidence,
                    "source": source,
                    "reasoning": reasoning,
                    "extraction_method": "openai",
                }
            
            return extracted_fields
            
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse OpenAI extraction response: {e}")
            return None
            
    except Exception as e:
        logger.warning(f"OpenAI extraction failed: {e}")
        return None


def _build_description_from_messages(messages: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """
    Build issue description from conversation messages.
    
    Fallback for when OpenAI doesn't extract a description.
    
    Args:
        messages: Conversation history
        
    Returns:
        Description extraction dict or None
    """
    # Filter to user messages with substantial content
    info_messages = []
    for msg in messages:
        if msg.get("role") == "user":
            content = msg.get("content", "")
            # Skip very short messages or simple responses
            if len(content) > 20 and content.lower().strip() not in ["yes", "no", "ok", "okay"]:
                info_messages.append(content)
    
    if not info_messages:
        return None
    
    # Use last 3 substantial messages
    description = " ".join(info_messages[-3:])
    
    # Calculate confidence based on content quality
    confidence = 0.5
    if len(description) > 50:
        confidence += 0.2
    if len(description) > 100:
        confidence += 0.1
    
    return {
        "value": description,
        "confidence": min(0.9, confidence),
        "source": "chat",
        "extraction_method": "conversation_aggregation",
    }


def field_extractor(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extracts structured field candidates from conversation history.
    
    PHASE B IMPLEMENTATION:
    - Uses OpenAI for structured extraction (no regex)
    - Produces extraction candidates (NOT final values)
    - Confidence scores are advisory only
    - All extractions go through field_merger
    
    PURE TRANSFORMATION:
    Same input state -> same output every time (within OpenAI variance).
    No side effects on form state.
    
    ALLOWED TO:
    - Read conversation history
    - Read form schema (to know what fields to extract)
    - Read previous extractions (for correction handling)
    - Produce extraction candidates with confidence
    - Track source attribution
    
    NOT ALLOWED TO:
    - Write to form state (that's field_merger's job)
    - Apply confidence thresholds (that's field_merger's job)
    - Decide whether to autofill (that's field_merger's job)
    - Validate fields (that's validation_checker's job)
    
    GRACEFUL FALLBACK:
    If OpenAI is unavailable or fails, returns empty extraction result.
    System continues safely - user can still fill form manually.
    
    Args:
        state: Current global state
        
    Returns:
        Updated global state with extracted field candidates
    """
    messages = state.get("messages", [])
    schema = state.get("form_schema", {})
    previous_extractions = state.get("extracted_fields", {})
    extraction_history = state.get("extraction_history", [])
    routing_decision = state.get("routing_decision")
    current_intent = state.get("current_intent", "")
    
    # Extract if:
    # 1. Routed to field extraction, OR
    # 2. Intent is ticket_info/correction (user providing info), OR
    # 3. We're in the extraction path (after schema_manager)
    should_extract = (
        routing_decision == "field_extractor" or
        routing_decision == "schema_manager" or  # After schema_manager, we extract
        current_intent in ("ticket_info", "correction") or
        state.get("active_form_type")  # If form is active, we should extract
    )
    
    # Only extract if we should
    if not should_extract:
        return state
    
    # Skip if no messages to process
    if not messages:
        return state
    
    # Attempt OpenAI extraction
    extracted_fields = _extract_with_openai(messages, schema, previous_extractions)
    
    # If OpenAI extraction failed, return empty result (graceful fallback)
    if extracted_fields is None:
        logger.info("Field extraction returned empty result (OpenAI unavailable or failed)")
        extracted_fields = {}
    
    # Ensure description is extracted if not already present
    if "description" not in extracted_fields and messages:
        desc_extraction = _build_description_from_messages(messages)
        if desc_extraction:
            extracted_fields["description"] = desc_extraction
    
    # Add metadata to all extractions
    timestamp = datetime.now().isoformat()
    for field_id in extracted_fields:
        extracted_fields[field_id]["extraction_timestamp"] = timestamp
        extracted_fields[field_id]["active"] = True
    
    # Create extraction history entry
    history_entry = {
        "timestamp": timestamp,
        "message_count": len(messages),
        "fields_extracted": list(extracted_fields.keys()),
        "extractions": {k: v.copy() for k, v in extracted_fields.items()},
        "extraction_method": "openai" if OPENAI_ENABLED else "fallback",
    }
    
    new_extraction_history = extraction_history.copy()
    new_extraction_history.append(history_entry)
    
    # Build updated state
    updated_state = state.copy()
    updated_state["extracted_fields"] = extracted_fields
    updated_state["extraction_history"] = new_extraction_history
    
    # CRITICAL: We do NOT write to form_values here
    # CRITICAL: We do NOT apply confidence thresholds here
    # CRITICAL: We do NOT validate here
    # This node ONLY extracts candidates - field_merger decides what to accept
    
    return updated_state
