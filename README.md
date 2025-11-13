# Custom Multi-Model Chat Application

FastAPI backend with Streamlit frontend for streaming conversations across AWS Bedrock models (Claude, Llama, Mistral, Nova).

## Features

- Multiple AWS Bedrock model support with streaming responses
- Real-time chat interface with message history
- Persistent JSON-based chat storage
- Model selection and dynamic switching
- Full chat management (create, load, delete, paginate)
- RESTful API with CORS enabled
- Response compression and connection pooling
- 5-minute model cache with TTL

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Backend API | FastAPI, Uvicorn |
| Cloud Integration | AWS Bedrock, Boto3 |
| Frontend | Streamlit |
| HTTP Client | HTTPX |
| Storage | JSON files |
| Python | 3.12+ |

## Prerequisites

- Python 3.12 or higher
- AWS Account with Bedrock API access

## Installation

### 1. Clone and Setup
```bash
git clone <repository-url>
cd multi-model-chat-app
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure Environment

Create `.env` file in project root:
```env
AWS_REGION=us-east-1
AWS_ACCESS_KEY=your_access_key_here
AWS_SECRET_KEY=your_secret_key_here
STORAGE_PATH=./data/chats
API_HOST=localhost
API_PORT=8000
```

### 4. Run Backend
```bash
cd backend
python main.py
```

Backend starts at `http://localhost:8000`

### 5. Run Frontend (New Terminal)
```bash
cd frontend
streamlit run app.py
```

Frontend starts at `http://localhost:8501`

## Usage

1. **Select Model**: Choose from dropdown in sidebar
2. **Create Chat**: Click "New Chat" button
3. **Send Message**: Type message and click Send
4. **View History**: Browse chats in sidebar
5. **Delete Chat**: Click trash icon next to chat
6. **Load More**: Paginate through older chats

## Project Structure
```
Custom-multi-model-chat-app/
├── backend/
│   ├── main.py                 # FastAPI app, routes
│   ├── bedrock_service.py      # AWS Bedrock API wrapper
│   ├── chat_repository.py      # Chat persistence layer
│   ├── models.py               # Data models (Chat, Message)
│   └── config.py               # Environment configuration
├── frontend/
│   ├── app.py                  # Streamlit main application
│   ├── api_client.py           # HTTP client for backend
│   ├── chat_interface.py       # Chat UI components
│   └── sidebar.py              # Sidebar UI components
├── data/
│   └── chats/                  # Stored chat JSON files
├── requirements.txt            # Python dependencies
└── .env                        # Environment variables (create)
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/models` | List available models |
| POST | `/chats` | Create new chat |
| GET | `/chats` | Get chat history (limit, offset) |
| GET | `/chats/{chat_id}` | Get chat details |
| POST | `/chats/{chat_id}/messages` | Send message (Server-Sent Events) |
| DELETE | `/chats/{chat_id}` | Delete chat |

## Key Components

### Backend

**BedrockService**: Manages AWS Bedrock interactions with model caching (5-min TTL)
- `get_available_models()` - Fetch active text generation models
- `generate_response()` - Stream responses with model ID validation
- `test_connection()` - Verify AWS credentials

**ChatRepository**: File-based persistence with atomic operations
- `save_chat()` - Write to temporary file then atomic rename
- `get_chat()` - Load chat by ID
- `get_latest_chats()` - Paginated chat retrieval
- `delete_chat()` - Remove chat files

**Models**: Dataclasses for Chat and Message
- Automatic UUID generation
- ISO timestamp handling
- Dict serialization/deserialization

### Frontend

**AppState**: Centralized session management
- Model loading with retry logic
- Chat creation and selection
- Message streaming with UI updates

**ChatInterface**: Message rendering and input form
- Chat message display with role differentiation
- Server-sent event stream parsing
- Form-based input to prevent premature re-runs

**Sidebar**: Navigation and chat list
- Model selector dropdown
- New chat button
- Paginated chat history with delete
- Load more functionality

## Error Handling

- Backend fallback models if Bedrock fails
- Retry logic (max 3 attempts) for API calls
- Atomic file operations for data integrity
- Temporary file cleanup on failure
- Connection timeout management (30s default)

## Deployment

### Environment Variables (Production)

Use AWS IAM roles instead of hardcoded credentials:
```env
AWS_REGION=us-east-1
STORAGE_PATH=/persistent/chats
API_HOST=0.0.0.0
API_PORT=8000
```

## Dependencies
```
fastapi>=0.109.0
uvicorn[standard]>=0.27.0
boto3>=1.34.0
streamlit>=1.31.0
httpx>=0.26.0
pydantic>=2.7.0
python-dotenv>=1.0.0
```

## Known Limitations

- Single-user application (no authentication)
- JSON storage not ideal for large-scale deployments
- Chat title auto-generated from first user message
- No message editing or deletion
- No rate limiting

## Future Enhancements

- Database integration (PostgreSQL/SQLite)
- Message search and filtering
- Export conversations (PDF/Markdown)
- Custom system prompts
- Upload to S3

## Troubleshooting

**Backend fails to start**: Verify AWS credentials and region in `.env`

**Frontend can't reach backend**: Ensure backend running on `http://localhost:8000`

**Bedrock API errors**: Check AWS account has Bedrock access in specified region

**Chat history not persisting**: Verify `STORAGE_PATH` directory exists and is writable

## License

MIT License