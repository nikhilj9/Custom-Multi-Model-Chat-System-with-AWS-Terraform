from dataclasses import dataclass
from typing import List, Optional
from datetime import datetime
import uuid

@dataclass
class Message:
    # Represents a single message in chat
    def __init__(self, role: str, content: str):
        self.id = str(uuid.uuid4())
        self.role = role
        self.content = content
        self.timestamp = datetime.utcnow()
    
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "role": self.role,
            "content": self.content,
            "timestamp": self.timestamp.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: dict):
        msg = cls(data["role"], data["content"])
        msg.id = data.get("id", str(uuid.uuid4()))
        msg.timestamp = datetime.fromisoformat(data["timestamp"])
        return msg

@dataclass
class Chat:
    # Represents a chat conversation
    def __init__(self, model_id: str, chat_id: str):
        self.model_id = model_id
        self.chat_id = chat_id
        self.messages: List[Message] = []
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()
    
    def add_message(self, message: Message):
        self.messages.append(message)
        self.updated_at = datetime.utcnow()
    
    def get_messages(self) -> List[Message]:
        return self.messages.copy()
    
    def to_dict(self) -> dict:
        return {
            "model_id": self.model_id,
            "chat_id": self.chat_id,  # ← Add this line
            "messages": [msg.to_dict() for msg in self.messages],
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }
        
    @classmethod
    def from_dict(cls, data: dict):
        chat_id = data.get("chat_id", str(uuid.uuid4()))  # ← Add this line
        chat = cls(data["model_id"], chat_id)  # ← Pass chat_id
        chat.messages = [Message.from_dict(msg_data) for msg_data in data.get("messages", [])]
        if "created_at" in data:
            chat.created_at = datetime.fromisoformat(data["created_at"])
        if "updated_at" in data:
            chat.updated_at = datetime.fromisoformat(data["updated_at"])
        return chat