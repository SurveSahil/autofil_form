"""
Multi-Agent System for IT Support
- ChatbotAgent: Handles troubleshooting and KB queries
- TicketAgent: Handles ticket creation and management

This follows the reference architecture pattern with clear agent separation.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import os
import logging

logger = logging.getLogger(__name__)

# OpenAI imports
try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logger.warning("OpenAI not available")

# KB imports
try:
    from kb.vector_store import get_kb_store
    KB_AVAILABLE = True
except ImportError:
    KB_AVAILABLE = False
    logger.warning("KB not available")

OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")


# =============================================================================
# AGENT 1: CHATBOT AGENT - Troubleshooting & KB Search
# =============================================================================

class ChatbotAgent:
    """
    Specialized agent for IT troubleshooting using knowledge base
    Responsibilities:
    - Search KB for solutions
    - Provide troubleshooting steps
    - Detect when user needs ticket escalation
    - Ask "Let me know if this helps!" after KB solution
    """
    
    def __init__(self):
        self.name = "Chatbot Agent"
        self._openai_client = None
        if OPENAI_AVAILABLE and os.environ.get("OPENAI_API_KEY"):
            self._openai_client = OpenAI()
    
    def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Main processing function for chatbot agent
        
        Args:
            state: Current global state
            
        Returns:
            Updated state with chatbot response
        """
        messages = state.get("messages", [])
        user_message = messages[-1].get("content", "") if messages else ""
        awaiting_ticket_confirmation = state.get("awaiting_ticket_confirmation", False)
        
        # Handle ticket creation confirmation
        if awaiting_ticket_confirmation:
            return self._handle_ticket_confirmation(user_message, state)
        
        # Get KB and search for solutions
        kb_results = self._search_kb(user_message, messages, state)
        
        logger.info(f"[ChatbotAgent] KB found: {kb_results.get('found')}, confidence: {kb_results.get('confidence')}")
        
        # Check if user is reporting solution didn't work (ambiguous feedback)
        # This should only trigger AFTER we've shown a KB solution
        is_ambiguous_feedback = self._is_ambiguous_feedback(user_message, messages)
        
        # Check if user explicitly wants a ticket (but only if NOT a problem statement)
        # Problem statements should get KB search first
        wants_ticket = self._wants_ticket(user_message)
        is_problem_statement = self._is_problem_statement(user_message)
        
        logger.info(f"[ChatbotAgent] Ambiguous feedback: {is_ambiguous_feedback}, Wants ticket: {wants_ticket}, Is problem: {is_problem_statement}")
        
        # If KB found, ALWAYS show it first (even if user wants ticket)
        # Only skip KB if user explicitly says "create ticket" or "file ticket" (not just "not working")
        explicit_ticket_request = any(phrase in user_message.lower() for phrase in [
            "create ticket", "file ticket", "submit ticket", "open ticket", "i want a ticket",
            "i need to create a ticket", "i need a ticket", "need to create", "need a ticket",
            "create a ticket", "file a ticket", "submit a ticket", "open a ticket"
        ])
        
        # If user gives ambiguous feedback AFTER KB solution -> ASK about ticket
        if is_ambiguous_feedback:
            msg = "Would you like me to create a support ticket for this issue? I can help you file it with our support team. (yes/no)"
            logger.info("[ChatbotAgent] Ambiguous feedback detected - asking for ticket confirmation")
            return {
                "assistant_message": msg,
                "awaiting_ticket_confirmation": True,
                "detected_category": kb_results.get("detected_category")
            }
        
        # If explicit ticket request (including "yes, create a ticket"), handle it directly
        # Skip KB search for explicit ticket requests unless KB was already found
        if explicit_ticket_request:
            # If KB was found, still show it but then offer ticket
            if kb_results.get("found"):
                # Show KB first, then offer ticket
                response = self._generate_response(user_message, messages, kb_results, state)
                msg = f"{response}\n\nWould you like me to create a support ticket for this issue? I can help you file it with our support team. (yes/no)"
                logger.info("[ChatbotAgent] KB found but explicit ticket request - showing KB then offering ticket")
                return {
                    "assistant_message": msg,
                    "awaiting_ticket_confirmation": True,
                    "kb_used": True,
                    "kb_confidence": kb_results.get("confidence", "none"),
                    "detected_category": kb_results.get("detected_category"),
                    "kb_results": kb_results
                }
            else:
                # No KB found, direct handoff for explicit ticket request
                msg = "I'll transfer you to our Ticket Agent to create a support ticket.\n\nHANDOFF_TO_TICKET_AGENT"
                logger.info("[ChatbotAgent] Explicit ticket request (no KB) - direct handoff")
                return {
                    "assistant_message": msg,
                    "awaiting_ticket_confirmation": False,
                    "ticket_filing_requested": True,
                    "conversation_mode": False,
                    "detected_category": kb_results.get("detected_category")
                }
        
        # Generate response with KB context (ALWAYS show KB if found, even for problem statements)
        response = self._generate_response(user_message, messages, kb_results, state)
        
        return {
            "assistant_message": response,
            "kb_used": kb_results.get("found", False),
            "kb_confidence": kb_results.get("confidence", "none"),
            "detected_category": kb_results.get("detected_category"),
            "kb_results": kb_results
        }
    
    def _handle_ticket_confirmation(self, user_message: str, state: Dict[str, Any]) -> Dict[str, Any]:
        """Handle user's response to ticket creation confirmation"""
        response_lower = user_message.lower().strip()
        
        # User confirms ticket creation
        if any(word in response_lower for word in ["yes", "yeah", "yep", "sure", "ok", "okay", "please", "yup", "yess"]):
            msg = "I'll transfer you to our Ticket Agent to create a support ticket.\n\nHANDOFF_TO_TICKET_AGENT"
            logger.info("[ChatbotAgent] User confirmed ticket creation, handing off to TicketAgent")
            return {
                "assistant_message": msg,
                "awaiting_ticket_confirmation": False,
                "ticket_filing_requested": True,
                "conversation_mode": False
            }
        
        # User declines ticket creation
        elif any(word in response_lower for word in ["no", "nope", "nah", "cancel", "nevermind", "never mind"]):
            msg = "No problem! Is there anything else I can help you with?"
            logger.info("[ChatbotAgent] User declined ticket creation, staying in chatbot mode")
            return {
                "assistant_message": msg,
                "awaiting_ticket_confirmation": False
            }
        
        # Unclear response - ask again
        else:
            msg = "I didn't quite catch that. Would you like me to create a support ticket? (yes/no)"
            return {
                "assistant_message": msg,
                "awaiting_ticket_confirmation": True
            }
    
    def _search_kb(self, user_message: str, messages: List[Dict[str, Any]], state: Dict[str, Any]) -> Dict[str, Any]:
        """Search knowledge base for solutions"""
        if not KB_AVAILABLE:
            return {"found": False, "solutions": [], "confidence": "none", "detected_category": None}
        
        try:
            kb_store = get_kb_store()
            if not kb_store or not kb_store.is_available():
                return {"found": False, "solutions": [], "confidence": "none", "detected_category": None}
            
            # Detect category
            detected_cat = self._detect_category(user_message)
            
            # Build query from conversation history
            conversation_history = [m.get("content", "") for m in messages[:-1] if m.get("role") == "user"]
            
            # Search KB - build enhanced query with conversation context
            enhanced_query = user_message
            if conversation_history:
                context = " ".join(conversation_history[-3:])  # Last 3 user messages
                enhanced_query = f"{user_message} {context}"
            
            # Search KB - use lower threshold to catch more results
            results = kb_store.search(
                query=enhanced_query,
                top_k=3,
                min_confidence=0.15  # Lower threshold to catch more relevant results
            )
            
            if results and len(results) > 0:
                # Get best result (results is list of (article_dict, confidence_score) tuples)
                best_result = results[0]
                article_dict, confidence_score = best_result
                
                # Extract content
                content = article_dict.get("content", "")
                title = article_dict.get("title", "")
                
                # Format result
                formatted_result = f"{title}\n\n{content}" if title else content
                
                return {
                    "found": True,
                    "solutions": [{"content": formatted_result, "similarity": confidence_score}],
                    "confidence": "high" if confidence_score > 0.7 else "medium" if confidence_score > 0.5 else "low",
                    "detected_category": detected_cat,
                    "kb_result": formatted_result
                }
            
            return {"found": False, "solutions": [], "confidence": "low", "detected_category": detected_cat}
            
        except Exception as e:
            logger.warning(f"[ChatbotAgent] KB search error: {e}")
            return {"found": False, "solutions": [], "confidence": "none", "detected_category": None}
    
    def _detect_category(self, message: str) -> Optional[str]:
        """Detect issue category from user message"""
        message_lower = message.lower()
        
        categories = {
            "Network": ["wifi", "wireless", "internet", "connection", "network", "router", "vpn", "ethernet", "connected"],
            "Account": ["login", "password", "account", "locked", "authentication", "credentials", "mfa", "2fa", "sign in", "sign-in"],
            "Hardware": ["slow", "performance", "freeze", "crash", "hardware", "laptop", "computer", "monitor", "keyboard", "mouse", "battery", "screen", "display", "audio", "sound", "printer"],
            "Software": ["application", "program", "software", "install", "update", "app", "office", "word", "excel", "windows update"],
            "Email": ["email", "outlook", "mail", "inbox", "sending", "receiving", "emails"]
        }
        
        for category, keywords in categories.items():
            if any(keyword in message_lower for keyword in keywords):
                return category
        
        return "General"
    
    def _is_ambiguous_feedback(self, user_message: str, messages: List[Dict[str, Any]]) -> bool:
        """
        Detect if user is giving feedback that solution didn't work
        (e.g., "didn't help", "doesn't work", "still broken", "not fixed")
        """
        # Only check if we have previous messages
        if len(messages) < 2:
            return False
        
        # Check if previous bot message exists (any assistant message)
        prev_bot_msg = None
        for i in range(len(messages) - 2, -1, -1):
            if messages[i].get("role") == "assistant":
                prev_bot_msg = messages[i].get("content", "")
                break
        
        # If no previous bot message, can't be feedback
        if not prev_bot_msg:
            return False
        
        # Detect negative feedback phrases
        user_lower = user_message.lower().strip()
        negative_feedback = [
            "didn't help", "doesn't help", "did not help", "does not help",
            "still not working", "still broken", "still issue", "not fixed",
            "not resolved", "no it didn't", "no it doesn't", "nope", 
            "no", "i did not help", "it did not help", "it didn't help",
            "that didn't help", "that doesn't help", "it's still not working"
        ]
        
        # Check if user is giving negative feedback
        has_negative_feedback = any(phrase in user_lower for phrase in negative_feedback)
        
        # If there was a KB solution shown, any negative feedback counts
        if "Let me know if this helps!" in prev_bot_msg:
            return has_negative_feedback
        
        # If no KB solution was shown but user says "didn't help" or "no", 
        # they might be responding to a question or expressing frustration
        # Only trigger if it's clearly about a solution not working
        if has_negative_feedback and any(phrase in user_lower for phrase in [
            "didn't help", "doesn't help", "did not help", "does not help",
            "that didn't help", "that doesn't help"
        ]):
            return True
        
        return False
    
    def _wants_ticket(self, user_message: str) -> bool:
        """Check if user explicitly wants a ticket (not just reporting a problem)"""
        message_lower = user_message.lower()
        # Only explicit ticket requests, not problem statements
        explicit_keywords = [
            "create ticket", "file ticket", "submit ticket", "open ticket", 
            "i want a ticket", "i need a ticket", "escalate", "yes, create",
            "yes create", "create a ticket", "file a ticket"
        ]
        return any(keyword in message_lower for keyword in explicit_keywords)
    
    def _is_problem_statement(self, user_message: str) -> bool:
        """Check if user is reporting a problem (should get KB search first)"""
        message_lower = user_message.lower()
        problem_indicators = [
            "not working", "broken", "issue", "problem", "error", "doesn't work",
            "won't work", "can't", "unable to", "failed", "crash"
        ]
        return any(indicator in message_lower for indicator in problem_indicators)
    
    def _generate_response(self, user_message: str, messages: List[Dict[str, Any]], 
                          kb_results: Dict[str, Any], state: Dict[str, Any]) -> str:
        """Generate chatbot response with KB context"""
        if not self._openai_client:
            # Fallback: simple response
            if kb_results.get("found"):
                kb_result = kb_results.get("kb_result", "")
                return f"{kb_result}\n\nLet me know if this helps!"
            return "I couldn't find a specific solution. Could you please provide more details about the issue?"
        
        try:
            # Build system prompt with KB context
            if kb_results.get("found"):
                kb_context = kb_results.get("kb_result", "")
                confidence = kb_results.get("confidence", "low")
                confidence_note = "" if confidence in ["high", "medium"] else " (This is a partial match - please try these steps)"
                
                system_prompt = f"""You are the IT Support Chatbot Agent.

KNOWLEDGE BASE SOLUTION{confidence_note}:
{kb_context}

YOUR ROLE:
1. Provide clear troubleshooting steps from the knowledge base.
2. Format as numbered list if multiple steps
3. End with: "Let me know if this helps!"

Keep responses SHORT and solution-focused.
DO NOT mention tickets or escalation - I handle that separately."""
            else:
                system_prompt = """You are the IT Support Chatbot Agent.

YOUR ROLE:
1. Do not provide solutions from your knowledge base.
2. Say: "I couldn't find a specific solution, could you please provide more details about the issue?"

Keep responses SHORT and helpful.
DO NOT mention tickets or escalation - I handle that separately."""
            
            # Build messages for LLM
            llm_messages = [{"role": "system", "content": system_prompt}]
            
            # Add conversation history (last 6 messages)
            for msg in messages[-6:]:
                role = msg.get("role", "user")
                content = msg.get("content", "")
                if content and role in ["user", "assistant"]:
                    llm_messages.append({"role": role, "content": content})
            
            # Add current message
            if user_message:
                llm_messages.append({"role": "user", "content": user_message})
            
            response = self._openai_client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=llm_messages,
                temperature=0,
                max_tokens=300
            )
            
            if response.choices and response.choices[0].message:
                return response.choices[0].message.content.strip()
            
            # Fallback
            if kb_results.get("found"):
                kb_result = kb_results.get("kb_result", "")
                return f"{kb_result}\n\nLet me know if this helps!"
            return "I couldn't find a specific solution. Could you please provide more details about the issue?"
            
        except Exception as e:
            logger.warning(f"[ChatbotAgent] LLM generation failed: {e}")
            # Fallback
            if kb_results.get("found"):
                kb_result = kb_results.get("kb_result", "")
                return f"{kb_result}\n\nLet me know if this helps!"
            return "I couldn't find a specific solution. Could you please provide more details about the issue?"


