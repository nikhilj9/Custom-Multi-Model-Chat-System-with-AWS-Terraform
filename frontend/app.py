# Main Streamlit application
import streamlit as st
from typing import List, Dict
from api_client import APIClient
from chat_interface import ChatInterface
from sidebar import Sidebar

import httpx
import time

@st.cache_data(ttl=300, show_spinner="Loading models...")
def get_models_cached(_api_client: APIClient, max_retries=3) -> List[Dict]:
    for attempt in range(max_retries):
        try:
            return _api_client.get_models(timeout=10)  # Add timeout parameter
        except httpx.RequestError as e:
            if attempt == max_retries - 1:
                raise
            time.sleep(1)  # Wait before retrying
    return []

@st.cache_data(ttl=60, show_spinner="Loading chats...")
def get_chats_cached(_api_client: APIClient, limit: int, offset: int, max_retries=3) -> List[Dict]:
    for attempt in range(max_retries):
        try:
            return _api_client.get_chats(limit=limit, offset=offset, timeout=10)
        except httpx.RequestError as e:
            if attempt == max_retries - 1:
                raise
            time.sleep(1)
    return []

class AppState:
    def __init__(self):
        self.api_client = APIClient("http://localhost:8000")  # Remove timeout parameter
        self.chat_interface = ChatInterface()
        self.sidebar = Sidebar()
    
    # Initialize session state
    def init_state(self):
        if "current_chat_id" not in st.session_state:
            st.session_state.current_chat_id = None
        if "selected_model_id" not in st.session_state:
            st.session_state.selected_model_id = None
        if "models" not in st.session_state:
            st.session_state.models = []
        if "chats" not in st.session_state:
            st.session_state.chats = []
        if "chat_offset" not in st.session_state:
            st.session_state.chat_offset = 0
        if "chat_limit" not in st.session_state:
            st.session_state.chat_limit = 3
        if "current_chat" not in st.session_state:
            st.session_state.current_chat = None
    
    # Load models from backend
    def load_models(self):
        try:
            with st.spinner("Loading models..."):
                st.session_state.models = get_models_cached(self.api_client)
                if st.session_state.models and st.session_state.selected_model_id is None:
                    st.session_state.selected_model_id = st.session_state.models[0]["id"]
        except Exception as e:
            st.error(f"Failed to load models: {str(e)}")
            if "models" not in st.session_state:
                st.session_state.models = []
            
            # FIX: Use callback pattern instead of recursion
            if st.button("Retry loading models", key="retry_models_btn"):
                get_models_cached.clear()  # Clear cache
                st.rerun()
    
    # Load latest chats
    def load_chats(self):
        try:
            with st.spinner("Loading chats..."):
                st.session_state.chats = get_chats_cached(
                    self.api_client,
                    st.session_state.chat_limit,
                    0
                )
                st.session_state.chat_offset = 0
        except Exception as e:
            st.error(f"Failed to load chats: {str(e)}")
            st.session_state.chats = []
            if st.button("Retry loading chats"):
                self.load_chats()
    
    # Load more chats
    def load_more_chats(self):
        try:
            st.session_state.chat_offset += st.session_state.chat_limit
            more_chats = get_chats_cached(
                self.api_client,
                st.session_state.chat_limit,
                st.session_state.chat_offset
            )
            if more_chats:
                st.session_state.chats.extend(more_chats)
                return True
            return False
        except Exception as e:
            st.error(f"Failed to load more chats: {str(e)}")
            return False
    
    # Create new chat
    def create_chat(self):
        if not st.session_state.selected_model_id:
            st.error("Please select a model first")
            return None
        try:
            chat = self.api_client.create_chat(st.session_state.selected_model_id)
            st.session_state.current_chat_id = chat["id"]
            st.session_state.current_chat = chat
            # Refresh chats list
            self.load_chats()
            st.rerun()
        except Exception as e:
            st.error(f"Failed to create chat: {str(e)}")
            return None
    
    # Send message
    def send_message(self, content: str):
        if not st.session_state.current_chat_id:
            st.error("No chat selected")
            return
        
        try:
            with st.chat_message("assistant"):
                message_placeholder = st.empty()
                full_message = ""
                
                for chunk in self.api_client.send_message(
                    st.session_state.current_chat_id,
                    content
                ):
                    full_message += chunk
                    message_placeholder.write(full_message)
                
                # Refresh chat after streaming completes
                self.select_chat(st.session_state.current_chat_id)
        except Exception as e:
            st.error(f"Failed to send message: {str(e)}")
    
    # Select chat
    def select_chat(self, chat_id: str):
        try:
            chat = self.api_client.get_chat(chat_id)
            st.session_state.current_chat_id = chat_id
            st.session_state.current_chat = chat
            st.session_state.selected_model_id = chat["model_id"]
            st.rerun()
        except Exception as e:
            st.error(f"Failed to load chat: {str(e)}")
            return None
    
    # Delete chat
    def delete_chat(self, chat_id: str):
        try:
            self.api_client.delete_chat(chat_id)
            if st.session_state.current_chat_id == chat_id:
                st.session_state.current_chat_id = None
                st.session_state.current_chat = None
            self.load_chats()
            st.rerun()
        except Exception as e:
            st.error(f"Failed to delete chat: {str(e)}")
            return False

# Main application
def main():
    st.set_page_config(page_title="Chat App", layout="wide")
    
    # Initialize app state
    app_state = AppState()
    app_state.init_state()
    
    # Load initial data
    if not st.session_state.models:
        app_state.load_models()
    if not st.session_state.chats:
        app_state.load_chats()
    
    # Sidebar
    with st.sidebar:
        st.title("Chat History")
        
        # Model selection using sidebar component
        st.session_state.selected_model_id = app_state.sidebar.render_model_selector(
            st.session_state.models
        )
        
        # New chat button using sidebar component
        app_state.sidebar.render_new_chat_button(
            on_new_chat=app_state.create_chat
        )
        
        st.divider()
        
        # Chat list using sidebar component
        has_more = len(st.session_state.chats) >= st.session_state.chat_limit
        app_state.sidebar.render_chat_list(
            chats=st.session_state.chats,
            has_more=has_more,
            on_select_chat=app_state.select_chat,
            on_delete_chat=app_state.delete_chat,
            on_load_more=app_state.load_more_chats
        )
    
    # Main chat area
    if st.session_state.current_chat:
        chat = st.session_state.current_chat
        st.title(chat["title"])
        
        # Display messages using chat interface component
        app_state.chat_interface.render_messages(chat["messages"])
        
        # Chat input using chat interface component
        app_state.chat_interface.render_chat_input(
            on_send_message=app_state.send_message
        )
    else:
        st.title("Welcome to Chat App")
        st.write("Select a chat from the sidebar or create a new one to get started.")

if __name__ == "__main__":
    main()