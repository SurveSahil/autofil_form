"""
LangGraph Definition - Reference Architecture Pattern

This follows the reference architecture with clear agent separation:
- ChatbotAgent handles KB search and troubleshooting
- TicketAgent handles ticket collection
- Simple routing based on state flags
"""

from langgraph.graph import StateGraph, END
from app.state import GlobalState
from app.nodes.chat_controller import chat_controller
from app.nodes.chatbot_node import chatbot_node
from app.nodes.ticket_collection import ticket_collection_node
from app.nodes.ticket_preview import ticket_preview_node
from app.nodes.ticket_confirmation import ticket_confirmation_node
from app.nodes.submit_ticket import submit_ticket_node
from app.nodes.exit_handler import exit_handler
from app.nodes.reset_handler import reset_handler


# =============================================================================
# ROUTING LOGIC (matching reference pattern)
# =============================================================================

def route_chatbot(state: GlobalState) -> str:
    """
    Routes from chatbot based on state.
    
    This matches the reference architecture:
    - If awaiting ticket creation confirmation, stay in chatbot
    - If awaiting confirmation (preview shown), route to confirmation
    - If last_question is set (ticket field being asked), route to ticket_collection
    - If HANDOFF_TO_TICKET_AGENT signal, route to ticket_collection
    - Otherwise, END (stay in chatbot)
    """
    # Safety commands
    safety_command = state.get("safety_command", "")
    if safety_command == "exit":
        return "exit_handler"
    if safety_command == "reset":
        return "reset_handler"
    
    # If awaiting ticket creation confirmation, stay in chatbot
    if state.get("awaiting_ticket_confirmation", False):
        return END  # Stay in chatbot, will process confirmation on next user input
    
    # Get all possible ticket question fields
    from app.ticket_schema import REQUIRED_FIELDS, OPTIONAL_FIELDS
    ticket_questions = [f["field_id"] for f in REQUIRED_FIELDS + OPTIONAL_FIELDS]
    
    # If we're in edit mode (asking which field to edit), route to ticket_collection
    # This takes precedence over awaiting_confirmation
    last_question = state.get("last_question")
    if last_question == "edit_field_selection" or last_question in ticket_questions:
        return "ticket_collection"
    
    # If awaiting confirmation (preview shown), route to confirmation handler
    if state.get("awaiting_confirmation", False):
        return "ticket_confirmation"
    
    # Check last message for agent handoff trigger
    messages = state.get("messages", [])
    if messages:
        last_msg = messages[-1]
        if isinstance(last_msg, dict):
            content = last_msg.get("content", "")
        else:
            content = str(last_msg)
        
        # Check for agent handoff signal
        if "HANDOFF_TO_TICKET_AGENT" in content:
            return "ticket_collection"
        # Legacy handoff (for backwards compatibility)
        if "handoff_to_ticket" in content.lower():
            return "ticket_collection"
    
    return END


def route_ticket_collection(state: GlobalState) -> str:
    """
    Routes from ticket collection - check if all fields collected.
    
    This matches the reference architecture:
    - If ticket_collection_complete, route to ticket_preview
    - Otherwise, END (wait for user response)
    """
    # Check if collection is complete
    if state.get("ticket_collection_complete", False):
        return "ticket_preview"
    
    return END  # Wait for user response


def route_confirmation(state: GlobalState) -> str:
    """
    Routes from confirmation based on user's choice.
    
    This matches the reference architecture:
    - submit → submit_ticket
    - edit → ticket_collection
    - cancel → END
    """
    action = state.get("confirmation_action", "")
    
    if action == "submit":
        return "submit_ticket"
    elif action == "edit":
        return "ticket_collection"
    elif action == "cancel":
        return END  # Just end, state already reset
    else:
        return END  # Invalid response, wait for valid input


# =============================================================================
# BUILD WORKFLOW GRAPH
# =============================================================================

def create_graph() -> StateGraph:
    """
    Creates and configures the LangGraph state machine.
    
    This follows the reference architecture pattern:
    
    START → chat_controller → chatbot
    
    chatbot routes to:
      → ticket_collection (if HANDOFF_TO_TICKET_AGENT or last_question set)
      → ticket_confirmation (if awaiting_confirmation)
      → END (stay in chatbot)
    
    ticket_collection routes to:
      → ticket_preview (if ticket_collection_complete)
      → END (wait for user response)
    
    ticket_preview → END
    
    ticket_confirmation routes to:
      → submit_ticket (if action == "submit")
      → ticket_collection (if action == "edit")
      → END (if action == "cancel")
    
    submit_ticket → END
    
    Returns:
        Compiled StateGraph ready for execution
    """
    workflow = StateGraph(GlobalState)
    
    # Add all nodes
    workflow.add_node("chat_controller", chat_controller)
    workflow.add_node("chatbot", chatbot_node)
    workflow.add_node("ticket_collection", ticket_collection_node)
    workflow.add_node("ticket_preview", ticket_preview_node)
    workflow.add_node("ticket_confirmation", ticket_confirmation_node)
    workflow.add_node("submit_ticket", submit_ticket_node)
    workflow.add_node("exit_handler", exit_handler)
    workflow.add_node("reset_handler", reset_handler)
    
    # Set entry point
    workflow.set_entry_point("chat_controller")
    
    # chat_controller → chatbot
    workflow.add_edge("chat_controller", "chatbot")
    
    # chatbot → conditional routing
    workflow.add_conditional_edges(
        "chatbot",
        route_chatbot,
        {
            "ticket_collection": "ticket_collection",
            "ticket_confirmation": "ticket_confirmation",
            END: END
        }
    )
    
    # ticket_collection → conditional routing
    workflow.add_conditional_edges(
        "ticket_collection",
        route_ticket_collection,
        {
            "ticket_preview": "ticket_preview",
            END: END
        }
    )
    
    # ticket_preview → END
    workflow.add_edge("ticket_preview", END)
    
    # ticket_confirmation → conditional routing
    workflow.add_conditional_edges(
        "ticket_confirmation",
        route_confirmation,
        {
            "submit_ticket": "submit_ticket",
            "ticket_collection": "ticket_collection",
            END: END
        }
    )
    
    # submit_ticket → END
    workflow.add_edge("submit_ticket", END)
    
    # exit_handler → END
    workflow.add_edge("exit_handler", END)
    
    # reset_handler → chatbot (start fresh)
    workflow.add_edge("reset_handler", "chatbot")
    
    # Compile the graph with MemorySaver (like reference)
    from langgraph.checkpoint.memory import MemorySaver
    memory = MemorySaver()
    return workflow.compile(checkpointer=memory)


# Create singleton graph instance
_graph = None


def get_graph():
    """Get the compiled graph instance"""
    global _graph
    if _graph is None:
        _graph = create_graph()
    return _graph
