"""
Streamlit UI for LangGraph IT Support Chatbot

A professional, responsive chat interface with:
- Real-time form tracking
- Ticket preview display
- Session management
- Status indicators
"""

import streamlit as st
from datetime import datetime
from typing import Dict, Any, Optional
import time
import uuid

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

# Import backend components
from app.graph import get_graph
from app.state import GlobalState
from app.ticket_schema import build_form_schema, REQUIRED_FIELDS, OPTIONAL_FIELDS

# Import UI components
from ui_components import (
    format_bot_message,
    render_priority_badge,
    render_category_badge,
    render_ticket_card,
    render_metrics_row,
    render_welcome_hero,
    render_feature_cards,
    render_help_section,
)

# =============================================================================
# CONFIGURATION
# =============================================================================

# Page configuration
st.set_page_config(
    page_title="IT Support Assistant",
    page_icon="🎫",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'Get Help': None,
        'Report a bug': None,
        'About': "# IT Support Assistant\nPowered by LangGraph AI"
    }
)

# =============================================================================
# CACHED RESOURCES
# =============================================================================

@st.cache_resource
def get_cached_graph():
    """Cache the LangGraph instance for performance."""
    return get_graph()


@st.cache_data
def get_form_schema():
    """Cache the form schema."""
    return build_form_schema()


@st.cache_data
def get_field_labels() -> Dict[str, str]:
    """Cache field ID to label mapping."""
    labels = {}
    for field in REQUIRED_FIELDS + OPTIONAL_FIELDS:
        labels[field["field_id"]] = field.get("label", field["field_id"].title())
    return labels


# =============================================================================
# CSS STYLING
# =============================================================================

def inject_custom_css():
    """Inject custom CSS for professional styling."""
    st.markdown("""
    <style>
    /* Main container styling */
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 1200px;
    }
    
    /* Chat container */
    .chat-container {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1rem;
        border-radius: 10px;
        margin-bottom: 1rem;
    }
    
    /* Message bubbles */
    .user-message {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 12px 18px;
        border-radius: 18px 18px 4px 18px;
        margin: 8px 0;
        max-width: 80%;
        margin-left: auto;
        box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3);
    }
    
    .bot-message {
        background: #f0f2f6;
        color: #1f2937;
        padding: 12px 18px;
        border-radius: 18px 18px 18px 4px;
        margin: 8px 0;
        max-width: 85%;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
    }
    
    /* Status badges */
    .status-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 500;
        margin: 2px;
    }
    
    .status-conversation {
        background: #dbeafe;
        color: #1e40af;
    }
    
    .status-ticket {
        background: #fef3c7;
        color: #92400e;
    }
    
    .status-preview {
        background: #d1fae5;
        color: #065f46;
    }
    
    .status-complete {
        background: #dcfce7;
        color: #166534;
    }
    
    /* Form progress */
    .field-filled {
        background: #dcfce7;
        border-left: 4px solid #22c55e;
        padding: 8px 12px;
        margin: 4px 0;
        border-radius: 0 8px 8px 0;
    }
    
    .field-missing {
        background: #fef2f2;
        border-left: 4px solid #ef4444;
        padding: 8px 12px;
        margin: 4px 0;
        border-radius: 0 8px 8px 0;
    }
    
    .field-current {
        background: #fef3c7;
        border-left: 4px solid #f59e0b;
        padding: 8px 12px;
        margin: 4px 0;
        border-radius: 0 8px 8px 0;
        animation: pulse 2s infinite;
    }
    
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.7; }
    }
    
    /* Ticket preview card */
    .ticket-preview {
        background: white;
        border: 2px solid #e5e7eb;
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
    }
    
    .ticket-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 12px 16px;
        border-radius: 8px;
        margin-bottom: 16px;
        font-weight: 600;
    }
    
    .ticket-field {
        display: flex;
        padding: 8px 0;
        border-bottom: 1px solid #f3f4f6;
    }
    
    .ticket-label {
        font-weight: 600;
        color: #4b5563;
        min-width: 120px;
    }
    
    .ticket-value {
        color: #1f2937;
    }
    
    /* Priority badges */
    .priority-low { background: #dbeafe; color: #1e40af; }
    .priority-medium { background: #fef3c7; color: #92400e; }
    .priority-high { background: #fee2e2; color: #991b1b; }
    .priority-critical { background: #7f1d1d; color: white; }
    
    /* Sidebar styling */
    .sidebar .sidebar-content {
        background: #f8fafc;
    }
    
    /* Buttons */
    .stButton > button {
        border-radius: 8px;
        font-weight: 500;
        transition: all 0.2s;
    }
    
    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
    }
    
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    
    /* Input styling */
    .stTextInput > div > div > input {
        border-radius: 20px;
        border: 2px solid #e5e7eb;
        padding: 12px 20px;
    }
    
    .stTextInput > div > div > input:focus {
        border-color: #667eea;
        box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.2);
    }
    
    /* Metrics styling */
    [data-testid="stMetricValue"] {
        font-size: 1.5rem;
    }
    
    /* Expander styling */
    .streamlit-expanderHeader {
        font-weight: 600;
        color: #374151;
    }
    </style>
    """, unsafe_allow_html=True)


