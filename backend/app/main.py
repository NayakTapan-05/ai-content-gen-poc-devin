"""
FastAPI main application with all endpoints.
Provides REST API for image generation, video generation, RAG chat, and brand management.
"""
from fastapi import FastAPI, BackgroundTasks, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional, List
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.default import settings
from services.image_gen import ImageGenerator
from services.video_gen import VideoGenerator
from services.vector_store import VectorStore
from services.qa_chain import QAChain
from services.doc_loader import load_document
from services.text_splitter import TextSplitter
from services.prompt_orchestrator import create_prompt_orchestrator
from common.metadata import MediaItem, add_media_item, get_media_item_by_id, get_all_media_items
from common.error_handling import GenerationError
from common.storage import store_media

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="AI Content Generation API", version="1.0.0")

# Disable CORS for full-stack development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

image_generator = ImageGenerator()
video_generator = VideoGenerator()
vector_store = VectorStore()
qa_chain = QAChain(vector_store)
text_splitter = TextSplitter()
prompt_orchestrator = create_prompt_orchestrator(vector_store)

jobs = {}


class ImageGenerationRequest(BaseModel):
    prompt: str
    steps: Optional[int] = 4
    size: Optional[str] = "512x512"
    seed: Optional[int] = -1
    brand: Optional[str] = None
    market: Optional[str] = None
    template_type: Optional[str] = None
    template_fields: Optional[dict] = None
    style_preset: Optional[str] = None
    lighting_preset: Optional[str] = None
    use_orchestrator: Optional[bool] = False


class VideoGenerationRequest(BaseModel):
    image_path: str
    prompt: Optional[str] = ""
    frames: Optional[int] = None
    fps: Optional[int] = None
    brand: Optional[str] = None


class ChatRequest(BaseModel):
    query: str
    brand: Optional[str] = None


class JobResponse(BaseModel):
    job_id: str
    status: str
    result: Optional[dict] = None
    error: Optional[str] = None


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}


