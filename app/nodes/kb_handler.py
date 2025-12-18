"""
Knowledge Base Handler Node (Phase 11/A Implementation)

Responsibility: Queries knowledge base to answer user questions.

This node implements "answer-first, ticket-fallback" behavior:
1. Accepts user question
2. Queries vector store (and optionally uses OpenAI to enhance answer)
3. Returns answer with confidence
4. If confident answer found -> respond and stay in chat
5. If no confident answer -> escalate to ticket flow

CRITICAL: KB is an OPTIMIZATION, not a DEPENDENCY.
- KB failure must NEVER crash the system
- KB absence must fallback gracefully
- Ticket flow must still work without KB
- KB answers must NEVER write to form fields

PHASE A: OpenAI Integration
- OpenAI can generate answers from KB context
- OpenAI output is READ-ONLY (kb_answer, kb_confidence, kb_resolved)
- OpenAI failure must fallback gracefully
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import os
import logging

logger = logging.getLogger(__name__)


# ============================================================================
# CONFIDENCE THRESHOLDS
# ============================================================================

# Above this threshold: answer is confident, no escalation needed
HIGH_CONFIDENCE_THRESHOLD = 0.6

# Above this threshold: answer is partial, offer escalation option
MEDIUM_CONFIDENCE_THRESHOLD = 0.35

# Below MEDIUM: no good answer found, escalate to ticket


# ============================================================================
# OPENAI CONFIGURATION (PHASE A)
# ============================================================================

OPENAI_ENABLED = False
_openai_client = None

try:
    from openai import OpenAI
    
    if os.environ.get("OPENAI_API_KEY"):
        _openai_client = OpenAI()
        OPENAI_ENABLED = True
        logger.info("OpenAI integration enabled for KB answering")
    else:
        logger.info("OpenAI API key not found, using KB-only answers")
except ImportError:
    logger.info("OpenAI package not installed, using KB-only answers")


OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")


def _generate_openai_kb_answer(
    query: str,
    kb_articles: List[Dict[str, Any]]
) -> Optional[Dict[str, Any]]:
    """
    Use OpenAI to generate an intelligent answer from KB context.
    
    PHASE A: This enhances KB answers with natural language generation.
    Output is READ-ONLY - returns kb_answer, kb_confidence, kb_resolved.
    
    Args:
        query: User's question
        kb_articles: Relevant KB articles for context
        
    Returns:
        Dict with answer, confidence, resolved status, or None if unavailable
    """
    if not OPENAI_ENABLED or not _openai_client:
        return None
    
    try:
        # Build context from KB articles
        context_parts = []
        for i, (article, score) in enumerate(kb_articles[:3], 1):
            title = article.get("title", "Untitled")
            content = article.get("content", "")
            context_parts.append(f"[Source {i}: {title}]\n{content}")
        
        kb_context = "\n\n".join(context_parts)
        
        system_prompt = """You are a helpful support assistant. Answer the user's question using ONLY the provided knowledge base context.

IMPORTANT RULES:
- Base your answer ONLY on the provided context
- If the context doesn't contain enough information, say so honestly
- Be concise and direct (2-4 sentences typically)
- Do NOT make up information not in the context
- If uncertain, recommend creating a support ticket

After your answer, rate your confidence:
- HIGH: The context directly answers the question
- MEDIUM: The context partially addresses the question
- LOW: The context is only tangentially related"""

        user_prompt = f"""Knowledge Base Context:
{kb_context}

User Question: {query}