# =============================================================================
# STATE MANAGEMENT
# =============================================================================

def generate_session_id() -> str:
    """Generate unique session ID."""
    return f"streamlit-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:8]}"


def create_initial_state(session_id: str) -> GlobalState:
    """Create initial conversation state."""
    form_schema = get_form_schema()
    
    return {
        "conversation_id": session_id,
        "messages": [],
        "form_schema": form_schema,
        "form_data": {},
        "form_values": {},
        "is_form_valid": False,
        "validation_errors": {},
        "missing_fields": ["name", "email", "category", "description", "priority"],
        "missing_required_fields": ["name", "email", "category", "description", "priority"],
        "required_field_ids": ["name", "email", "category", "description", "priority"],
        "optional_field_ids": ["device_id", "location", "phone"],
        "submission_state": "idle",
        "last_user_message": "",
        "user_message": "",
        "assistant_message": "",
        "intent_classification": {},
        "routing_decision": "",
        "extraction_results": {},
        "kb_results": {},
        "kb_query_history": [],
        "kb_resolved": False,
        "pending_escalation_confirmation": False,
        "escalation_confirmed": False,
        "resolution_confirmed": False,
        "escalation_attempts": 0,
        "conversation_mode": True,
        "ticket_filing_requested": False,
        "last_question": None,
        "awaiting_confirmation": False,
        "awaiting_ticket_confirmation": False,
        "confirmation_action": None,
        "ticket_collection_complete": False,
        "current_extra_field_index": 0,
        "current_agent": "chatbot",
        "ticket_preview_shown": False,
        "safety_command": "",
        "merge_audit": [],
        "validation_summary": {},
        "pending_question": None,
        "inquiry_history": {},
        "submission_summary": {},
        "last_command": None,
    }


def initialize_session_state():
    """Initialize Streamlit session state."""
    if "session_id" not in st.session_state:
        st.session_state.session_id = generate_session_id()
    
    if "state" not in st.session_state:
        st.session_state.state = create_initial_state(st.session_state.session_id)
    
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    
    if "processing" not in st.session_state:
        st.session_state.processing = False
    
    if "submitted_tickets" not in st.session_state:
        st.session_state.submitted_tickets = []


def reset_conversation():
    """Reset the conversation state."""
    st.session_state.session_id = generate_session_id()
    st.session_state.state = create_initial_state(st.session_state.session_id)
    st.session_state.chat_history = []
    st.session_state.processing = False


# =============================================================================
# GRAPH INVOCATION
# =============================================================================