@app.post("/api/image/generate")
async def generate_image(request: ImageGenerationRequest):
    """Generate an image from a text prompt."""
    try:
        logger.info(f"Generating image with prompt: {request.prompt[:100]}...")
        
        if request.use_orchestrator and request.brand:
            result = image_generator.generate_with_orchestrator(
                prompt=request.prompt,
                brand=request.brand,
                market=request.market,
                template_type=request.template_type,
                template_fields=request.template_fields,
                style_preset=request.style_preset,
                lighting_preset=request.lighting_preset,
                steps=request.steps,
                size=request.size,
                seed=request.seed
            )
            image_path = result["image_path"]
            
            item = MediaItem(
                status="complete",
                prompt=result["original_prompt"],
                model=settings.IMAGE_MODEL,
                mime_type="image/png",
                file_path=image_path,
                mode="text-to-image"
            )
            item_id = add_media_item(item)
            
            return {
                "success": True,
                "image_path": image_path,
                "item_id": item_id,
                "original_prompt": result["original_prompt"],
                "enhanced_prompt": result["enhanced_prompt"],
                "negative_prompt": result["negative_prompt"],
                "brand_context": result["brand_context"]
            }
        else:
            image_path = image_generator.generate(
                prompt=request.prompt,
                steps=request.steps,
                size=request.size,
                seed=request.seed,
                brand=request.brand
            )
            
            if not image_path:
                raise HTTPException(status_code=500, detail="Image generation failed")
            
            item = MediaItem(
                status="complete",
                prompt=request.prompt,
                model=settings.IMAGE_MODEL,
                mime_type="image/png",
                file_path=image_path,
                mode="text-to-image"
            )
            item_id = add_media_item(item)
            
            return {
                "success": True,
                "image_path": image_path,
                "item_id": item_id
            }
        
    except GenerationError as e:
        logger.error(f"Generation error: {e.message}")
        raise HTTPException(status_code=500, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/video/generate")
async def generate_video(request: VideoGenerationRequest, background_tasks: BackgroundTasks):
    """Generate a video from an image (async)."""
    try:
        import uuid
        job_id = str(uuid.uuid4())
        
        item = MediaItem(
            id=job_id,
            status="pending",
            prompt=request.prompt,
            model="frame-composition",
            mime_type="video/mp4",
            mode="image-to-video"
        )
        add_media_item(item)
        
        background_tasks.add_task(
            _process_video_generation,
            job_id=job_id,
            request=request
        )
        
        return {
            "job_id": job_id,
            "status": "pending"
        }
        
    except Exception as e:
        logger.error(f"Error creating video job: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/video/job/{job_id}")
async def get_video_job_status(job_id: str):
    """Get status of a video generation job."""
    item = get_media_item_by_id(job_id)
    
    if not item:
        raise HTTPException(status_code=404, detail="Job not found")
    
    response = {
        "job_id": job_id,
        "status": item.status
    }
    
    if item.status == "complete":
        response["video_path"] = item.file_path
    elif item.status == "failed":
        response["error"] = item.error_message
    
    return response


async def _process_video_generation(job_id: str, request: VideoGenerationRequest):
    """Background task for video generation."""
    try:
        logger.info(f"Processing video generation job: {job_id}")
        
        item = get_media_item_by_id(job_id)
        item.status = "processing"
        add_media_item(item)
        
        video_path = video_generator.generate(
            image_path=request.image_path,
            prompt=request.prompt,
            frames=request.frames,
            fps=request.fps,
            brand=request.brand
        )
        
        if not video_path:
            raise GenerationError("Video generation failed", "generation_failed")
        
        item.status = "complete"
        item.file_path = video_path
        add_media_item(item)
        
        logger.info(f"Video generation job {job_id} completed")
        
    except Exception as e:
        logger.error(f"Video generation job {job_id} failed: {e}")
        
        item = get_media_item_by_id(job_id)
        item.status = "failed"
        item.error_message = str(e)
        add_media_item(item)


@app.post("/api/chat")
async def chat(request: ChatRequest):
    """Answer a question using RAG."""
    try:
        if request.brand:
            result = qa_chain.answer(request.brand, request.query)
        else:
            brands = vector_store.get_all_brands()
            if not brands:
                return {
                    "answer": "No brand knowledge available. Please upload brand documents first.",
                    "sources": []
                }
            result = qa_chain.answer_multi_brand(brands, request.query)
        
        return result
        
    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/brands")
async def get_brands():
    """Get all brands in the knowledge base."""
    try:
        stats = vector_store.get_all_stats()
        return {"brands": stats}
    except Exception as e:
        logger.error(f"Error getting brands: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/brands/upload")
async def upload_brand_document(
    file: UploadFile = File(...),
    brand: Optional[str] = Form(None)
):
    """Upload a brand document."""
    try:
        # Save uploaded file
        from config.default import UPLOAD_DIR
        file_path = UPLOAD_DIR / file.filename
        
        with open(file_path, 'wb') as f:
            content = await file.read()
            f.write(content)
        
        logger.info(f"Uploaded file: {file_path}")
        
        return {
            "success": True,
            "file_path": str(file_path),
            "filename": file.filename
        }
        
    except Exception as e:
        logger.error(f"Upload error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/brands/ingest")
async def ingest_brand_document(
    file_path: str = Form(...),
    brand: Optional[str] = Form(None)
):
    """Ingest a brand document into the vector store."""
    try:
        # Load document
        documents = load_document(file_path, brand=brand)
        
        # Split into chunks
        chunks = text_splitter.split_documents(documents)
        
        # Group by brand and add to vector store
        brands_dict = {}
        for chunk in chunks:
            chunk_brand = chunk['brand']
            if chunk_brand not in brands_dict:
                brands_dict[chunk_brand] = []
            brands_dict[chunk_brand].append(chunk)
        
        for brand_name, brand_chunks in brands_dict.items():
            vector_store.add_documents(brand_name, brand_chunks)
        
        return {
            "success": True,
            "brands": list(brands_dict.keys()),
            "total_chunks": len(chunks)
        }
        
    except Exception as e:
        logger.error(f"Ingestion error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/media")
async def get_media_library(limit: int = 100):
    """Get all media items."""
    try:
        items = get_all_media_items(limit=limit)
        return {
            "items": [
                {
                    "id": item.id,
                    "status": item.status,
                    "prompt": item.prompt,
                    "model": item.model,
                    "mime_type": item.mime_type,
                    "file_path": item.file_path,
                    "timestamp": item.timestamp.isoformat() if item.timestamp else None
                }
                for item in items
            ]
        }
    except Exception as e:
        logger.error(f"Error getting media: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/media/{item_id}")
async def get_media_item(item_id: str):
    """Get a specific media item."""
    item = get_media_item_by_id(item_id)
    
    if not item:
        raise HTTPException(status_code=404, detail="Media item not found")
    
    return {
        "id": item.id,
        "status": item.status,
        "prompt": item.prompt,
        "model": item.model,
        "mime_type": item.mime_type,
        "file_path": item.file_path,
        "timestamp": item.timestamp.isoformat() if item.timestamp else None
    }


@app.get("/api/media/{item_id}/download")
async def download_media_item(item_id: str):
    """Download a media file."""
    item = get_media_item_by_id(item_id)
    
    if not item or not item.file_path:
        raise HTTPException(status_code=404, detail="Media file not found")
    
    file_path = Path(item.file_path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found on disk")
    
    return FileResponse(
        path=str(file_path),
        media_type=item.mime_type,
        filename=file_path.name
    )


@app.post("/api/prompt/preview")
async def preview_prompt(request: ImageGenerationRequest):
    """Preview enhanced prompt without generating image."""
    try:
        if not request.brand:
            raise HTTPException(status_code=400, detail="Brand is required for prompt preview")
        
        prompt_result = prompt_orchestrator.build_master_prompt(
            user_prompt=request.prompt,
            brand=request.brand,
            market=request.market,
            template_type=request.template_type,
            template_fields=request.template_fields,
            style_preset=request.style_preset,
            lighting_preset=request.lighting_preset,
            engine_type="image"
        )
        
        return {
            "original_prompt": prompt_result["original_prompt"],
            "enhanced_prompt": prompt_result["enhanced_prompt"],
            "negative_prompt": prompt_result["negative_prompt"],
            "brand_context": prompt_result["brand_context"],
            "brand_dnai": prompt_result["brand_dnai"],
            "metadata": prompt_result["metadata"]
        }
    except Exception as e:
        logger.error(f"Prompt preview error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/prompt/templates")
async def get_templates(engine_type: str = "image"):
    """Get available prompt templates."""
    try:
        templates = prompt_orchestrator.get_available_templates(engine_type)
        return {"templates": templates}
    except Exception as e:
        logger.error(f"Error getting templates: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/prompt/presets")
async def get_presets():
    """Get available style and lighting presets."""
    try:
        return {
            "style_presets": prompt_orchestrator.get_style_presets(),
            "lighting_presets": prompt_orchestrator.get_lighting_presets()
        }
    except Exception as e:
        logger.error(f"Error getting presets: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/brands/{brand}/snippet")
async def get_brand_snippet(brand: str):
    """Get a sample snippet from brand knowledge."""
    try:
        results = vector_store.query(brand, "brand essence", k=1)
        if not results:
            raise HTTPException(status_code=404, detail=f"Brand '{brand}' not found")
        
        return {
            "brand": brand,
            "snippet": results[0]["text"][:500]
        }
    except Exception as e:
        logger.error(f"Error getting brand snippet: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/settings/clear-vector-store")
async def clear_vector_store():
    """Clear all data from vector store."""
    try:
        vector_store.clear_all()
        return {"success": True, "message": "Vector store cleared"}
    except Exception as e:
        logger.error(f"Error clearing vector store: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/settings/clear-outputs")
async def clear_outputs():
    """Clear all generated outputs."""
    try:
        from config.default import OUTPUT_IMAGE_DIR, OUTPUT_VIDEO_DIR
        import shutil
        
        if Path(OUTPUT_IMAGE_DIR).exists():
            shutil.rmtree(OUTPUT_IMAGE_DIR)
            Path(OUTPUT_IMAGE_DIR).mkdir(parents=True, exist_ok=True)
        
        if Path(OUTPUT_VIDEO_DIR).exists():
            shutil.rmtree(OUTPUT_VIDEO_DIR)
            Path(OUTPUT_VIDEO_DIR).mkdir(parents=True, exist_ok=True)
        
        return {"success": True, "message": "Outputs cleared"}
    except Exception as e:
        logger.error(f"Error clearing outputs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.API_HOST, port=settings.API_PORT)
