"""
Image generation service using HuggingFace Router API.
Based on working-demo implementation with robust retry logic.
"""
import requests
from pathlib import Path
from datetime import datetime
import logging
import time
from typing import Optional

from config.default import settings, HF_IMAGE_API_URL, OUTPUT_IMAGE_DIR
from common.error_handling import GenerationError

logger = logging.getLogger(__name__)


class ImageGenerator:
    """Image generator using HF Router API with robust retry logic."""
    
    def __init__(self):
        """Initialize the image generator."""
        self.api_url = HF_IMAGE_API_URL
        self.headers = {"Authorization": f"Bearer {settings.HF_TOKEN}"}
        self.output_dir = Path(OUTPUT_IMAGE_DIR)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.max_retries = 3
        self.retry_delay = 10
    
    def generate(
        self,
        prompt: str,
        steps: int = None,
        size: str = None,
        seed: int = -1,
        brand: str = None,
        **kwargs
    ) -> str:
        """
        Generate an image from a text prompt with retry logic.
        
        Args:
            prompt: Text description of the image to generate
            steps: Number of inference steps (ignored for HF API)
            size: Image size (ignored for HF API)
            seed: Random seed (ignored for HF API)
            brand: Brand name to retrieve context from vector store
            **kwargs: Additional parameters
        
        Returns:
            Path to the generated image file
            
        Raises:
            GenerationError: If generation fails after retries
        """
        brand_context = None
        if brand:
            brand_context = self._get_brand_context(brand)
        
        # Enhance prompt with brand context
        enhanced_prompt = self._enhance_prompt(prompt, brand_context)
        
        for attempt in range(self.max_retries):
            try:
                logger.info(f"Image generation attempt {attempt + 1}/{self.max_retries}")
                logger.info(f"Prompt: {enhanced_prompt[:100]}...")
                
                # Prepare payload
                payload = {
                    "inputs": enhanced_prompt,
                    "options": {
                        "wait_for_model": True
                    }
                }
                
                response = requests.post(
                    self.api_url,
                    headers=self.headers,
                    json=payload,
                    timeout=120
                )
                
                # Handle 503 (model loading)
                if response.status_code == 503:
                    logger.warning(f"Model loading... waiting {self.retry_delay}s before retry")
                    if attempt < self.max_retries - 1:
                        time.sleep(self.retry_delay)
                        continue
                    else:
                        raise GenerationError("Model still loading after max retries", "model_loading")
                
                # Handle 429 (rate limit)
                if response.status_code == 429:
                    logger.warning(f"Rate limited... waiting 20s before retry")
                    if attempt < self.max_retries - 1:
                        time.sleep(20)
                        continue
                    else:
                        raise GenerationError("Rate limited after max retries", "rate_limit")
                
                # Check for other HTTP errors
                response.raise_for_status()
                
                content_type = response.headers.get("Content-Type", "")
                
                if "application/json" in content_type:
                    # Error response in JSON
                    error_data = response.json()
                    error_msg = error_data.get("error", str(error_data))
                    logger.error(f"API Error: {error_msg}")
                    
                    if attempt < self.max_retries - 1:
                        time.sleep(self.retry_delay)
                        continue
                    raise GenerationError(f"API error: {error_msg}", "api_error")
                
                # Save image
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S%f")[:-3]
                output_path = self.output_dir / f"image_{timestamp}.png"
                
                with open(output_path, 'wb') as f:
                    f.write(response.content)
                
                logger.info(f"✅ Image saved to: {output_path}")
                return str(output_path)
                
            except requests.exceptions.Timeout:
                logger.warning(f"Request timeout on attempt {attempt + 1}")
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay)
                    continue
                raise GenerationError("Request timeout after max retries", "timeout")
                
            except requests.exceptions.ConnectionError as e:
                logger.warning(f"Connection error on attempt {attempt + 1}: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay)
                    continue
                raise GenerationError(f"Connection error: {e}", "connection_error")
                
            except GenerationError:
                raise
                
            except Exception as e:
                logger.error(f"❌ Error on attempt {attempt + 1}: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay)
                    continue
                raise GenerationError(f"Unexpected error: {e}", "unknown")
        
        raise GenerationError(f"Image generation failed after {self.max_retries} attempts", "max_retries")
    
    def _get_brand_context(self, brand: str) -> str:
        """Retrieve brand context from vector store (deprecated - use prompt orchestrator)."""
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
    
    def _enhance_prompt(self, prompt: str, brand_context: str = None) -> str:
        """Enhance prompt for better image generation results with optional brand context."""
        quality = "High quality, detailed, professional, 8k, vibrant, well-lit"
        
        brand_prefix = ""
        if brand_context:
            brand_prefix = f"Brand context: {brand_context[:300]}. "
            logger.info(f"Enhanced prompt with brand context")
        
        if any(word in prompt.lower() for word in ['product', 'brand', 'campaign']):
            return f"{brand_prefix}Professional marketing campaign photography: {prompt}. {quality}, commercial style, product showcase"
        elif any(word in prompt.lower() for word in ['lifestyle', 'people', 'scene', 'setting']):
            return f"{brand_prefix}Professional lifestyle photography: {prompt}. {quality}, candid, authentic, engaging atmosphere"
        elif any(word in prompt.lower() for word in ['luxury', 'premium', 'upscale']):
            return f"{brand_prefix}High-end luxury brand imagery: {prompt}. {quality}, elegant, sophisticated, premium styling"
        elif any(word in prompt.lower() for word in ['modern', 'tech', 'innovation']):
            return f"{brand_prefix}Modern innovative design photograph: {prompt}. {quality}, contemporary, sleek, cutting-edge"
        else:
            return f"{brand_prefix}{prompt}. {quality}"
    
    def generate_with_orchestrator(
        self,
        prompt: str,
        brand: str = None,
        market: str = None,
        template_type: str = None,
        template_fields: dict = None,
        style_preset: str = None,
        lighting_preset: str = None,
        steps: int = None,
        size: str = None,
        seed: int = -1,
        **kwargs
    ) -> dict:
        """
        Generate an image using the prompt orchestrator.
        
        Args:
            prompt: Text description
            brand: Brand name
            market: Market/region
            template_type: Template identifier
            template_fields: Template field values
            style_preset: Style preset
            lighting_preset: Lighting preset
            steps: Inference steps
            size: Image size
            seed: Random seed
            **kwargs: Additional parameters
            
        Returns:
            Dict with image_path and prompt metadata
        """
        from services.prompt_orchestrator import create_prompt_orchestrator
        from services.vector_store import VectorStore
        
        vector_store = VectorStore()
        orchestrator = create_prompt_orchestrator(vector_store)
        
        prompt_result = orchestrator.build_master_prompt(
            user_prompt=prompt,
            brand=brand,
            market=market,
            template_type=template_type,
            template_fields=template_fields,
            style_preset=style_preset,
            lighting_preset=lighting_preset,
            engine_type="image"
        )
        
        enhanced_prompt = prompt_result["enhanced_prompt"]
        
        image_path = self.generate(
            prompt=enhanced_prompt,
            steps=steps,
            size=size,
            seed=seed,
            brand=None
        )
        
        return {
            "image_path": image_path,
            "original_prompt": prompt_result["original_prompt"],
            "enhanced_prompt": enhanced_prompt,
            "negative_prompt": prompt_result["negative_prompt"],
            "brand_context": prompt_result["brand_context"],
            "metadata": prompt_result["metadata"]
        }
