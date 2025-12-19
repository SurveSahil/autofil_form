"""
Advanced Streamlit UI Components

Provides enhanced UI components for the IT Support chatbot:
- Animated typing indicators
- Rich message formatting
- Interactive ticket cards
- Analytics dashboard
"""

import streamlit as st
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import re


def format_bot_message(content: str) -> str:
    """
    Format bot message content for better display.
    Handles markdown, lists, and special formatting.
    """
    if not content:
        return ""
    
    # Clean up the content
    content = content.strip()
    
    # Convert bullet points to proper markdown
    content = re.sub(r'^[•●○]\s*', '- ', content, flags=re.MULTILINE)
    
    # Ensure proper spacing for lists
    content = re.sub(r'(\d+\.)\s+', r'\1 ', content)
    
    return content


def render_priority_badge(priority: str) -> str:
    """Render a styled priority badge."""
    colors = {
        'low': ('#dbeafe', '#1e40af', '🟢'),
        'medium': ('#fef3c7', '#92400e', '🟡'),
        'high': ('#fee2e2', '#991b1b', '🟠'),
        'critical': ('#7f1d1d', '#ffffff', '🔴'),
    }
    
    bg, text, icon = colors.get(priority.lower(), ('#f3f4f6', '#374151', '⚪'))
    
    return f"""
    <span style="
        background: {bg};
        color: {text};
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 500;
    ">{icon} {priority.title()}</span>
    """


def render_category_badge(category: str) -> str:
    """Render a styled category badge."""
    icons = {
        'hardware': '💻',
        'software': '📦',
        'network': '🌐',
        'account': '👤',
        'email': '📧',
        'other': '📋',
    }
    
    icon = icons.get(category.lower(), '📋')
    
    return f"""
    <span style="
        background: #e0e7ff;
        color: #3730a3;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 500;
    ">{icon} {category.title()}</span>
    """


def render_ticket_card(ticket_data: Dict[str, Any], compact: bool = False) -> None:
    """Render a beautiful ticket card."""
    
    def get_val(key: str) -> str:
        val = ticket_data.get(key)
        if isinstance(val, dict):
            return val.get("value", "N/A")
        return val or "N/A"
    
    ticket_id = ticket_data.get("ticket_id", "TKT-DRAFT")
    created_at = ticket_data.get("created_at", datetime.now().strftime("%Y-%m-%d %H:%M"))
    
    if compact:
        st.markdown(f"""
        <div style="
            background: white;
            border: 1px solid #e5e7eb;
            border-radius: 8px;
            padding: 12px;
            margin: 8px 0;
        ">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <strong style="color: #4f46e5;">🎫 {ticket_id}</strong>
                <span style="font-size: 0.8rem; color: #9ca3af;">{created_at}</span>
            </div>
            <div style="margin-top: 8px; color: #374151;">
                {get_val('description')[:50]}...
            </div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div style="
            background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
            border: 2px solid #e2e8f0;
            border-radius: 16px;
            padding: 24px;
            margin: 16px 0;
            box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
        ">
            <div style="
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 12px 20px;
                border-radius: 10px;
                margin-bottom: 20px;
                display: flex;
                justify-content: space-between;
                align-items: center;
            ">
                <span style="font-size: 1.2rem; font-weight: 600;">🎫 {ticket_id}</span>
                <span style="font-size: 0.9rem; opacity: 0.9;">📅 {created_at}</span>
            </div>
            
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 16px;">
                <div>
                    <div style="color: #6b7280; font-size: 0.85rem; margin-bottom: 4px;">👤 Name</div>
                    <div style="color: #1f2937; font-weight: 500;">{get_val('name')}</div>
                </div>
                <div>
                    <div style="color: #6b7280; font-size: 0.85rem; margin-bottom: 4px;">📧 Email</div>
                    <div style="color: #1f2937; font-weight: 500;">{get_val('email')}</div>
                </div>
            </div>
            
            <div style="display: flex; gap: 12px; margin-bottom: 16px;">
                {render_category_badge(get_val('category'))}
                {render_priority_badge(get_val('priority'))}
            </div>
            
            <div style="
                background: white;
                border: 1px solid #e5e7eb;
                border-radius: 8px;
                padding: 12px;
            ">
                <div style="color: #6b7280; font-size: 0.85rem; margin-bottom: 8px;">📝 Description</div>
                <div style="color: #374151; line-height: 1.6;">{get_val('description')}</div>
            </div>
        </div>
        """, unsafe_allow_html=True)


def render_metrics_row(state: Dict[str, Any], chat_history: List[Dict]) -> None:
    """Render a row of metrics."""
    col1, col2, col3, col4 = st.columns(4)
    
    form_values = state.get("form_values", {})
    filled_fields = sum(1 for v in form_values.values() if v)
    total_required = 5
    
    with col1:
        st.metric(
            label="💬 Messages",
            value=len(chat_history),
            delta=None
        )
    
    with col2:
        st.metric(
            label="📋 Fields Filled",
            value=f"{filled_fields}/{total_required}",
            delta=f"{int(filled_fields/total_required*100)}%"
        )
    
    with col3:
        agent = state.get("current_agent", "chatbot")
        st.metric(
            label="🤖 Agent",
            value=agent.title()
        )
    
    with col4:
        mode = "Ticket" if state.get("ticket_filing_requested") else "Chat"
        st.metric(
            label="📍 Mode",
            value=mode
        )


