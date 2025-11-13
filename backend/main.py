# FastAPI application and routes
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Dict, Optional
from datetime import datetime
from pathlib import Path
import uuid

from config import config
from bedrock_service import BedrockService
from chat_repository import ChatRepository
from models import Chat, Message

# Request/Response models
class ChatCreateRequest(BaseModel):
    model_id: str

class MessageRequest(BaseModel):
    content: str

class MessageResponse(BaseModel):
    id: str
    content: str
    role: str
    timestamp: str

class ChatResponse(BaseModel):
    id: str
    model_id: str
    title: str
    created_at: str
    updated_at: str
    messages: List[MessageResponse]

class ChatListItem(BaseModel):
    id: str
    model_id: str
    title: str
    created_at: str
    updated_at: str

class ModelResponse(BaseModel):
    id: str
    name: str

# Main application
app = FastAPI()
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Initialize services
bedrock_service = BedrockService()
storage_path = Path(config.get_storage_path())
chat_repository = ChatRepository(storage_path)

# Configure CORS
def setup_cors():
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

setup_cors()

# Health check
@app.get("/health")
def health_check():
    return {"status": "healthy"}

# Get available models from AWS Bedrock
@app.get("/models")
def get_models():
    try:
        bedrock_models = bedrock_service.get_available_models()
        # Transform to simple format
        models = [
            {
                "id": model.get("modelId", ""),
                "name": model.get("modelName", model.get("modelId", "Unknown Model"))
            }
            for model in bedrock_models
        ]
        return models
    except Exception as e:
        # Fallback to sample models if Bedrock fails
        return [
            {"id": "anthropic.claude-3-5-sonnet-20241022-v2:0", "name": "Claude 3.5 Sonnet"},
            {"id": "anthropic.claude-3-haiku-20240307-v1:0", "name": "Claude 3 Haiku"},
            {"id": "meta.llama3-70b-instruct-v1:0", "name": "Llama 3 70B"},
        ]

# Create new chat
@app.post("/chats")
def create_chat(request: ChatCreateRequest):
    # Generate unique chat_id
    chat_id = f"{request.model_id.replace(':', '_').replace('.', '_')}_{uuid.uuid4().hex[:8]}"
    
    chat = Chat(model_id=request.model_id, chat_id=chat_id)
    if not chat_repository.save_chat(chat):
        raise HTTPException(status_code=500, detail="Failed to save chat")
    
    now = datetime.now().isoformat()
    return ChatResponse(
        id=chat.chat_id,  # Return actual chat_id
        model_id=chat.model_id,
        title="New Chat",
        created_at=now,
        updated_at=now,
        messages=[]
    )

# Get chat details
@app.get("/chats/{chat_id}")
def get_chat(chat_id: str):
    chat = chat_repository.get_chat(chat_id)
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    
    messages = [
        MessageResponse(
            id=str(idx),
            content=msg.content,
            role=msg.role,
            timestamp=msg.timestamp.isoformat()
        ) for idx, msg in enumerate(chat.messages)
    ]
    
    title = "New Chat"
    for msg in chat.messages:
        if msg.role == "user":
            title = msg.content[:50] + ("..." if len(msg.content) > 50 else "")
            break
    
    created_at = chat.messages[0].timestamp.isoformat() if chat.messages else datetime.now().isoformat()
    updated_at = chat.messages[-1].timestamp.isoformat() if chat.messages else datetime.now().isoformat()
    
    return ChatResponse(
        id=chat.chat_id,  # FIX: Use chat_id
        model_id=chat.model_id,
        title=title,
        created_at=created_at,
        updated_at=updated_at,
        messages=messages
    )

# Get latest chats
@app.get("/chats")
def get_chats(limit: int = 3, offset: int = 0):
    if offset == 0:
        chats = chat_repository.get_latest_chats(limit=limit)
    else:
        chats = chat_repository.get_more_chats(offset=offset, limit=limit)
    
    result = []
    for chat in chats:
        title = "New Chat"
        for msg in chat.messages:
            if msg.role == "user":
                title = msg.content[:50] + ("..." if len(msg.content) > 50 else "")
                break
        
        created_at = chat.messages[0].timestamp.isoformat() if chat.messages else datetime.now().isoformat()
        updated_at = chat.messages[-1].timestamp.isoformat() if chat.messages else datetime.now().isoformat()
        
        result.append(
            ChatListItem(
                id=chat.chat_id,  # FIX: Use chat_id
                model_id=chat.model_id,
                title=title,
                created_at=created_at,
                updated_at=updated_at
            )
        )
    
    return result

# Send message and get AI response
@app.post("/chats/{chat_id}/messages")
def send_message(chat_id: str, request: MessageRequest):
    chat = chat_repository.get_chat(chat_id)
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    
    user_message = Message(role="user", content=request.content)
    chat.add_message(user_message)
    chat_repository.save_chat(chat)
    
    # FIX: Iterate through messages properly
    bedrock_messages = [
        {"role": msg.role, "content": msg.content}
        for msg in chat.messages[-10:]
    ]
    
    def stream_response():
        full_response = ""
        buffer = []
        buffer_size = 100
        try:
            for text_chunk, metadata in bedrock_service.generate_response(
                model_id=chat.model_id,
                messages=bedrock_messages
            ):
                full_response += text_chunk
                buffer.append(text_chunk)
                if len(buffer) >= buffer_size:
                    yield f"data: {''.join(buffer)}\n\n"
                    buffer.clear()
            if buffer:
                yield f"data: {''.join(buffer)}\n\n"
            
            assistant_message = Message(role="assistant", content=full_response)
            chat.add_message(assistant_message)
            chat_repository.save_chat(chat)
        except Exception as e:
            yield f"data: Error: {str(e)}\n\n"
    
    return StreamingResponse(
        stream_response(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"}
    )

# Delete chat
@app.delete("/chats/{chat_id}")
def delete_chat(chat_id: str):
    if not chat_repository.delete_chat(chat_id):
        raise HTTPException(status_code=404, detail="Chat not found")
    return {"status": "success"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=config.get_api_host(),
        port=config.get_api_port(),
        reload=True
    )