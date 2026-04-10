# ui/chat_ui.py - Streamlit chatbot interface

"""Streamlit UI for the clinic booking chatbot."""

import streamlit as st
from agents.booking_agent import create_initial_state, process_message
from data.db import init_db


def initialize_session():
    """Initialize session state."""
    if "state" not in st.session_state:
        st.session_state.state = create_initial_state()
    if "initialized" not in st.session_state:
        st.session_state.initialized = False
    if "session_id" not in st.session_state:
        import uuid
        st.session_state.session_id = str(uuid.uuid4())


def display_chat_history():
    """Display the chat history with persistent options and styling."""
    messages = st.session_state.state.get("messages", [])
    for i, message in enumerate(messages):
        # Extract role and content safely from either dict or BaseMessage object
        role = getattr(message, "type", None) or message.get("role")
        content = getattr(message, "content", None) or message.get("content")
        
        # Determine options
        if isinstance(message, dict):
            options = message.get("options", [])
        else:
            options = getattr(message, "options", [])

        if role == "assistant" or role == "ai":
            with st.chat_message("assistant"):
                st.markdown(content)
                
                # Show options if they exist
                if options:
                    # If this is the last message in history, show as clickable buttons
                    if i == len(messages) - 1 and st.session_state.state["stage"] not in ["completed", "cancelled"]:
                        st.markdown("---")
                        # Create columns for buttons
                        cols = st.columns(min(len(options), 3))
                        for idx, option in enumerate(options):
                            col_idx = idx % 3
                            with cols[col_idx]:
                                if st.button(option, key=f"btn_{i}_{idx}", use_container_width=True):
                                    handle_user_input(option)
                    else:
                        # For older messages, show options as pills/text to keep history
                        options_str = "  ".join([f"`{opt}`" for opt in options])
                        st.markdown(f"**Available options:** {options_str}")
        else:
            with st.chat_message("user") if role in ["user", "human"] else st.chat_message("info"):
                st.markdown(content)


def handle_user_input(user_input: str):
    """Handle user input and process through agent."""
    # Process the message
    st.session_state.state = process_message(
        st.session_state.state, 
        user_input, 
        thread_id=st.session_state.session_id
    )
    
    # Rerun to update UI
    st.rerun()


def run_chat_ui():
    """Run the chat UI."""
    # Page config
    st.set_page_config(
        page_title="CarePlus Clinic - Book Appointment",
        page_icon="🏥",
        layout="centered"
    )

    # Custom CSS
    st.markdown("""
        <style>
        [data-testid="stChatMessageUser"] {
            flex-direction: row-reverse;
            text-align: right;
            background-color: #e0f2f1;
            border-radius: 15px 15px 0px 15px;
        }
        [data-testid="stChatMessageAssistant"] {
            background-color: #f5f5f5;
            border-radius: 15px 15px 15px 0px;
        }
        </style>
    """, unsafe_allow_html=True)
    
    # Initialize database
    init_db()
    
    # Initialize session
    initialize_session()
    
    # If a booking was just confirmed, and we haven't shown balloons yet, trigger them
    if st.session_state.state.get("booking_id") and not st.session_state.get("balloons_shown", False):
        st.session_state.show_balloons = True
        st.session_state.balloons_shown = True

    # Sidebar progress
    with st.sidebar:
        st.header("📋 Booking Progress")
        state = st.session_state.state
        
        steps = [
            ("Speciality", state.get("selected_speciality")),
            ("Doctor", state.get("selected_doctor", {}).get("doctor_name") if state.get("selected_doctor") else None),
            ("Date", state.get("selected_date")),
            ("Slot", state.get("selected_slot")),
        ]
        
        for label, value in steps:
            if value:
                st.success(f"**{label}:** {value}")
            else:
                st.info(f"**{label}:** *Pending*")
        
        if st.session_state.state.get("booking_id"):
            st.divider()
            # Only show balloons once
            if st.session_state.get("show_balloons", False):
                st.balloons()
                st.session_state.show_balloons = False
            st.markdown(f"### ✅ Booking Confirmed\n**ID:** `{st.session_state.state['booking_id']}`")
    
    # Header
    st.title("🏥 CarePlus Clinic")
    st.markdown("*Book your doctor appointment easily*")
    st.markdown("---")
    
    # Send initial greeting if not initialized
    if not st.session_state.initialized:
        st.session_state.state = process_message(
            st.session_state.state, 
            "Hi", 
            thread_id=st.session_state.session_id
        )
        st.session_state.initialized = True
        st.rerun()
    
    # Display chat history
    display_chat_history()
    
    # Chat input (only show if not completed)
    if st.session_state.state["stage"] not in ["completed", "cancelled"]:
        if prompt := st.chat_input("Type your message here..."):
            handle_user_input(prompt)
    else:
        # Show restart button after completion
        st.markdown("---")
        if st.button("🔄 Start New Booking", use_container_width=True):
            import uuid
            st.session_state.state = create_initial_state()
            st.session_state.initialized = False
            # Generate a new session_id to ensure a fresh thread in LangGraph
            st.session_state.session_id = str(uuid.uuid4())
            st.session_state.show_balloons = False
            st.session_state.balloons_shown = False
            st.rerun()