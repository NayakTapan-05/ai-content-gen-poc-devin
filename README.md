# Brand DNAi Content Studio

A fully functional open-source AI content generation system with RAG-based chat, image generation, and video generation capabilities. Built with FastAPI backend and Next.js + React + TypeScript frontend, using only open-source tools and free-tier APIs.

## Features

- 🤖 **RAG-Based Chat**: Ask questions about your brand data using ChromaDB vector storage and semantic search
- 🎨 **Image Generation**: Create brand-aligned images using HuggingFace FLUX.1-schnell model with automatic brand context enhancement
- 🎬 **Video Generation**: Transform images into dynamic videos using frame composition technique with brand context integration
- 📚 **Brand Knowledge Management**: Upload and ingest brand documents (CSV, XLSX, PDF, TXT, DOCX) with Excel support
- 🎯 **Prompt Orchestrator**: Automatically enhances generation prompts with brand metadata (tone of voice, target audience, key benefits)
- 📁 **Media Library**: Browse and download all generated content
- 💾 **Local-First**: All data stored locally (SQLite + ChromaDB + filesystem)

## Architecture

```
ai-content-gen-poc-devin/
├── backend/              # FastAPI backend
│   ├── app/             # API endpoints
│   ├── services/        # Business logic (RAG, image gen, video gen, prompt orchestrator)
│   ├── common/          # Shared utilities (storage, metadata, error handling)
│   ├── config/          # Configuration management
│   └── tests/           # Smoke tests
├── frontend/            # Next.js + React + TypeScript UI
│   ├── app/             # Next.js pages (Home, Image, Video, Brand DNAi, Library, Settings)
│   ├── components/      # React components
│   ├── lib/             # API client and utilities
│   └── styles/          # Global styles
├── data/               # Runtime data (NOT in git)
│   ├── chroma/         # Vector database
│   ├── outputs/        # Generated images and videos
│   └── uploaded_files/ # Brand documents
├── models/             # AI models (NOT in git)
├── docker-compose.yml  # Docker setup
├── Makefile           # Convenience commands
└── scripts/            # Utilities and sample data
```

## Prerequisites

- Python 3.12+
- HuggingFace API token (for image generation)

## Quick Start

### Option 1: Using Make (Recommended)

```bash
# Setup everything (creates directories, installs dependencies)
make setup

# Start both backend and frontend in development mode
make dev
```

The backend will be available at http://localhost:8000
The frontend will be available at http://localhost:3000

### Option 2: Using Docker Compose

```bash
# Start both backend and frontend
docker-compose up

# Or run in background
docker-compose up -d
```

### Option 3: Manual Setup

#### Backend Setup

```bash
cd backend

# Create virtual environment
python3.12 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install fastapi uvicorn chromadb sentence-transformers pillow imageio \
    imageio-ffmpeg numpy requests python-dotenv llama-cpp-python \
    sqlalchemy pydantic-settings python-multipart

# Start backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

#### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

### 2. Configure Environment

Create a `.env` file in the root directory with your HuggingFace token:

```bash
# .env file
HF_TOKEN=your_huggingface_token_here
API_HOST=0.0.0.0
API_PORT=8000
DATABASE_URL=sqlite:///./data/metadata.db
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
IMAGE_MODEL=black-forest-labs/FLUX.1-schnell
```

**Note**: If image generation fails with 401 Unauthorized, your HuggingFace token may need to be refreshed. Get a new token from https://huggingface.co/settings/tokens

### 3. Start Backend

```bash
cd backend
source .venv/bin/activate
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

The backend will be available at http://localhost:8000

The frontend will be available at http://localhost:3000

### 5. Load Brand Data

**Important**: Brand data ingestion is a separate admin flow. Do NOT ask users to ingest data during chat or content generation.

#### Option A: Using Sample Data (CSV)
```bash
# Upload sample brands
curl -X POST http://localhost:8000/api/brands/upload \
  -F "file=@scripts/sample_brands.csv"

# Ingest the uploaded file
curl -X POST http://localhost:8000/api/brands/ingest \
  -d "file_path=/home/ubuntu/repos/ai-content-gen-poc/data/uploaded_files/sample_brands.csv"
```

