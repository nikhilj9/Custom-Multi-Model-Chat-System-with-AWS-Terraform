# HTTP client for backend communication
import httpx
from typing import List, Dict, Generator
import json

class APIClient:
    # Handles HTTP requests to backend
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip('/')
        self.client = httpx.Client(
            timeout=30.0,
            limits=httpx.Limits(max_keepalive_connections=5, max_connections=10)
        )
    
    # Check backend connection
    def check_health(self) -> bool:
        try:
            response = self.client.get(f"{self.base_url}/health")
            response.raise_for_status()
            return response.json().get("status") == "healthy"
        except:
            return False
    
    # Get available models
    def get_models(self, timeout=None):
        try:
            response = self.client.get(
                f"{self.base_url}/models",
                timeout=timeout
            )
            response.raise_for_status()
            return response.json()
        except httpx.RequestError as e:
            raise Exception(f"API request failed: {str(e)}")

    def get_chats(self, limit, offset, timeout=None):
        try:
            response = self.client.get(
                f"{self.base_url}/chats",
                params={"limit": limit, "offset": offset},
                timeout=timeout
            )
            response.raise_for_status()
            return response.json()
        except httpx.RequestError as e:
            raise Exception(f"API request failed: {str(e)}")
    
    # Create new chat
    def create_chat(self, model_id: str) -> Dict:
        response = self.client.post(
            f"{self.base_url}/chats",
            json={"model_id": model_id}
        )
        response.raise_for_status()
        return response.json()
    
    # Get chat details
    def get_chat(self, chat_id: str) -> Dict:
        response = self.client.get(f"{self.base_url}/chats/{chat_id}")
        response.raise_for_status()
        return response.json()
    
    # Send message (non-streaming based on your server)
    def send_message(self, chat_id: str, content: str) -> Generator[str, None, None]:
        with self.client.stream(
            "POST",
            f"{self.base_url}/chats/{chat_id}/messages",
            json={"content": content},
            timeout=60.0
        ) as response:
            buffer = ""
            for line in response.iter_lines():
                if not line:  # Skip empty lines (keep-alive)
                    continue
                # Decode if bytes (default behavior of iter_lines)
                if isinstance(line, bytes):
                    line = line.decode('utf-8')
                    
                # Check for server-sent events format
                if line.startswith("data: "):
                    chunk = line[6:]  # Remove "data: " prefix
                    buffer += chunk

                    # Yield in larger chunks (but try to keep JSON objects intact)
                    if len(buffer) > 50:
                        # Try to find the last complete JSON object
                        try:
                            # This is a simple approach - might need adjustment based on your actual data format
                            last_newline = buffer.rfind('\n')
                            if last_newline > 0:
                                yield buffer[:last_newline]
                                buffer = buffer[last_newline+1:]
                            else:
                                yield buffer
                                buffer = ""
                        except:
                            yield buffer
                            buffer = ""
            # Yield remaining buffer
            if buffer:
                yield buffer
    
    # Delete chat
    def delete_chat(self, chat_id: str) -> bool:
        response = self.client.delete(f"{self.base_url}/chats/{chat_id}")
        response.raise_for_status()
        return True