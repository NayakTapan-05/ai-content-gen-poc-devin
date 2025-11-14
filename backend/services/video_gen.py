"""
Video generation service using frame composition method.
Based on working-demo implementation.
"""
import logging
from pathlib import Path
from datetime import datetime
from PIL import Image
import numpy as np
from typing import Optional

from config.default import settings, OUTPUT_VIDEO_DIR
from common.error_handling import GenerationError

logger = logging.getLogger(__name__)

try:
    import imageio
    IMAGEIO_AVAILABLE = True
except ImportError:
    IMAGEIO_AVAILABLE = False
    logger.warning("imageio not available - video generation will be limited")


class VideoGenerator:
    """
    Video generator that creates smooth video transitions from a single image.
    Uses zoom, pan, and fade effects to create dynamic video from static image.
    """
    
    def __init__(self):
        """Initialize video generator."""
        self.output_dir = Path(OUTPUT_VIDEO_DIR)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.fps = settings.DEFAULT_VIDEO_FPS
        self.duration = settings.DEFAULT_VIDEO_DURATION
        self.frame_count = self.fps * self.duration
        logger.info(f"Video generator initialized: {self.frame_count} frames @ {self.fps} fps")
    
    def generate(
        self,
        image_path: str,
        prompt: str = "",
        frames: int = None,
        fps: int = None,
        brand: str = None,
        **kwargs
    ) -> str:
        """
        Generate video from input image with dynamic effects.
        
        Args:
            image_path: Path to input image
            prompt: Optional prompt (for future use)
            frames: Number of frames (default from config)
            fps: Frames per second (default from config)
            brand: Brand name to retrieve context from vector store
            **kwargs: Additional parameters
        
        Returns:
            Path to generated MP4 file
            
        Raises:
            GenerationError: If generation fails
        """
        brand_context = None
        if brand:
            brand_context = self._get_brand_context(brand)
            if brand_context:
                logger.info(f"Video generation with brand context for: {brand}")
                logger.info(f"Brand context: {brand_context[:200]}...")
        if not IMAGEIO_AVAILABLE:
            raise GenerationError("imageio not available - cannot generate video", "dependency_missing")
        
        image_path_obj = Path(image_path)
        if not image_path_obj.exists():
            raise GenerationError(f"Image not found: {image_path}", "file_not_found")
        
        if frames:
            self.frame_count = frames
        if fps:
            self.fps = fps
        
        try:
            logger.info(f"📹 Generating video from: {image_path_obj.name}")
            logger.info(f"Frame count: {self.frame_count}, FPS: {self.fps}, Duration: {self.duration}s")
            
            # Load base image
            base_image = Image.open(image_path)
            logger.info(f"Base image size: {base_image.size}")
            
            # Create frames with effects
            frames_list = self._create_video_frames(base_image, prompt)
            
            if not frames_list or len(frames_list) < 5:
                raise GenerationError("Failed to create frames", "frame_creation_failed")
            
            logger.info(f"Created {len(frames_list)} frames")
            
            # Save video
            video_path = self._save_as_mp4(frames_list)
            
            if video_path:
                logger.info(f"✅ Video generated successfully: {video_path}")
                return video_path
            else:
                raise GenerationError("Failed to save video", "save_failed")
                
        except GenerationError:
            raise
        except Exception as e:
            logger.error(f"❌ Video generation error: {e}")
            raise GenerationError(f"Video generation failed: {e}", "unknown")
    
    def _create_video_frames(self, base_image: Image.Image, prompt: str = "") -> list:
        """Create video frames with zoom, pan, and fade effects."""
        frames = []
        
        try:
            # Convert to RGB if needed
            if base_image.mode != 'RGB':
                base_image = base_image.convert('RGB')
            
            width, height = base_image.size
            
            # Frame phases:
            # 0-15: Fade in
            # 16-48: Zoom effect
            # 49-80: Pan effect
            # 81-96: Fade out + zoom back
            
            for i in range(self.frame_count):
                progress = i / self.frame_count
                
                if i < 15:
                    # Phase 1: Fade in
                    alpha = i / 15.0
                    frame = self._apply_fade(base_image, alpha)
                
                elif i < 48:
                    # Phase 2: Zoom effect
                    zoom_progress = (i - 15) / 33.0
                    scale = 1.0 + (zoom_progress * 0.3)
                    frame = self._apply_zoom(base_image, scale)
                
                elif i < 80:
                    pan_progress = (i - 48) / 32.0
                    offset_x = int(width * 0.1 * pan_progress)
                    frame = self._apply_pan(base_image, offset_x, 0)
                
                else:
                    # Phase 4: Fade out + zoom back
                    fade_progress = (i - 80) / 16.0
                    alpha = 1.0 - fade_progress
                    scale = 1.3 - (0.3 * fade_progress)
                    frame = self._apply_zoom(base_image, scale)
                    frame = self._apply_fade(frame, alpha)
                
                frames.append(frame)
            
            logger.info(f"✓ Created {len(frames)} frames with effects")
            return frames
            
        except Exception as e:
            logger.error(f"Error creating frames: {e}")
            return []
    
    def _apply_fade(self, image: Image.Image, alpha: float) -> Image.Image:
        """Apply fade effect."""
        img = image.copy()
        alpha = max(0, min(1, alpha))
        if alpha < 1.0:
            dark = Image.new('RGB', img.size, (0, 0, 0))
            img = Image.blend(dark, img, alpha)
        return img
    
    def _apply_zoom(self, image: Image.Image, scale: float) -> Image.Image:
        """Apply zoom effect."""
        width, height = image.size
        new_size = (int(width * scale), int(height * scale))
        zoomed = image.resize(new_size, Image.Resampling.LANCZOS)
        output = Image.new('RGB', (width, height), (0, 0, 0))
        offset_x = (width - new_size[0]) // 2
        offset_y = (height - new_size[1]) // 2
        output.paste(zoomed, (offset_x, offset_y))
        return output
    
    def _apply_pan(self, image: Image.Image, offset_x: int, offset_y: int) -> Image.Image:
        """Apply pan effect."""
        width, height = image.size
        output = Image.new('RGB', (width, height), (0, 0, 0))
        output.paste(image, (offset_x, offset_y))
        return output
    
    def _save_as_mp4(self, frames: list) -> str:
        """Save frames as MP4 video file."""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S%f")[:-3]
            output_path = self.output_dir / f"video_{timestamp}.mp4"
            
            logger.info(f"💾 Saving MP4 video: {output_path}")
            
            # Convert PIL images to numpy arrays
            frame_arrays = []
            for frame in frames:
                if isinstance(frame, Image.Image):
                    frame_array = np.array(frame)
                else:
                    frame_array = frame
                frame_arrays.append(frame_array)
            
            logger.info(f"Converting {len(frame_arrays)} frames to video...")
            
            # Use imageio to write MP4
            writer = imageio.get_writer(
                str(output_path),
                fps=self.fps,
                codec='libx264',
                pixelformat='yuv420p'
            )
            
            for frame_array in frame_arrays:
                writer.append_data(frame_array)
            
            writer.close()
            
            # Verify file was created
            if output_path.exists():
                size_mb = output_path.stat().st_size / (1024 * 1024)
                logger.info(f"✅ MP4 saved successfully: {size_mb:.2f} MB")
                return str(output_path)
            else:
                logger.error(f"❌ MP4 file was not created")
                return None
                
        except Exception as e:
            logger.error(f"❌ Failed to save MP4: {e}")
            return None
    
    def _get_brand_context(self, brand: str) -> str:
        """Retrieve brand context from vector store."""
        try:
            from services.vector_store import VectorStore
            vector_store = VectorStore()
            
            results = vector_store.query(
                brand=brand,
                query_text="brand tone of voice target audience key benefits category description",
                k=5
            )
            
            if not results:
                logger.warning(f"No brand context found for: {brand}")
                return None
            
            context_parts = []
            for result in results:
                text = result.get('text', '')
                if text:
                    context_parts.append(text)
            
            brand_context = " ".join(context_parts[:3])
            logger.info(f"Retrieved brand context for {brand}: {brand_context[:200]}...")
            return brand_context
            
        except Exception as e:
            logger.error(f"Error retrieving brand context: {e}")
            return None
    
    def is_available(self) -> bool:
        """Check if video generation is available."""
        return IMAGEIO_AVAILABLE
