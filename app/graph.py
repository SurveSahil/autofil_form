"""
LangGraph Definition for Autofill Form System - TASK-DRIVEN

This module defines the state machine graph that orchestrates all nodes.

DESIGN PRINCIPLES:
1. DETERMINISTIC ROUTING - intent_router makes hard decisions
2. SUBMIT_TICKET intent -> IMMEDIATE submission (no questions)
3. All paths converge to response_generator for output
4. Form complete -> prompt for submission
"""

from langgraph.graph import StateGraph, END
from app.state import GlobalState
from app.nodes.chat_controller import chat_controller
from app.nodes.kb_handler import kb_handler
from app.nodes.intent_router import intent_router
from app.nodes.escalation_gate import escalation_gate
from app.nodes.schema_manager import schema_manager
from app.nodes.field_extractor import field_extractor
from app.nodes.field_merger import field_merger
from app.nodes.validation_checker import validation_checker
from app.nodes.missing_field_inquiry import missing_field_inquiry
from app.nodes.submission_controller import submission_controller
from app.nodes.response_generator import response_generator


# Import routing constants from intent_router
ROUTE_KB_HANDLER = "kb_handler"
ROUTE_FIELD_EXTRACTOR = "field_extractor"
ROUTE_SUBMIT_TICKET = "submit_ticket"  # NEW: Force submission
ROUTE_RESPONSE_ONLY = "response_only"
ROUTE_EXIT = "exit"
ROUTE_RESET = "reset"


def route_after_intent(state: GlobalState) -> str:
    """
    Routes after intent classification.
    
    STATE-OF-THE-ART ROUTING RULES:
    1. Escalation/Resolution confirmation -> escalation_gate
    2. SUBMIT_TICKET intent -> submission_controller (IMMEDIATE)
    3. Exit/Reset -> handlers
    4. KB question/problem -> kb_handler
    5. Response only -> response_generator
    6. Default -> field_extractor
    """
    routing_decision = state.get("routing_decision", ROUTE_FIELD_EXTRACTOR)
    safety_command = state.get("safety_command", "")
    current_intent = state.get("current_intent", "")
    
    # Safety commands bypass normal flow
    if safety_command == "exit" or routing_decision == ROUTE_EXIT:
        return "exit_handler"
    
    if safety_command == "reset" or routing_decision == ROUTE_RESET:
        return "reset_handler"
    
    # STATE-OF-THE-ART: Escalation/resolution confirmation -> escalation_gate
    if current_intent in ("escalation_confirmed", "resolution_confirmed"):
        return "escalation_gate"
    
    # SUBMIT_TICKET intent -> IMMEDIATE submission
    if routing_decision == ROUTE_SUBMIT_TICKET:
        return "submission_controller"
    
    # KB questions/problems -> kb_handler (resolve-first workflow)
    if routing_decision == ROUTE_KB_HANDLER:
        return "kb_handler"
    
    # Pure conversation (skip extraction)
    if routing_decision == ROUTE_RESPONSE_ONLY:
        return "response_generator"
    
    # Default: extraction path (goes through schema_manager first)
    if routing_decision == ROUTE_FIELD_EXTRACTOR:
        return "schema_manager"
    
    # Fallback: schema_manager
    return "schema_manager"


def route_after_escalation_gate(state: GlobalState) -> str:
    """
    Routes after escalation gate processes confirmation.
    
    Determines:
    - If resolution confirmed -> response_generator (for closure message)
    - If escalation confirmed -> field_extractor (start ticket creation)
    """
    escalation_confirmed = state.get("escalation_confirmed", False)
    resolution_confirmed = state.get("resolution_confirmed", False)
    
    if escalation_confirmed:
        # User confirmed escalation needed -> start ticket creation
        return "schema_manager"
    
    if resolution_confirmed:
        # User confirmed resolution -> show closure message
        return "response_generator"
    
    # Default: continue to response generator
    return "response_generator"


def route_after_validation(state: GlobalState) -> str:
    """
    Routes after validation check.
    
    Determines whether to:
    - Route to missing_field_inquiry (expose constraints)
    - Route to submission_controller (all fields valid)
    
    Note: In Phase C, missing_field_inquiry no longer generates questions.
    It exposes constraints for response_generator.
    """
    is_valid = state.get("is_form_valid", False)
    missing_fields = state.get("missing_required_fields", [])
    
    # If form is complete and valid, go to submission flow
    if is_valid and not missing_fields:
        return "submission_controller"
    
    # Otherwise, expose missing field constraints
    return "missing_field_inquiry"


def route_after_submission(state: GlobalState) -> str:
    """
    Routes after submission controller.
    
    If submission actually happened, go to response_generator to confirm.
    Otherwise, may need to continue conversation.
    """
    submission_state = state.get("submission_state", "idle")
    
    # Submission complete or in progress - let response_generator handle messaging
    if submission_state in ["submitted", "reviewing", "pending_submission"]:
        return "response_generator"
    
    # Cancelled or other state - let response_generator handle
    return "response_generator"