def invoke_graph(state: GlobalState, user_input: str) -> GlobalState:
    """Invoke the LangGraph with user input."""
    state["last_user_message"] = user_input
    state["user_message"] = user_input
    
    app = get_cached_graph()
    thread_id = state.get("conversation_id", "default-thread")
    config = {"configurable": {"thread_id": thread_id}}
    
    final_state = state.copy()
    
    try:
        if not state.get("messages"):
            input_message = state.copy()
        else:
            input_message = {"last_user_message": user_input, "user_message": user_input}
        
        for event in app.stream(input_message, config=config):
            for node_name, state_update in event.items():
                if state_update:
                    final_state = {**final_state, **state_update}
        
        return final_state
    except Exception as e:
        st.error(f"Error processing request: {str(e)}")
        return state


def process_user_input(user_input: str):
    """Process user input and update chat."""
    if not user_input.strip():
        return
    
    # Add user message to chat history
    st.session_state.chat_history.append({
        "role": "user",
        "content": user_input,
        "timestamp": datetime.now().isoformat()
    })
    
    # Process through graph
    st.session_state.state = invoke_graph(st.session_state.state, user_input)
    
    # Extract assistant response
    response = st.session_state.state.get("assistant_message", "")
    
    if not response:
        messages = st.session_state.state.get("messages", [])
        if messages:
            last_msg = messages[-1]
            if isinstance(last_msg, dict) and last_msg.get("role") == "assistant":
                content = last_msg.get("content", "")
                if "HANDOFF_TO_TICKET_AGENT" not in content:
                    response = content
    
    if response:
        st.session_state.chat_history.append({
            "role": "assistant",
            "content": response,
            "timestamp": datetime.now().isoformat()
        })
    
    # Check if ticket was submitted
    if st.session_state.state.get("submission_state") == "submitted":
        submission = st.session_state.state.get("submission_summary", {})
        if submission and submission not in st.session_state.submitted_tickets:
            st.session_state.submitted_tickets.append(submission)


# =============================================================================
# UI COMPONENTS
# =============================================================================

def render_header():
    """Render the main header."""
    col1, col2, col3 = st.columns([1, 3, 1])
    
    with col1:
        st.markdown("# 🎫")
    
    with col2:
        st.markdown("# IT Support Assistant")
        st.markdown("*Powered by LangGraph AI*")
    
    with col3:
        if st.button("🔄 New Chat", use_container_width=True, type="secondary"):
            reset_conversation()
            st.rerun()


def render_status_bar():
    """Render conversation status bar."""
    state = st.session_state.state
    
    # Determine current status
    if state.get("awaiting_confirmation"):
        status = "preview"
        status_text = "📋 Review Preview"
        status_class = "status-preview"
    elif state.get("ticket_filing_requested") or state.get("last_question"):
        status = "ticket"
        status_text = "📝 Collecting Info"
        status_class = "status-ticket"
    elif state.get("submission_state") == "submitted":
        status = "complete"
        status_text = "✅ Ticket Submitted"
        status_class = "status-complete"
    else:
        status = "conversation"
        status_text = "💬 Conversation"
        status_class = "status-conversation"
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(f"""
        <div class="status-badge {status_class}">{status_text}</div>
        """, unsafe_allow_html=True)
    
    with col2:
        agent = state.get("current_agent", "chatbot")
        agent_icon = "🤖" if agent == "chatbot" else "📋"
        st.markdown(f"**Agent:** {agent_icon} {agent.title()}")
    
    with col3:
        msg_count = len(st.session_state.chat_history)
        st.markdown(f"**Messages:** {msg_count}")
    
    with col4:
        ticket_count = len(st.session_state.submitted_tickets)
        st.markdown(f"**Tickets:** {ticket_count}")


def render_chat_messages():
    """Render chat message history."""
    chat_container = st.container()
    
    with chat_container:
        for msg in st.session_state.chat_history:
            role = msg["role"]
            content = msg["content"]
            
            if role == "user":
                with st.chat_message("user", avatar="👤"):
                    st.markdown(content)
            else:
                with st.chat_message("assistant", avatar="🤖"):
                    # Format markdown content properly
                    st.markdown(content)


