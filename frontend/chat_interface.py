# Chat interface UI components
import streamlit as st
from typing import Callable, List, Dict, Generator
from functools import lru_cache

class ChatInterface:
    # Renders chat messages and input
    def __init__(self): pass

    @staticmethod
    @lru_cache(maxsize=100)
    def _format_message(content: str, role: str) -> tuple:
        """Cache formatted messages to avoid repeated processing"""
        return (content, role)
    
    # Render chat messages
    def render_messages(self, messages: List[Dict]):
        # Use st.empty() for container to minimize re-renders
        message_container = st.container()
        
        with message_container:
            for message in messages:
                # Use cached formatting
                content, role = self._format_message(
                    message["content"], 
                    message["role"]
                )
                
                with st.chat_message(role):
                    st.write(content)
    
    # Render chat input
    def render_chat_input(self, on_send_message: Callable):
        # Use form to prevent premature re-runs
        with st.form("chat_form", clear_on_submit=True):
            prompt = st.text_input("Type your message...", key="chat_input")
            submitted = st.form_submit_button("Send")
            
            if submitted and prompt:
                # Display user message immediately
                with st.chat_message("user"):
                    st.write(prompt)
                # Stream AI response
                on_send_message(prompt)
    
    # Render model switcher in chat
    def render_model_switcher(self, models: List[Dict], current_model: str, 
                             on_model_change: Callable): 
        model_options = {model["id"]: model["name"] for model in models}
        selected = st.selectbox(
            "Model:", 
            options=list(model_options.keys()),
            format_func=lambda x: model_options[x],
            index=list(model_options.keys()).index(current_model) if current_model in model_options else 0,
            key="chat_model_selector"
        )
        if selected != current_model:
            on_model_change(selected)
    
    # Display streaming response
    def display_streaming_response(self, stream: Generator): 
        pass