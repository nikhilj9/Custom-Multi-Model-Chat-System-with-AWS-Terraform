import json
import logging
import os
from pathlib import Path
from typing import List, Optional
from models import Chat

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ChatRepository:
    # Handles persistence of chat data
    def __init__(self, storage_path: Path):
        self.storage_path = storage_path
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self._file_cache = {}
    
    # Save chat to file
    def save_chat(self, chat) -> bool:
        try:
            chat_file = self.storage_path / f"{chat.chat_id}.json"
            temp_file = chat_file.with_suffix('.tmp')

            # Write to temporary file first
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(chat.to_dict(), f, ensure_ascii=False, indent=2)

            # Atomic replace (works on Unix and Windows)
            os.replace(temp_file, chat_file)

            self._file_cache[chat.chat_id] = chat_file
            return True
        except Exception as e:
            logger.error(f"Failed to save chat {chat.chat_id}: {str(e)}", exc_info=True)
            # Clean up temporary file if it exists
            if 'temp_file' in locals() and temp_file.exists():
                try:
                    temp_file.unlink()
                except:
                    pass
            return False
        
    def _get_chat_path(self, chat_id: str) -> Path:
        if chat_id not in self._file_cache:
            self._file_cache[chat_id] = self.storage_path / f"{chat_id}.json"
        return self._file_cache[chat_id]
    
    # Load chat by ID
    def get_chat(self, chat_id: str) -> Optional[Chat]:
        try:
            chat_file = self._get_chat_path(chat_id)
            if not chat_file.exists():
                return None
            with open(chat_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return Chat.from_dict(data)
        except Exception:
            return None
    
    # Get latest 3 chats
    def get_latest_chats(self, limit: int = 3) -> List[Chat]:
        return self.get_more_chats(0, limit)
    
    # Load more chats with offset
    def get_more_chats(self, offset: int, limit: int = 3) -> List[Chat]:
        try:
            chat_files = []
            with os.scandir(self.storage_path) as entries:
                for entry in entries:
                    if entry.name.endswith('.json'):
                        chat_files.append(entry.path)
            chat_files.sort(key=lambda f: os.path.getmtime(f), reverse=True)
            
            selected_files = chat_files[offset:offset + limit]
            chats = []
            for file_path in selected_files:  # ← Fix: was unpacking into two variables
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    chats.append(Chat.from_dict(data))
                except Exception:
                    continue
            return chats
        except Exception:
            return []
    
    # Delete chat
    def delete_chat(self, chat_id: str) -> bool:
        try:
            chat_file = self.storage_path / f"{chat_id}.json"
            if not chat_file.exists():
                return False
            
            # Remove the file
            chat_file.unlink()
            
            # Clean up associated resources (if any)
            # For now, this is just the JSON file, but could be extended
            # Examples of associated resources: media files, indexes, etc.
            # Add cleanup logic here if needed in the future
            
            return True
        except Exception:
            return False