def render_form_progress():
    """Render form filling progress in sidebar."""
    state = st.session_state.state
    form_values = state.get("form_values", {})
    last_question = state.get("last_question")
    field_labels = get_field_labels()
    
    st.sidebar.markdown("### 📋 Form Progress")
    
    # Required fields
    st.sidebar.markdown("**Required Fields**")
    
    required_field_ids = ["name", "email", "category", "description", "priority"]
    
    for field_id in required_field_ids:
        label = field_labels.get(field_id, field_id.title())
        value = form_values.get(field_id)
        
        if isinstance(value, dict):
            value = value.get("value", "")
        
        if field_id == last_question:
            st.sidebar.markdown(f"""
            <div class="field-current">
                <strong>⏳ {label}</strong><br/>
                <em>Waiting for input...</em>
            </div>
            """, unsafe_allow_html=True)
        elif value:
            display_value = str(value)[:30] + "..." if len(str(value)) > 30 else value
            st.sidebar.markdown(f"""
            <div class="field-filled">
                <strong>✅ {label}</strong><br/>
                {display_value}
            </div>
            """, unsafe_allow_html=True)
        else:
            st.sidebar.markdown(f"""
            <div class="field-missing">
                <strong>○ {label}</strong><br/>
                <em>Not provided</em>
            </div>
            """, unsafe_allow_html=True)
    
    # Progress bar
    filled_count = sum(1 for fid in required_field_ids if form_values.get(fid))
    progress = filled_count / len(required_field_ids)
    
    st.sidebar.progress(progress, text=f"{filled_count}/{len(required_field_ids)} fields completed")


def render_ticket_preview_card():
    """Render ticket preview as a card."""
    state = st.session_state.state
    
    if not state.get("awaiting_confirmation") and not state.get("ticket_preview_shown"):
        return
    
    form_values = state.get("form_values", {})
    if not form_values:
        return
    
    field_labels = get_field_labels()
    
    def get_value(field_id):
        val = form_values.get(field_id)
        if isinstance(val, dict):
            return val.get("value", "Not provided")
        return val or "Not provided"
    
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 📋 Ticket Preview")
    
    # Create preview card
    with st.sidebar.container():
        st.markdown("""
        <div class="ticket-preview">
            <div class="ticket-header">🎫 Support Ticket</div>
        </div>
        """, unsafe_allow_html=True)
        
        # User info
        st.markdown("**👤 User Information**")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"**Name:** {get_value('name')}")
        with col2:
            st.markdown(f"**Email:** {get_value('email')}")
        
        st.markdown("---")
        
        # Issue details
        st.markdown("**📝 Issue Details**")
        
        category = get_value('category')
        st.markdown(f"**Category:** {category.title() if category != 'Not provided' else category}")
        
        priority = get_value('priority')
        priority_colors = {
            'low': '🟢',
            'medium': '🟡', 
            'high': '🟠',
            'critical': '🔴'
        }
        priority_icon = priority_colors.get(priority.lower(), '⚪') if priority != 'Not provided' else '⚪'
        st.markdown(f"**Priority:** {priority_icon} {priority.title() if priority != 'Not provided' else priority}")
        
        description = get_value('description')
        st.markdown(f"**Description:**")
        st.markdown(f">{description}")


def render_submitted_tickets():
    """Render list of submitted tickets."""
    if not st.session_state.submitted_tickets:
        return
    
    st.sidebar.markdown("---")
    st.sidebar.markdown("### ✅ Submitted Tickets")
    
    for i, ticket in enumerate(st.session_state.submitted_tickets, 1):
        ticket_id = ticket.get("ticket_id", f"TKT-{i}")
        with st.sidebar.expander(f"🎫 {ticket_id}"):
            st.json(ticket)