#### Option B: Using Excel Files (Recommended)
```bash
# Copy your brand Excel files to uploaded_files directory
cp /path/to/Dove.xlsx data/uploaded_files/
cp /path/to/Knorr-US.xlsx data/uploaded_files/
cp /path/to/Sunsilk.xlsx data/uploaded_files/

# Ingest each brand
curl -X POST http://localhost:8000/api/brands/ingest \
  -d "file_path=/home/ubuntu/repos/ai-content-gen-poc/data/uploaded_files/Dove.xlsx"

curl -X POST http://localhost:8000/api/brands/ingest \
  -d "file_path=/home/ubuntu/repos/ai-content-gen-poc/data/uploaded_files/Knorr-US.xlsx"

curl -X POST http://localhost:8000/api/brands/ingest \
  -d "file_path=/home/ubuntu/repos/ai-content-gen-poc/data/uploaded_files/Sunsilk.xlsx"

# Verify brands were ingested
curl http://localhost:8000/api/brands | jq '.brands | map(.brand)'
```

#### Option C: Using Frontend
Navigate to "📚 Brand Knowledge" page and:
1. Click "Upload" and select your Excel file
2. Click "Ingest" to process the file
3. View ingested brands in the statistics table

**Excel File Format**: The system automatically infers the brand name from the filename (e.g., "Dove.xlsx" → "Dove"). No specific column structure is required.

## Usage

### Chat with Brand Data

1. Go to "💬 Chat" page
2. Select a brand or "All Brands"
3. Ask questions like:
   - "What is Nike known for?"
   - "What is Apple's target audience?"
   - "Compare Nike and Adidas"

### Generate Images with Brand Context

1. Go to "🎨 Generate" page
2. Click "🖼️ Image Generation" tab
3. **Select a brand** from the dropdown (e.g., "Dove")
4. Enter a prompt: "A beautiful product shot with soft lighting"
5. Click "🎨 Generate Image"
6. The system automatically enhances your prompt with brand context (tone of voice, target audience, key benefits)
7. Download the generated image

**API Example with Brand Context**:
```bash
curl -X POST http://localhost:8000/api/image/generate \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "A beautiful product shot with soft lighting",
    "brand": "Dove"
  }'
```

### Generate Videos with Brand Context

1. Go to "🎨 Generate" page
2. Click "🎬 Video Generation" tab
3. Upload an image or use a previously generated one
4. **Select a brand** from the dropdown (e.g., "Dove")
5. Enter an optional prompt: "Camera zooms out slowly"
6. Click "🎬 Generate Video"
7. The system logs brand context for traceability
8. Wait for processing (30-60 seconds)
9. Download the generated video

**API Example with Brand Context**:
```bash
# First, generate an image
IMAGE_PATH=$(curl -s -X POST http://localhost:8000/api/image/generate \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Product shot", "brand": "Dove"}' | jq -r '.image_path')

# Then, generate video from that image
curl -X POST http://localhost:8000/api/video/generate \
  -H "Content-Type: application/json" \
  -d "{
    \"image_path\": \"$IMAGE_PATH\",
    \"prompt\": \"Smooth camera movement\",
    \"brand\": \"Dove\"
  }"
```

### Manage Brand Knowledge

1. Go to "📚 Brand Knowledge" page
2. Upload documents:
   - CSV/XLSX: Must have a "brand" column
   - PDF/TXT/DOCX: Specify brand name manually
3. View ingested brands and statistics

### Browse Media Library

1. Go to "📁 Library" page
2. View all generated images and videos
3. See metadata (prompt, model, timestamp)

## API Endpoints

### Health Check
```bash
GET /healthz
```

### Brand Management
```bash
# Get all brands
GET /api/brands

# Upload document
POST /api/brands/upload
Content-Type: multipart/form-data
Body: file, brand (optional)

# Ingest document
POST /api/brands/ingest
Body: file_path, brand (optional)
```

### Chat
```bash
POST /api/chat
Content-Type: application/json
Body: {"query": "string", "brand": "string (optional)"}
```

### Image Generation
```bash
POST /api/image/generate
Content-Type: application/json
Body: {
  "prompt": "string",
  "steps": 4,
  "size": "512x512",
  "seed": -1,
  "brand": "string (optional)" # Automatically enhances prompt with brand context
}
```

### Video Generation
```bash
# Start video generation (async)
POST /api/video/generate
Content-Type: application/json
Body: {
  "image_path": "string",
  "prompt": "string (optional)",
  "frames": 30,
  "fps": 10,
  "brand": "string (optional)" # Logs brand context for traceability
}

# Check video generation status
GET /api/video/job/{job_id}
```

