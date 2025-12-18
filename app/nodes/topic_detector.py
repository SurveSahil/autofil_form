"""
Topic Detection Node - LLM-Based Topic Classification

STATE-OF-THE-ART: Uses LLM to detect conversation topic and retrieve appropriate form.

This node analyzes conversation history to determine:
- What domain/topic is the user discussing? (ITAM, HR, Finance, etc.)
- Which form schema should be used?
- What KB topics are relevant for troubleshooting?

Design:
- Uses OpenAI for intelligent topic detection
- Falls back to keyword matching if LLM unavailable
- Integrates with form_repository for dynamic schema retrieval
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import os
import logging
import json

logger = logging.getLogger(__name__)

# OpenAI imports
try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logger.warning("OpenAI not available for topic detection")

# Form repository
try:
    from app.db.form_repository import get_form_repository
    FORM_REPO_AVAILABLE = True
except ImportError:
    FORM_REPO_AVAILABLE = False
    logger.warning("Form repository not available")


# ============================================================================
# OPENAI CONFIGURATION
# ============================================================================

_openai_client = None
if OPENAI_AVAILABLE and os.environ.get("OPENAI_API_KEY"):
    _openai_client = OpenAI()

OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")


# ============================================================================
# TOPIC DETECTION
# ============================================================================

def _detect_topic_with_llm(
    messages: List[Dict[str, Any]],
    available_topics: List[Dict[str, Any]]
) -> Optional[str]:
    """
    Use LLM to detect conversation topic.
    
    Args:
        messages: Conversation history
        available_topics: List of available form topics
        
    Returns:
        Detected topic_id or None
    """
    if not OPENAI_AVAILABLE or not _openai_client:
        return None
    
    try:
        # Build conversation context
        conversation_text = "\n".join([
            f"{msg.get('role', 'user').title()}: {msg.get('content', '')}"
            for msg in messages[-5:]  # Last 5 messages
        ])
        
        # Build topic list
        topic_list = "\n".join([
            f"- {t['topic_id']}: {t['topic_name']} (keywords: {', '.join(t.get('topic_keywords', [])[:5])})"
            for t in available_topics[:10]  # Limit to top 10
        ])
        
        system_prompt = """You are a topic classification system for a multi-domain support chatbot.

Your job is to analyze the conversation and determine which topic/domain the user is discussing.

Available topics:
{topic_list}

Return ONLY a JSON object with:
- "topic_id": The topic_id that best matches the conversation (or "unknown" if none match)
- "confidence": A score from 0.0 to 1.0 indicating how confident you are
- "reasoning": Brief explanation of why this topic was selected

Be precise - only select a topic if the conversation clearly relates to it."""

        user_prompt = f"""Conversation:
{conversation_text}

Which topic does this conversation relate to? Return JSON only."""

        response = _openai_client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_prompt.format(topic_list=topic_list)},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.1,  # Low temperature for consistent classification
            max_tokens=200,
            response_format={"type": "json_object"}
        )
        
        if response.choices and response.choices[0].message:
            content = response.choices[0].message.content
            result = json.loads(content)
            topic_id = result.get("topic_id")
            confidence = result.get("confidence", 0.0)
            
            # Only return topic if confidence is reasonable
            if confidence >= 0.5 and topic_id != "unknown":
                logger.info(f"LLM detected topic: {topic_id} (confidence: {confidence:.2f})")
                return topic_id
        
        return None
        
    except Exception as e:
        logger.warning(f"LLM topic detection failed: {e}")
        return None


def _detect_topic_with_keywords(
    messages: List[Dict[str, Any]],
    form_repo: Any
) -> Optional[str]:
    """
    Fallback: Detect topic using keyword matching.
    
    Args:
        messages: Conversation history
        form_repo: Form repository instance
        
    Returns:
        Detected topic_id or None
    """
    if not FORM_REPO_AVAILABLE:
        return None
    
    try:
        # Extract keywords from recent messages
        recent_text = " ".join([
            msg.get("content", "").lower()
            for msg in messages[-3:]
            if msg.get("role") == "user"
        ])
        
        # Split into keywords
        keywords = recent_text.split()
        
        # Search forms by keywords
        matching_forms = form_repo.search_forms_by_keywords(keywords)
        
        if matching_forms and matching_forms[0]["relevance"] > 0.3:
            topic_id = matching_forms[0]["topic_id"]
            logger.info(f"Keyword matching detected topic: {topic_id}")
            return topic_id
        
        return None
        
    except Exception as e:
        logger.warning(f"Keyword topic detection failed: {e}")
        return None


def topic_detector(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Detect conversation topic and retrieve appropriate form schema.
    
    STATE-OF-THE-ART WORKFLOW:
    1. Analyze conversation history
    2. Use LLM to detect topic (if available)
    3. Fallback to keyword matching
    4. Retrieve form schema from database
    5. Update state with detected topic and schema
    
    READS:
    - messages: Conversation history
    - active_form_type: Current form type (may need to change)
    
    UPDATES STATE WITH:
    - detected_topic: Detected topic ID
    - form_schema: Retrieved form schema from database
    - topic_detection_confidence: Confidence score
    
    Args:
        state: Current global state
        
    Returns:
        Updated state with detected topic and form schema
    """
    messages = state.get("messages", [])
    current_topic = state.get("detected_topic")
    
    updated_state = state.copy()
    
    # If we already have a topic and form is in progress, don't re-detect
    # (unless user explicitly changes topic)
    if current_topic and state.get("form_values"):
        # Topic already detected and form started - keep it
        return state
    
    if not FORM_REPO_AVAILABLE:
        logger.warning("Form repository not available - using default schema")
        return state
    
    try:
        form_repo = get_form_repository()
        available_topics = form_repo.list_all_topics()
        
        if not available_topics:
            logger.warning("No forms available in database - using default schema")
            return state
        
        # Try LLM detection first
        detected_topic_id = _detect_topic_with_llm(messages, available_topics)
        
        # Fallback to keyword matching
        if not detected_topic_id:
            detected_topic_id = _detect_topic_with_keywords(messages, form_repo)
        
        # If topic detected, retrieve form schema
        if detected_topic_id:
            form_data = form_repo.get_form_by_topic(detected_topic_id)
            
            if form_data:
                updated_state["detected_topic"] = detected_topic_id
                updated_state["topic_name"] = form_data["topic_name"]
                updated_state["form_schema"] = form_data["form_schema"]
                updated_state["topic_keywords"] = form_data["topic_keywords"]
                updated_state["kb_topics"] = form_data["kb_topics"]
                
                # Extract field IDs for convenience
                schema = form_data["form_schema"]
                updated_state["required_field_ids"] = [
                    f["field_id"] for f in schema.get("required_fields", [])
                ]
                updated_state["optional_field_ids"] = [
                    f["field_id"] for f in schema.get("optional_fields", [])
                ]
                
                logger.info(f"Topic detected: {detected_topic_id} - {form_data['topic_name']}")
            else:
                logger.warning(f"Topic {detected_topic_id} detected but form not found in database")
        else:
            # No topic detected - use default IT support schema
            logger.info("No topic detected - using default IT support schema")
            from app.ticket_schema import build_form_schema
            default_schema = build_form_schema()
            updated_state["form_schema"] = default_schema
            updated_state["detected_topic"] = "it_support"  # Default fallback
        
        return updated_state
        
    except Exception as e:
        logger.error(f"Topic detection failed: {e}")
        # Fallback to default schema
        from app.ticket_schema import build_form_schema
        default_schema = build_form_schema()
        updated_state["form_schema"] = default_schema
        updated_state["detected_topic"] = "it_support"
        return updated_state