Please answer the question based on the context above."""

        response = _openai_client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.3,  # Lower for factual answers
            max_tokens=400
        )
        
        if response.choices and response.choices[0].message:
            answer_text = response.choices[0].message.content.strip()
            
            # Determine confidence from answer
            answer_lower = answer_text.lower()
            if "high" in answer_lower[-100:]:
                confidence = 0.85
                resolved = True
            elif "medium" in answer_lower[-100:]:
                confidence = 0.5
                resolved = False
            else:
                confidence = 0.3
                resolved = False
            
            # Clean up answer (remove confidence statement if at end)
            lines = answer_text.split('\n')
            clean_lines = [l for l in lines if not l.strip().lower().startswith(('confidence:', 'rating:', 'high', 'medium', 'low'))]
            clean_answer = '\n'.join(clean_lines).strip()
            
            return {
                "answer": clean_answer,
                "confidence": confidence,
                "resolved": resolved
            }
        
        return None
        
    except Exception as e:
        logger.warning(f"OpenAI KB answer generation failed: {e}")
        return None


# ============================================================================
# KB QUERY
# ============================================================================

def _query_knowledge_base(query: str) -> Dict[str, Any]:
    """
    Query the knowledge base for relevant articles.
    
    This function handles all KB errors gracefully - it NEVER throws.
    
    Args:
        query: User's question
        
    Returns:
        Dict with:
        - results: List of (article, score) tuples
        - kb_available: Whether KB was accessible
        - error: Error message if any
    """
    try:
        from kb.vector_store import get_kb_store
        
        kb_store = get_kb_store()
        
        if not kb_store.is_available():
            return {
                "results": [],
                "kb_available": False,
                "error": "KB not initialized"
            }
        
        results = kb_store.search(
            query=query,
            top_k=3,
            min_confidence=0.1
        )
        
        return {
            "results": results,
            "kb_available": True,
            "error": None
        }
        
    except ImportError:
        return {
            "results": [],
            "kb_available": False,
            "error": "KB module not available"
        }
    except Exception as e:
        # KB errors must NEVER crash the system
        return {
            "results": [],
            "kb_available": False,
            "error": str(e)
        }


def _format_kb_answer(article: Dict[str, Any], confidence: float) -> str:
    """
    Format a KB article into a user-friendly answer.
    
    Args:
        article: The KB article
        confidence: Confidence score
        
    Returns:
        Formatted answer string
    """
    title = article.get("title", "Related Information")
    content = article.get("content", "")
    
    # Clean up content for display
    content = content.strip()
    
    return f"**{title}**\n\n{content}"


def _determine_kb_resolution(
    results: List[tuple],
    query: str
) -> Dict[str, Any]:
    """
    Determine if KB results resolve the user's question.
    
    PHASE A: Uses OpenAI to generate intelligent answers when available.
    OpenAI output is READ-ONLY (answer, confidence, resolved).
    
    Args:
        results: List of (article, confidence) tuples
        query: Original user query
        
    Returns:
        Dict with resolution status:
        - resolved: True if question is answered
        - confidence: Overall confidence level
        - answer: Formatted answer (if any)
        - sources: List of source article IDs
        - offer_ticket: Whether to offer ticket escalation
    """
    if not results:
        return {
            "resolved": False,
            "confidence": 0.0,
            "answer": None,
            "sources": [],
            "offer_ticket": True,
        }
    
    top_result, top_confidence = results[0]
    
    # =========================================================================
    # PHASE A: Try OpenAI-enhanced answer first
    # =========================================================================
    if OPENAI_ENABLED and results:
        openai_answer = _generate_openai_kb_answer(query, results)
        if openai_answer:
            answer_text = openai_answer["answer"]
            ai_confidence = openai_answer["confidence"]
            ai_resolved = openai_answer["resolved"]
            
            # Add escalation offer if not fully resolved
            if not ai_resolved:
                answer_text += "\n\n_If this doesn't fully answer your question, I can help you create a support ticket._"
            
            return {
                "resolved": ai_resolved,
                "confidence": ai_confidence,
                "answer": answer_text,
                "sources": [r[0].get("id") for r in results[:3] if r[0].get("id")],
                "offer_ticket": not ai_resolved,
            }
    
    # =========================================================================
    # Fallback: Template-based KB answer
    # =========================================================================
    
    # High confidence: resolved
    if top_confidence >= HIGH_CONFIDENCE_THRESHOLD:
        return {
            "resolved": True,
            "confidence": top_confidence,
            "answer": _format_kb_answer(top_result, top_confidence),
            "sources": [top_result.get("id")],
            "offer_ticket": False,
        }
    
    # Medium confidence: partial answer, offer escalation
    if top_confidence >= MEDIUM_CONFIDENCE_THRESHOLD:
        answer = _format_kb_answer(top_result, top_confidence)
        answer += "\n\n_If this doesn't fully answer your question, I can help you create a support ticket._"
        
        return {
            "resolved": False,  # Not fully resolved
            "confidence": top_confidence,
            "answer": answer,
            "sources": [top_result.get("id")],
            "offer_ticket": True,
        }
    
    # Low confidence: no good answer
    return {
        "resolved": False,
        "confidence": top_confidence,
        "answer": None,
        "sources": [],
        "offer_ticket": True,
    }


# ============================================================================
# MAIN KB HANDLER
# ============================================================================

def kb_handler(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handles knowledge base queries when user asks questions.
    
    PHASE 11 IMPLEMENTATION:
    Implements answer-first, ticket-fallback behavior.
    
    READS:
    - last_user_message: The user's question
    - routing_decision: Should be "kb_handler" to execute
    - kb_query_history: Previous queries (to prevent loops)
    
    DETERMINES:
    - Whether KB has a confident answer
    - Whether to escalate to ticket flow
    
    UPDATES STATE WITH:
    - kb_results: Answer and metadata
    - kb_resolved: Whether question was answered
    - kb_query_history: Updated with this query
    
    MUST NOT:
    - Extract ticket fields from KB content
    - Write to form fields
    - Modify form state
    - Crash on KB errors
    
    Args:
        state: Current global state
        
    Returns:
        Updated global state with KB results
    """
    # Check if we should execute
    routing_decision = state.get("routing_decision", "")
    if routing_decision != "kb_handler":
        # Not routed to KB, pass through
        return state
    
    # Get user's question
    last_user_message = state.get("last_user_message", "")
    
    if not last_user_message or not last_user_message.strip():
        # No question to answer
        return state
    
    # Get query history to prevent loops
    kb_query_history = state.get("kb_query_history", [])
    
    # Check if we've already answered this exact query
    recent_queries = [h.get("query", "").lower() for h in kb_query_history[-5:]]
    if last_user_message.lower() in recent_queries:
        # Already tried this query, don't repeat
        updated_state = state.copy()
        updated_state["kb_results"] = {
            "result": None,
            "kb_resolved": False,
            "offer_ticket": True,
            "message": "I've already looked into that. Would you like to create a support ticket?",
        }
        return updated_state
    
    # Query the knowledge base
    kb_response = _query_knowledge_base(last_user_message)
    
    # Determine resolution
    resolution = _determine_kb_resolution(
        results=kb_response.get("results", []),
        query=last_user_message
    )
    
    # Build query history entry
    query_entry = {
        "query": last_user_message,
        "timestamp": datetime.now().isoformat(),
        "kb_available": kb_response.get("kb_available", False),
        "resolved": resolution["resolved"],
        "confidence": resolution["confidence"],
        "sources": resolution["sources"],
    }
    
    new_query_history = kb_query_history.copy()
    new_query_history.append(query_entry)
    
    # Build KB results for response generator
    kb_results = {
        "result": resolution["answer"],
        "kb_resolved": resolution["resolved"],
        "confidence": resolution["confidence"],
        "sources": resolution["sources"],
        "offer_ticket": resolution["offer_ticket"],
        "kb_available": kb_response.get("kb_available", False),
        "error": kb_response.get("error"),
    }
    
    # Build updated state
    updated_state = state.copy()
    updated_state["kb_results"] = kb_results
    updated_state["kb_query_history"] = new_query_history
    
    # STATE-OF-THE-ART: Set escalation confirmation flag
    # After KB response, we need to ask "Did this help?"
    # This triggers escalation_gate to handle user confirmation
    if resolution["answer"]:  # If KB provided any answer (even partial)
        updated_state["pending_escalation_confirmation"] = True
        updated_state["kb_resolved"] = resolution["resolved"]
    else:
        # No KB answer - no need for confirmation, escalate directly
        updated_state["pending_escalation_confirmation"] = False
        updated_state["kb_resolved"] = False
    
    # IMPORTANT: We do NOT extract fields here
    # IMPORTANT: We do NOT write to form fields
    # IMPORTANT: KB errors are already handled gracefully
    
    return updated_state