### Media Library
```bash
# Get all media items
GET /api/media?limit=100

# Get specific item
GET /api/media/{item_id}

# Download media file
GET /api/media/{item_id}/download
```

## Technology Stack

### Backend
- **FastAPI**: Modern Python web framework
- **ChromaDB**: Vector database for RAG
- **sentence-transformers**: Text embeddings (all-MiniLM-L6-v2)
- **SQLAlchemy**: Database ORM (SQLite)
- **Pillow**: Image processing
- **imageio**: Video encoding

### Frontend
- **Streamlit**: Python web UI framework
- **requests**: HTTP client for backend API

### AI Models
- **Image Generation**: FLUX.1-schnell via HuggingFace Router API
- **Embeddings**: sentence-transformers/all-MiniLM-L6-v2
- **Video Generation**: Frame composition method (zoom, pan, fade effects)

## Configuration

All configuration is managed through environment variables in `.env`:

| Variable | Default | Description |
|----------|---------|-------------|
| HF_TOKEN | (provided) | HuggingFace API token |
| API_HOST | 0.0.0.0 | Backend host |
| API_PORT | 8000 | Backend port |
| DATABASE_URL | sqlite:///./data/metadata.db | Database connection |
| STORAGE_BACKEND | local | Storage backend (local or minio) |
| EMBEDDING_MODEL | sentence-transformers/all-MiniLM-L6-v2 | Embedding model |
| IMAGE_MODEL | black-forest-labs/FLUX.1-schnell | Image generation model |
| VIDEO_ENGINE | composition | Video generation method |
| DEFAULT_VIDEO_FPS | 10 | Video frames per second |
| DEFAULT_VIDEO_DURATION | 3 | Video duration in seconds |
| K_RETRIEVAL | 4 | Number of documents to retrieve for RAG |
| CHUNK_SIZE | 500 | Document chunk size |
| CHUNK_OVERLAP | 50 | Document chunk overlap |

## Development

### Project Structure

- **backend/app/main.py**: FastAPI application with all endpoints
- **backend/services/**: Core business logic
  - `image_gen.py`: Image generation with HF API
  - `video_gen.py`: Video generation with frame composition
  - `vector_store.py`: ChromaDB interface
  - `qa_chain.py`: RAG Q&A pipeline
  - `doc_loader.py`: Document parsing
  - `text_splitter.py`: Document chunking
- **backend/common/**: Shared utilities
  - `storage.py`: File storage abstraction
  - `metadata.py`: SQLite metadata management
  - `error_handling.py`: Custom exceptions
- **backend/config/default.py**: Configuration management
- **frontend/app.py**: Streamlit UI with all pages

### Adding New Features

1. **New AI Model**: Add to `backend/services/` and update `config/default.py`
2. **New Endpoint**: Add to `backend/app/main.py`
3. **New UI Page**: Add to `frontend/app.py`

## Troubleshooting

### Backend won't start
- Check Python version: `python --version` (must be 3.12+)
- Verify all dependencies installed: `pip list`
- Check port 8000 is available: `lsof -i :8000`

### Image generation fails with 401 Unauthorized
- Your HuggingFace token may be expired or invalid
- Get a new token from https://huggingface.co/settings/tokens
- Update the `HF_TOKEN` in `.env` file
- Restart the backend

### Image generation fails with other errors
- Check HuggingFace API status
- Review backend logs for error messages
- Verify network connectivity

### Video generation is slow
- Video generation takes 30-60 seconds (normal)
- Reduce frames/fps for faster generation
- Check system resources (CPU/memory)

### RAG chat returns no results
- Verify brands are ingested: `curl http://localhost:8000/api/brands`
- Check ChromaDB directory exists: `ls data/chroma/`
- Review document format:
  - CSV must have a "brand" column
  - Excel files: brand is inferred from filename (e.g., "Dove.xlsx" → "Dove")
- Re-ingest the brand data if needed

## Data Storage

All data is stored locally:

- **Vector Database**: `data/chroma/` (ChromaDB collections)
- **Metadata Database**: `data/metadata.db` (SQLite)
- **Generated Images**: `data/outputs/images/`
- **Generated Videos**: `data/outputs/videos/`
- **Uploaded Documents**: `data/uploaded_files/`

**Note**: Data directories are excluded from git (see `.gitignore`)

## License

This is a proof-of-concept project for demonstration purposes.

## Credits

- Built with FastAPI, Streamlit, ChromaDB, and HuggingFace
- Image generation powered by FLUX.1-schnell
- Embeddings by sentence-transformers