def should_continue_loop(state: GlobalState) -> str:
    """
    Determines if conversation should continue or end.
    
    In Phase C, we always END after response_generator.
    The next turn starts fresh from chat_controller.
    """
    return END


def exit_handler(state: GlobalState) -> GlobalState:
    """
    Handles exit command - terminates session gracefully.
    """
    updated_state = state.copy()
    updated_state["assistant_message"] = "Goodbye! Feel free to return if you need help."
    updated_state["session_ended"] = True
    return updated_state


def reset_handler(state: GlobalState) -> GlobalState:
    """
    Handles reset command - clears form state for new ticket.
    """
    updated_state = state.copy()
    updated_state["form_values"] = {}
    updated_state["extraction_results"] = {}
    updated_state["missing_required_fields"] = []
    updated_state["validation_errors"] = {}
    updated_state["is_form_valid"] = False
    updated_state["submission_state"] = "idle"
    updated_state["inquiry_history"] = {}
    updated_state["assistant_message"] = "No problem! Let's start fresh. What can I help you with?"
    return updated_state


def create_graph() -> StateGraph:
    """
    Creates and configures the LangGraph state machine.
    
    PHASE C Graph Structure:
    
    START → chat_controller → intent_router
    
    intent_router routes to:
      → kb_handler → response_generator → END
      → field_extractor → field_merger → validation_checker
      → response_generator → END (pure conversation)
      → exit_handler → END
      → reset_handler → response_generator → END
    
    validation_checker routes to:
      → missing_field_inquiry → response_generator → END
      → submission_controller → response_generator → END
    
    KEY PRINCIPLE:
    ALL paths converge to response_generator (LLM authority)
    before ending the turn.
    
    Returns:
        Compiled StateGraph ready for execution
    """
    workflow = StateGraph(GlobalState)
    
    # Register all nodes
    workflow.add_node("chat_controller", chat_controller)
    workflow.add_node("kb_handler", kb_handler)
    workflow.add_node("intent_router", intent_router)
    workflow.add_node("escalation_gate", escalation_gate)  # NEW: Escalation confirmation
    workflow.add_node("schema_manager", schema_manager)
    workflow.add_node("field_extractor", field_extractor)
    workflow.add_node("field_merger", field_merger)
    workflow.add_node("validation_checker", validation_checker)
    workflow.add_node("missing_field_inquiry", missing_field_inquiry)
    workflow.add_node("submission_controller", submission_controller)
    workflow.add_node("response_generator", response_generator)
    workflow.add_node("exit_handler", exit_handler)
    workflow.add_node("reset_handler", reset_handler)
    
    # Set entry point
    workflow.set_entry_point("chat_controller")
    
    # chat_controller → intent_router
    workflow.add_edge("chat_controller", "intent_router")
    
    # Conditional routing after intent classification
    workflow.add_conditional_edges(
        "intent_router",
        route_after_intent,
        {
            "kb_handler": "kb_handler",
            "escalation_gate": "escalation_gate",  # NEW: Escalation confirmation
            "schema_manager": "schema_manager",  # Schema before extraction
            "submission_controller": "submission_controller",  # Direct submit
            "response_generator": "response_generator",
            "exit_handler": "exit_handler",
            "reset_handler": "reset_handler",
        }
    )
    
    # KB path: kb_handler → response_generator (shows KB answer + asks "Did this help?")
    workflow.add_edge("kb_handler", "response_generator")
    
    # Escalation gate → conditional routing
    workflow.add_conditional_edges(
        "escalation_gate",
        route_after_escalation_gate,
        {
            "schema_manager": "schema_manager",  # Escalation confirmed -> start ticket
            "response_generator": "response_generator",  # Resolution confirmed -> closure
        }
    )
    
    # Schema path: schema_manager → field_extractor
    workflow.add_edge("schema_manager", "field_extractor")
    
    # Extraction path: field_extractor → field_merger → validation_checker
    workflow.add_edge("field_extractor", "field_merger")
    workflow.add_edge("field_merger", "validation_checker")
    
    # Conditional routing after validation
    workflow.add_conditional_edges(
        "validation_checker",
        route_after_validation,
        {
            "missing_field_inquiry": "missing_field_inquiry",
            "submission_controller": "submission_controller",
        }
    )
    
    # Missing field path: missing_field_inquiry → response_generator
    workflow.add_edge("missing_field_inquiry", "response_generator")
    
    # Submission controller → response_generator (for confirmation messaging)
    workflow.add_conditional_edges(
        "submission_controller",
        route_after_submission,
        {
            "response_generator": "response_generator",
        }
    )
    
    # Exit/reset handlers → END
    workflow.add_edge("exit_handler", END)
    workflow.add_edge("reset_handler", "response_generator")
    
    # Response generator always ends the turn
    workflow.add_edge("response_generator", END)
    
    # Compile the graph
    return workflow.compile()


# Create singleton graph instance
graph = create_graph()
