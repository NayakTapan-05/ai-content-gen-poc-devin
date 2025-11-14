"""
Configuration module for the AI Content Generation PoC.
Centralizes all constants, paths, and model settings.
"""
import os
from pathlib import Path
from pydantic_settings import BaseSettings

BASE_DIR = Path(__file__).parent.parent.parent
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"

CHROMA_DIR = DATA_DIR / "chroma"
UPLOAD_DIR = DATA_DIR / "uploaded_files"
OUTPUT_IMAGE_DIR = DATA_DIR / "outputs" / "images"
OUTPUT_VIDEO_DIR = DATA_DIR / "outputs" / "videos"

# Model subdirectories
TEXT_MODELS_DIR = MODELS_DIR / "text"
IMAGE_MODELS_DIR = MODELS_DIR / "image"
VIDEO_MODELS_DIR = MODELS_DIR / "video"

# Ensure directories exist
for d in [CHROMA_DIR, UPLOAD_DIR, OUTPUT_IMAGE_DIR, OUTPUT_VIDEO_DIR, 
          TEXT_MODELS_DIR, IMAGE_MODELS_DIR, VIDEO_MODELS_DIR]:
    d.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    """Application settings with environment variable support."""
    
    HF_TOKEN: str = ""
    
    DATABASE_URL: str = f"sqlite:///{str(BASE_DIR.absolute())}/data/metadata.db"
    
    STORAGE_BACKEND: str = "local"  # local or minio
    MINIO_ENDPOINT: str = ""
    MINIO_ACCESS_KEY: str = ""
    MINIO_SECRET_KEY: str = ""
    
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    IMAGE_MODEL: str = "black-forest-labs/FLUX.1-schnell"
    VIDEO_ENGINE: str = "composition"  # composition, hf_text2video, replicate
    
    DEFAULT_IMAGE_STEPS: int = 4
    DEFAULT_IMAGE_SIZE: str = "512x512"
    DEFAULT_VIDEO_FRAMES: int = 96
    DEFAULT_VIDEO_FPS: int = 24
    DEFAULT_VIDEO_DURATION: int = 4
    
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200
    K_RETRIEVAL: int = 4
    
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()

HF_IMAGE_API_URL = f"https://router.huggingface.co/hf-inference/models/{settings.IMAGE_MODEL}"
