# Sidebar UI components
import streamlit as st
from typing import Callable, List, Dict

class Sidebar:
    # Renders sidebar with model selection and chat list
    def __init__(self): pass
    
    # Render model selector dropdown
    def render_model_selector(self, models: List[Dict]) -> str:
        model_options = {model["id"]: model["name"] for model in models}
        
        # Get current selection from session state or default to first model
        current_selection = st.session_state.get("selected_model_id")
        if not current_selection and models:
            current_selection = models[0]["id"]
        
        selected_model_id = st.selectbox(
            "Select Model",
            options=list(model_options.keys()),
            format_func=lambda x: model_options[x],
            index=list(model_options.keys()).index(current_selection) if current_selection in model_options else 0,
            key="sidebar_model_selector"
        )
        
        return selected_model_id
    
    # Render chat list with load more
    def render_chat_list(self, chats: List[Dict], has_more: bool,
                        on_select_chat: Callable, on_delete_chat: Callable,
                        on_load_more: Callable):
        for chat in chats:
            col1, col2 = st.columns([4, 1])
            with col1:
                if st.button(chat["title"], key=f"chat_{chat['id']}"):
                    on_select_chat(chat["id"])
            with col2:
                if st.button("🗑️", key=f"delete_{chat['id']}"):
                    # FIX: Pass chat_id directly (already correct format from backend)
                    on_delete_chat(chat["id"])
        
        if has_more:
            if st.button("Load More"):
                on_load_more()
    
    # Render new chat button
    def render_new_chat_button(self, on_new_chat: Callable): 
        if st.button("New Chat"):
            on_new_chat()