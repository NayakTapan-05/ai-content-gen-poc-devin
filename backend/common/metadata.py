"""
Metadata management using SQLite.
Provides MediaItem dataclass and CRUD operations.
Mirrors GCP repo's Firestore patterns.
"""
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional, List
from sqlalchemy import create_engine, Column, String, Integer, Float, DateTime, JSON, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import logging

from config.default import settings

logger = logging.getLogger(__name__)

engine = create_engine(settings.DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class MediaItemDB(Base):
    """SQLAlchemy model for media items."""
    __tablename__ = "media_items"
    
    id = Column(String, primary_key=True)
    status = Column(String, default="created")
    user_email = Column(String)
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    prompt = Column(String)
    original_prompt = Column(String)
    model = Column(String)
    mime_type = Column(String)
    generation_time = Column(Float)
    error_message = Column(String)
    mode = Column(String)
    
    file_path = Column(String)
    file_paths = Column(JSON)  # For multiple files
    
    aspect = Column(String)
    resolution = Column(String)
    duration = Column(Float)
    seed = Column(Integer)
    
    metadata_json = Column(JSON)


Base.metadata.create_all(bind=engine)


@dataclass
class MediaItem:
    """Represents a media item with metadata."""
    
    id: Optional[str] = None
    status: str = "created"
    user_email: Optional[str] = None
    timestamp: Optional[datetime] = None
    
    prompt: Optional[str] = None
    original_prompt: Optional[str] = None
    model: Optional[str] = None
    mime_type: Optional[str] = None
    generation_time: Optional[float] = None
    error_message: Optional[str] = None
    mode: Optional[str] = None
    
    file_path: Optional[str] = None
    file_paths: List[str] = field(default_factory=list)
    
    aspect: Optional[str] = None
    resolution: Optional[str] = None
    duration: Optional[float] = None
    seed: Optional[int] = None
    
    metadata: dict = field(default_factory=dict)


def add_media_item(item: MediaItem) -> str:
    """
    Add or update a media item in the database.
    
    Args:
        item: MediaItem to store
        
    Returns:
        Item ID
    """
    db = SessionLocal()
    try:
        if not item.id:
            import uuid
            item.id = str(uuid.uuid4())
        
        if not item.timestamp:
            item.timestamp = datetime.utcnow()
        
        db_item = MediaItemDB(
            id=item.id,
            status=item.status,
            user_email=item.user_email,
            timestamp=item.timestamp,
            prompt=item.prompt,
            original_prompt=item.original_prompt,
            model=item.model,
            mime_type=item.mime_type,
            generation_time=item.generation_time,
            error_message=item.error_message,
            mode=item.mode,
            file_path=item.file_path,
            file_paths=item.file_paths,
            aspect=item.aspect,
            resolution=item.resolution,
            duration=item.duration,
            seed=item.seed,
            metadata_json=item.metadata
        )
        
        db.merge(db_item)
        db.commit()
        
        logger.info(f"Stored media item: {item.id}")
        return item.id
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error storing media item: {e}")
        raise
    finally:
        db.close()


def get_media_item_by_id(item_id: str) -> Optional[MediaItem]:
    """Get a media item by ID."""
    db = SessionLocal()
    try:
        db_item = db.query(MediaItemDB).filter(MediaItemDB.id == item_id).first()
        if not db_item:
            return None
        
        return MediaItem(
            id=db_item.id,
            status=db_item.status,
            user_email=db_item.user_email,
            timestamp=db_item.timestamp,
            prompt=db_item.prompt,
            original_prompt=db_item.original_prompt,
            model=db_item.model,
            mime_type=db_item.mime_type,
            generation_time=db_item.generation_time,
            error_message=db_item.error_message,
            mode=db_item.mode,
            file_path=db_item.file_path,
            file_paths=db_item.file_paths or [],
            aspect=db_item.aspect,
            resolution=db_item.resolution,
            duration=db_item.duration,
            seed=db_item.seed,
            metadata=db_item.metadata_json or {}
        )
    finally:
        db.close()


def get_all_media_items(limit: int = 100) -> List[MediaItem]:
    """Get all media items."""
    db = SessionLocal()
    try:
        db_items = db.query(MediaItemDB).order_by(MediaItemDB.timestamp.desc()).limit(limit).all()
        return [
            MediaItem(
                id=item.id,
                status=item.status,
                user_email=item.user_email,
                timestamp=item.timestamp,
                prompt=item.prompt,
                model=item.model,
                mime_type=item.mime_type,
                file_path=item.file_path,
                file_paths=item.file_paths or [],
                metadata=item.metadata_json or {}
            )
            for item in db_items
        ]
    finally:
        db.close()