def render_welcome_hero() -> None:
    """Render a beautiful welcome hero section."""
    st.markdown("""
    <div style="
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 20px;
        padding: 40px;
        text-align: center;
        color: white;
        margin-bottom: 30px;
        box-shadow: 0 10px 40px rgba(102, 126, 234, 0.3);
    ">
        <div style="font-size: 4rem; margin-bottom: 16px;">🎫</div>
        <h1 style="margin: 0 0 12px 0; font-size: 2.5rem;">IT Support Assistant</h1>
        <p style="margin: 0; font-size: 1.1rem; opacity: 0.9;">
            Powered by LangGraph AI • Available 24/7
        </p>
    </div>
    """, unsafe_allow_html=True)


def render_feature_cards() -> None:
    """Render feature highlight cards."""
    col1, col2, col3 = st.columns(3)
    
    features = [
        ("🔧", "Technical Support", "Get help with hardware, software, and network issues"),
        ("📝", "Smart Ticketing", "Auto-fill tickets from our conversation"),
        ("📚", "Knowledge Base", "Instant answers from our IT documentation"),
    ]
    
    for col, (icon, title, desc) in zip([col1, col2, col3], features):
        with col:
            st.markdown(f"""
            <div style="
                background: white;
                border: 2px solid #e5e7eb;
                border-radius: 16px;
                padding: 24px;
                text-align: center;
                height: 180px;
                transition: all 0.3s;
            ">
                <div style="font-size: 2.5rem; margin-bottom: 12px;">{icon}</div>
                <h3 style="margin: 0 0 8px 0; color: #1f2937;">{title}</h3>
                <p style="margin: 0; color: #6b7280; font-size: 0.9rem;">{desc}</p>
            </div>
            """, unsafe_allow_html=True)


def render_conversation_stats(chat_history: List[Dict]) -> Dict[str, Any]:
    """Calculate and return conversation statistics."""
    if not chat_history:
        return {}
    
    user_messages = [m for m in chat_history if m["role"] == "user"]
    bot_messages = [m for m in chat_history if m["role"] == "assistant"]
    
    # Calculate average response length
    avg_bot_length = sum(len(m["content"]) for m in bot_messages) / len(bot_messages) if bot_messages else 0
    
    return {
        "total_messages": len(chat_history),
        "user_messages": len(user_messages),
        "bot_messages": len(bot_messages),
        "avg_response_length": int(avg_bot_length),
    }


def render_help_section() -> None:
    """Render a collapsible help section."""
    with st.expander("❓ Help & Tips"):
        st.markdown("""
        ### 🚀 Getting Started
        
        **Chat Mode:**
        - Ask questions about IT issues
        - Get troubleshooting help from our knowledge base
        - Say "I need a ticket" to start creating one
        
        **Ticket Mode:**
        - Answer the questions to fill out your ticket
        - Say "edit" from the preview to make changes
        - Say "submit" to create your ticket
        
        ### ⚡ Quick Commands
        
        | Command | Action |
        |---------|--------|
        | `create ticket` | Start a new support ticket |
        | `edit` | Modify ticket fields (from preview) |
        | `submit` | Submit your ticket |
        | `cancel` | Cancel current ticket |
        
        ### 💡 Tips
        
        - Be specific about your issue for better KB results
        - You can change any field before submitting
        - All required fields must be filled to submit
        """)


def render_loading_indicator() -> None:
    """Render an animated loading indicator."""
    st.markdown("""
    <div style="
        display: flex;
        align-items: center;
        gap: 8px;
        padding: 12px;
        color: #6b7280;
    ">
        <div style="
            display: flex;
            gap: 4px;
        ">
            <div style="
                width: 8px;
                height: 8px;
                background: #667eea;
                border-radius: 50%;
                animation: bounce 1.4s infinite ease-in-out;
                animation-delay: 0s;
            "></div>
            <div style="
                width: 8px;
                height: 8px;
                background: #667eea;
                border-radius: 50%;
                animation: bounce 1.4s infinite ease-in-out;
                animation-delay: 0.2s;
            "></div>
            <div style="
                width: 8px;
                height: 8px;
                background: #667eea;
                border-radius: 50%;
                animation: bounce 1.4s infinite ease-in-out;
                animation-delay: 0.4s;
            "></div>
        </div>
        <span>AI is thinking...</span>
    </div>
    
    <style>
    @keyframes bounce {
        0%, 80%, 100% { transform: translateY(0); }
        40% { transform: translateY(-10px); }
    }
    </style>
    """, unsafe_allow_html=True)