def render_quick_actions():
    """Render quick action buttons."""
    st.sidebar.markdown("---")
    st.sidebar.markdown("### ⚡ Quick Actions")
    
    col1, col2 = st.sidebar.columns(2)
    
    with col1:
        if st.button("📝 New Ticket", use_container_width=True):
            process_user_input("I need to create a ticket")
            st.rerun()
    
    with col2:
        if st.button("❓ Get Help", use_container_width=True):
            process_user_input("What can you help me with?")
            st.rerun()
    
    # Context-aware actions
    state = st.session_state.state
    
    if state.get("awaiting_confirmation"):
        st.sidebar.markdown("**Preview Actions:**")
        col1, col2, col3 = st.sidebar.columns(3)
        
        with col1:
            if st.button("✅ Submit", use_container_width=True, type="primary"):
                process_user_input("submit")
                st.rerun()
        
        with col2:
            if st.button("✏️ Edit", use_container_width=True):
                process_user_input("edit")
                st.rerun()
        
        with col3:
            if st.button("❌ Cancel", use_container_width=True):
                process_user_input("cancel")
                st.rerun()
    
    if state.get("last_question") == "edit_field_selection":
        st.sidebar.markdown("**Edit Fields:**")
        fields = ["priority", "category", "name", "email", "description"]
        for field in fields:
            if st.sidebar.button(f"Edit {field.title()}", key=f"edit_{field}", use_container_width=True):
                process_user_input(field)
                st.rerun()


def render_session_info():
    """Render session information."""
    with st.sidebar.expander("ℹ️ Session Info"):
        st.markdown(f"**Session ID:** `{st.session_state.session_id[:20]}...`")
        st.markdown(f"**Messages:** {len(st.session_state.chat_history)}")
        st.markdown(f"**Mode:** {'Ticket' if st.session_state.state.get('ticket_filing_requested') else 'Conversation'}")
        
        if st.button("🔍 View State", use_container_width=True):
            st.json(st.session_state.state)


def render_suggestions():
    """Render contextual suggestions."""
    state = st.session_state.state
    
    # Only show suggestions when appropriate
    if len(st.session_state.chat_history) > 0:
        return
    
    st.markdown("### 💡 How can I help you today?")
    
    col1, col2, col3 = st.columns(3)
    
    suggestions = [
        ("🔧 Technical Issue", "My laptop is running very slow"),
        ("🔑 Password Help", "I need to reset my password"),
        ("📝 Create Ticket", "I need to create a support ticket"),
        ("📧 Email Problem", "I can't access my email"),
        ("🌐 Network Issue", "WiFi keeps disconnecting"),
        ("💻 Software Help", "Application keeps crashing"),
    ]
    
    for i, (label, query) in enumerate(suggestions):
        col = [col1, col2, col3][i % 3]
        with col:
            if st.button(label, key=f"suggest_{i}", use_container_width=True):
                process_user_input(query)
                st.rerun()


# =============================================================================
# MAIN APPLICATION
# =============================================================================

def main():
    """Main application entry point."""
    # Inject custom CSS
    inject_custom_css()
    
    # Initialize session state
    initialize_session_state()
    
    # Render header
    render_header()
    
    # Render status bar
    render_status_bar()
    
    st.markdown("---")
    
    # Main layout
    main_col, sidebar_spacer = st.columns([3, 0.01])
    
    with main_col:
        # Welcome section for new conversations
        if not st.session_state.chat_history:
            render_welcome_hero()
            render_feature_cards()
            st.markdown("---")
            render_suggestions()
        else:
            # Chat messages
            render_chat_messages()
        
        # Chat input
        st.markdown("---")
        
        # Use chat_input for better UX
        user_input = st.chat_input(
            placeholder="Type your message here...",
            key="chat_input"
        )
        
        if user_input:
            process_user_input(user_input)
            st.rerun()
    
    # Sidebar content
    with st.sidebar:
        st.markdown("## 🎫 IT Support")
        st.markdown("---")
        
        # Help section at the top
        render_help_section()
        
        # Form progress (only show when in ticket mode)
        if st.session_state.state.get("ticket_filing_requested") or st.session_state.state.get("form_values"):
            render_form_progress()
            render_ticket_preview_card()
        
        # Quick actions
        render_quick_actions()
        
        # Submitted tickets
        render_submitted_tickets()
        
        # Session info
        render_session_info()
        
        # Footer
        st.markdown("---")
        st.markdown("""
        <div style="text-align: center; color: #9ca3af; font-size: 0.8rem;">
            Powered by LangGraph AI<br/>
            © 2024 IT Support System
        </div>
        """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