# =============================================================================
# AGENT 2: TICKET AGENT - Ticket Creation & Management
# =============================================================================

class TicketAgent:
    """
    Specialized agent for ticket creation and management
    Responsibilities:
    - Collect ticket information step-by-step
    - Handle category-specific fields
    - Generate ticket preview
    - Submit tickets
    """
    
    def __init__(self):
        self.name = "Ticket Agent"
        self._openai_client = None
        if OPENAI_AVAILABLE and os.environ.get("OPENAI_API_KEY"):
            self._openai_client = OpenAI()
    
    def process_ticket_collection(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Collect ticket information step by step
        
        Args:
            state: Current global state
            
        Returns:
            Updated state with ticket collection progress
        """
        form_values = state.get("form_values", {})
        form_schema = state.get("form_schema", {})
        messages = state.get("messages", [])
        last_user_message = messages[-1].get("content", "") if messages else ""
        last_question = state.get("last_question")
        detected_category = state.get("detected_category")
        extra_field_index = state.get("current_extra_field_index", 0)
        confirmation_action = state.get("confirmation_action", "")
        
        # Handle edit mode - user wants to change a field
        if confirmation_action == "edit" and last_question is None:
            # User said "edit" from preview - ask what they want to change
            msg = "What would you like to change?\n\n• Type 'priority' to change priority level\n• Type 'category' to change category\n• Type 'description' to update description\n• Type 'name' to change name\n• Type 'email' to change email\n• Type 'cancel' to go back to preview"
            return {
                "assistant_message": msg,
                "form_values": form_values,
                "last_question": "edit_field_selection",
                "confirmation_action": "",  # Clear the action
                "current_extra_field_index": extra_field_index
            }
        
        # Process previous response
        updated_form_values, new_last_question, new_extra_index = self._process_user_response(
            form_values, last_question, last_user_message, 
            detected_category, extra_field_index, messages, form_schema
        )
        
        # Auto-fill fields from context
        updated_form_values = self._auto_fill_fields(updated_form_values, detected_category, messages, form_schema)
        
        # Update missing required fields
        from app.ticket_schema import get_missing_required_fields
        missing_required = get_missing_required_fields(updated_form_values)
        
        # Check for missing fields and ask next question
        # Pass new_last_question to override the state's last_question
        result = self._ask_next_field(updated_form_values, new_extra_index, state, form_schema, detected_category, new_last_question)
        
        # Update missing_required_fields in result
        result["missing_required_fields"] = missing_required
        result["form_values"] = updated_form_values
        
        return result
    
    def _process_user_response(self, form_values: Dict[str, Any], last_question: Optional[str], 
                               user_msg: str, detected_cat: Optional[str], extra_idx: int,
                               messages: List[Dict[str, Any]], form_schema: Dict[str, Any]) -> tuple:
        """Process user's response to previous question"""
        
        logger.info(f"[TicketAgent] _process_user_response - last_question={last_question}, user_msg='{user_msg}'")
        
        updated_form_values = form_values.copy()
        
        # Edit field selection - user chose which field to edit
        if last_question == "edit_field_selection":
            user_msg_lower = user_msg.lower().strip()
            logger.info(f"[TicketAgent] Edit mode - user said: '{user_msg_lower}'")
            if user_msg_lower == "cancel":
                # Go back to preview
                return updated_form_values, None, extra_idx
            elif user_msg_lower in ["priority", "category", "description", "name", "email"]:
                # Set that field as the question to ask
                logger.info(f"[TicketAgent] User selected field: {user_msg_lower}")
                return updated_form_values, user_msg_lower, extra_idx
            else:
                # Try to detect if user is providing a direct value instead of field name
                # Check for priority values
                if user_msg_lower in ["low", "medium", "high", "critical"]:
                    logger.info(f"[TicketAgent] Detected priority value: {user_msg_lower} - updating form")
                    updated_form_values["priority"] = {"value": user_msg_lower, "source": "user_response"}
                    logger.info(f"[TicketAgent] Priority updated in form_values: {updated_form_values.get('priority')}")
                    return updated_form_values, None, extra_idx  # Return None to trigger preview
                # Check for category values
                elif user_msg_lower in ["hardware", "software", "network", "account", "email", "other"]:
                    updated_form_values["category"] = {"value": user_msg_lower, "source": "user_response"}
                    return updated_form_values, None, extra_idx
                # Check for email pattern
                elif "@" in user_msg:
                    updated_form_values["email"] = {"value": user_msg, "source": "user_response"}
                    return updated_form_values, None, extra_idx
                # Otherwise, treat as description or invalid selection - ask again
                else:
                    logger.info(f"[TicketAgent] Invalid field selection: {user_msg_lower}")
                    return updated_form_values, "edit_field_selection", extra_idx
        
        # Category selection
        if last_question == "category":
            category_map = {
                "1": "hardware", "network": "network", "wifi": "network",
                "2": "account", "account": "account", "login": "account",
                "3": "hardware", "hardware": "hardware", "slow": "hardware",
                "4": "software", "software": "software", "app": "software",
                "5": "email", "email": "email", "outlook": "email",
                "6": "other", "general": "other", "other": "other"
            }
            matched = category_map.get(user_msg.lower().strip(), detected_cat or "other")
            updated_form_values["category"] = {"value": matched, "source": "user_response"}
            return updated_form_values, None, extra_idx
        
        # Priority selection
        if last_question == "priority":
            priority_map = {
                "low": "low", "medium": "medium", "high": "high", "critical": "critical",
                "1": "low", "2": "medium", "3": "high", "4": "critical"
            }
            matched = priority_map.get(user_msg.lower().strip(), "medium")
            updated_form_values["priority"] = {"value": matched, "source": "user_response"}
            return updated_form_values, None, extra_idx
        
        # Description
        if last_question == "description":
            if any(word in user_msg.lower() for word in ["no", "skip", "none", "nope"]):
                updated_form_values["description"] = {"value": "None provided", "source": "user_response"}
            else:
                updated_form_values["description"] = {"value": user_msg, "source": "user_response"}
            return updated_form_values, None, extra_idx
        
        # Name
        if last_question == "name":
            updated_form_values["name"] = {"value": user_msg, "source": "user_response"}
            return updated_form_values, None, extra_idx
        
        # Email
        if last_question == "email":
            updated_form_values["email"] = {"value": user_msg, "source": "user_response"}
            return updated_form_values, None, extra_idx
        
        # Device ID
        if last_question == "device_id":
            if any(word in user_msg.lower() for word in ["no", "none", "skip", "n/a"]):
                updated_form_values["device_id"] = {"value": "N/A", "source": "user_response"}
            else:
                updated_form_values["device_id"] = {"value": user_msg, "source": "user_response"}
            return updated_form_values, None, extra_idx
        
        return updated_form_values, last_question, extra_idx
    
    def _auto_fill_fields(self, form_values: Dict[str, Any], detected_cat: Optional[str],
                         messages: List[Dict[str, Any]], form_schema: Dict[str, Any]) -> Dict[str, Any]:
        """Auto-fill fields from context using LLM
        
        NOTE: form_values parameter may already be modified by _process_user_response,
        so we must not overwrite it. We return the same dict with additional fields filled in.
        """
        # Don't copy - the form_values passed in is already a copy from _process_user_response
        # and may contain updates we need to preserve
        
        # Auto-fill category if detected
        if not form_values.get("category") and detected_cat:
            # Map detected category to our schema
            category_map = {
                "Network": "network",
                "Account": "account",
                "Hardware": "hardware",
                "Software": "software",
                "Email": "email",
                "General": "other"
            }
            mapped_cat = category_map.get(detected_cat, "other")
            form_values["category"] = {"value": mapped_cat, "source": "auto_detected"}
        
        # Auto-fill description/issue_summary from conversation
        if not form_values.get("description"):
            # Extract issue description from conversation
            # Look for problem statements, not just any user message
            for msg in messages:
                if msg.get("role") == "user":
                    content = msg.get("content", "")
                    # Skip short messages, confirmations, and field responses
                    if len(content) > 10:
                        # Skip if it's a confirmation, field value, or command
                        skip_words = ["yes", "no", "ok", "sure", "submit", "edit", "cancel", 
                                     "hardware", "software", "network", "account", "email", "other",
                                     "low", "medium", "high", "critical"]
                        # Skip if it looks like an email
                        if "@" in content:
                            continue
                        # Skip if it's just a single word that's a category or priority
                        if content.lower().strip() in skip_words:
                            continue
                        # Skip if it's a field response (too short or looks like a name/email)
                        if len(content.split()) <= 2 and any(char in content for char in ["@", "."]):
                            continue
                        # Use this as description if it looks like a problem statement
                        if any(word in content.lower() for word in ["not working", "broken", "issue", "problem", "error", "help", "ticket"]):
                            form_values["description"] = {"value": content, "source": "conversation"}
                            break
                        # Or use first meaningful message that's not a field response
                        elif len(content.split()) > 3:  # Multi-word message likely to be a description
                            form_values["description"] = {"value": content, "source": "conversation"}
                            break
        
        return form_values
    
    def _ask_next_field(self, form_values: Dict[str, Any], extra_idx: int, 
                       state: Dict[str, Any], form_schema: Dict[str, Any],
                       detected_category: Optional[str], override_last_question: Optional[str] = "__NOT_PROVIDED__") -> Dict[str, Any]:
        """Ask for next missing field
        
        Args:
            override_last_question: If provided (not "__NOT_PROVIDED__"), use this instead of state's last_question
        """
        from app.ticket_schema import REQUIRED_FIELDS, OPTIONAL_FIELDS
        
        # Get field values (handle both dict and direct value formats)
        def get_field_value(field_id: str) -> Optional[str]:
            field_data = form_values.get(field_id)
            if isinstance(field_data, dict):
                return field_data.get("value")
            return field_data
        
        last_question = override_last_question if override_last_question != "__NOT_PROVIDED__" else state.get("last_question")
        
        # Handle edit field selection
        if last_question == "edit_field_selection":
            msg = "What would you like to change?\n\n• Type 'priority' to change priority level\n• Type 'category' to change category\n• Type 'description' to update description\n• Type 'name' to change name\n• Type 'email' to change email\n• Type 'cancel' to go back to preview"
            return {
                "assistant_message": msg,
                "form_values": form_values,
                "last_question": "edit_field_selection",
                "current_extra_field_index": extra_idx
            }
        
        # Handle re-asking for specific fields during edit (even if they already have values)
        # Priority - can be asked even if already filled (during edit flow)
        if last_question == "priority":
            msg = """Priority level?

  • **Low:** Can wait
  • **Medium:** Affecting work
  • **High:** Blocking work
  • **Critical:** System down

Choose: Low, Medium, High, or Critical"""
            return {
                "assistant_message": msg,
                "form_values": form_values,
                "last_question": "priority",
                "current_extra_field_index": extra_idx
            }
        
        # Category - can be asked even if already filled (during edit flow)
        if last_question == "category":
            msg = """What category best describes your issue?

  1. **Hardware** - Computer/Device issues
  2. **Software** - Application errors
  3. **Network** - WiFi, Internet, VPN
  4. **Account** - Login, Password, MFA
  5. **Email** - Outlook, Email issues
  6. **Other** - Other IT issues

Choose (1-6 or type name):"""
            return {
                "assistant_message": msg,
                "form_values": form_values,
                "last_question": "category",
                "current_extra_field_index": extra_idx
            }
        
        # Name - can be asked even if already filled (during edit flow)
        if last_question == "name":
            msg = "What is your name?"
            return {
                "assistant_message": msg,
                "form_values": form_values,
                "last_question": "name",
                "current_extra_field_index": extra_idx
            }
        
        # Email - can be asked even if already filled (during edit flow)
        if last_question == "email":
            msg = "What is your email address?"
            return {
                "assistant_message": msg,
                "form_values": form_values,
                "last_question": "email",
                "current_extra_field_index": extra_idx
            }
        
        # Description - can be asked even if already filled (during edit flow)
        if last_question == "description":
            msg = "Any additional details about the issue? (Type 'no' to skip)"
            return {
                "assistant_message": msg,
                "form_values": form_values,
                "last_question": "description",
                "current_extra_field_index": extra_idx
            }
        
        # Check required fields in order
        required_fields = REQUIRED_FIELDS
        
        # Category
        if not get_field_value("category"):
            msg = """What category best describes your issue?

  1. **Hardware** - Computer/Device issues
  2. **Software** - Application errors
  3. **Network** - WiFi, Internet, VPN
  4. **Account** - Login, Password, MFA
  5. **Email** - Outlook, Email issues
  6. **Other** - Other IT issues

Choose (1-6 or type name):"""
            return {
                "assistant_message": msg,
                "form_values": form_values,
                "last_question": "category",
                "current_extra_field_index": extra_idx
            }
        
        # Name
        if not get_field_value("name"):
            msg = "What is your name?"
            return {
                "assistant_message": msg,
                "form_values": form_values,
                "last_question": "name",
                "current_extra_field_index": extra_idx
            }
        
        # Email
        if not get_field_value("email"):
            msg = "What is your email address?"
            return {
                "assistant_message": msg,
                "form_values": form_values,
                "last_question": "email",
                "current_extra_field_index": extra_idx
            }
        
        # Priority
        if not get_field_value("priority"):
            msg = """Priority level?

  • **Low:** Can wait
  • **Medium:** Affecting work
  • **High:** Blocking work
  • **Critical:** System down

Choose: Low, Medium, High, or Critical"""
            return {
                "assistant_message": msg,
                "form_values": form_values,
                "last_question": "priority",
                "current_extra_field_index": extra_idx
            }
        
        # Description
        if not get_field_value("description"):
            msg = "Any additional details about the issue? (Type 'no' to skip)"
            return {
                "assistant_message": msg,
                "form_values": form_values,
                "last_question": "description",
                "current_extra_field_index": extra_idx
            }
        
        # All done - ready for preview
        return {
            "assistant_message": "Perfect! Let me show you the ticket preview...",
            "form_values": form_values,
            "last_question": None,
            "current_extra_field_index": 0,
            "ticket_collection_complete": True,
            "confirmation_action": "",
            "awaiting_confirmation": False
        }


# Global agent instances
_chatbot_agent = None
_ticket_agent = None


def get_chatbot_agent() -> ChatbotAgent:
    """Get the global chatbot agent instance"""
    global _chatbot_agent
    if _chatbot_agent is None:
        _chatbot_agent = ChatbotAgent()
    return _chatbot_agent


def get_ticket_agent() -> TicketAgent:
    """Get the global ticket agent instance"""
    global _ticket_agent
    if _ticket_agent is None:
        _ticket_agent = TicketAgent()
    return _ticket_agent

