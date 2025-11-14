"""
Prompt orchestrator for building enhanced prompts with brand context.
Integrates brand DNA, templates, style presets, and negative prompts.
"""
from typing import Dict, Any, Optional, List
import logging
from .vector_store import VectorStore
from .negative_prompt_library import negative_prompt_library

logger = logging.getLogger(__name__)


class PromptOrchestrator:
    """Orchestrate prompt building with brand context, templates, and styles."""
    
    TEMPLATES = {
        "product_hero": {
            "name": "Product Hero Image",
            "fields": ["brand", "scene", "tone"],
            "template": "{brand} product in {scene}, {tone} atmosphere"
        },
        "lifestyle": {
            "name": "Lifestyle Scene",
            "fields": ["brand", "scene", "tone", "audience"],
            "template": "{audience} enjoying {brand} in {scene}, {tone} mood"
        },
        "promo_short": {
            "name": "Promo Short",
            "fields": ["brand", "message", "mood"],
            "template": "{brand} promotional video showcasing {message}, {mood} style"
        },
        "social_clip": {
            "name": "Social Clip",
            "fields": ["brand", "message", "mood"],
            "template": "Social media content for {brand}: {message}, {mood} vibe"
        }
    }
    
    STYLE_PRESETS = {
        "cinematic": "cinematic lighting, film grain, shallow depth of field, dramatic composition, professional color grading",
        "minimal": "clean composition, minimalist aesthetic, simple background, elegant, uncluttered",
        "vibrant": "vibrant colors, high saturation, energetic, bold, eye-catching",
        "natural": "natural lighting, authentic, organic, realistic, candid",
        "luxury": "premium quality, sophisticated, elegant, high-end, refined",
        "modern": "contemporary, sleek, modern design, cutting-edge, innovative",
        "photorealistic": "photorealistic, highly detailed, professional photography",
        "illustration": "illustrated style, artistic, hand-drawn aesthetic",
        "3d": "3D rendered, CGI, polished 3D graphics",
        "flat": "flat design, vector art, clean lines, simple shapes"
    }
    
    LIGHTING_PRESETS = {
        "studio": "professional studio lighting, soft shadows, even illumination",
        "golden_hour": "golden hour lighting, warm tones, soft natural light",
        "dramatic": "dramatic lighting, strong contrast, moody atmosphere",
        "soft": "soft diffused lighting, gentle shadows, flattering",
        "natural": "natural daylight, realistic lighting, outdoor ambiance"
    }
    
    def __init__(self, vector_store: VectorStore):
        self.vector_store = vector_store
        self.negative_library = negative_prompt_library
    
    def build_master_prompt(
        self,
        user_prompt: str,
        brand: Optional[str] = None,
        market: Optional[str] = None,
        template_type: Optional[str] = None,
        template_fields: Optional[Dict[str, str]] = None,
        style_preset: Optional[str] = None,
        lighting_preset: Optional[str] = None,
        continuity_context: Optional[str] = None,
        engine_type: str = "image"
    ) -> Dict[str, Any]:
        """
        Build a master prompt with all enhancements.
        
        Args:
            user_prompt: User's original prompt
            brand: Brand name
            market: Optional market/region
            template_type: Template identifier
            template_fields: Values for template fields
            style_preset: Style preset name
            lighting_preset: Lighting preset name
            continuity_context: Context from previous generations
            engine_type: "image" or "video"
            
        Returns:
            Dict with original_prompt, enhanced_prompt, negative_prompt, and metadata
        """
        original_prompt = user_prompt
        
        if template_type and template_type in self.TEMPLATES:
            template = self.TEMPLATES[template_type]
            if template_fields:
                try:
                    template_text = template["template"].format(**template_fields)
                    original_prompt = f"{template_text}. {user_prompt}"
                except KeyError as e:
                    logger.warning(f"Missing template field: {e}")
        
        brand_context = None
        brand_dnai = None
        if brand:
            brand_context = self.get_brand_context(brand, market)
            brand_dnai = self._extract_brand_dnai(brand, market)
        
        enhanced_parts = []
        enhanced_parts.append(original_prompt)
        
        if brand_dnai and brand_dnai.get("stylistic_keywords"):
            enhanced_parts.append(f"Style: {', '.join(brand_dnai['stylistic_keywords'])}")
        
        if style_preset and style_preset in self.STYLE_PRESETS:
            enhanced_parts.append(self.STYLE_PRESETS[style_preset])
        
        if lighting_preset and lighting_preset in self.LIGHTING_PRESETS:
            enhanced_parts.append(self.LIGHTING_PRESETS[lighting_preset])
        
        if continuity_context:
            enhanced_parts.append(f"Continuity: {continuity_context}")
        
        enhanced_parts.append("high quality, professional, detailed")
        
        enhanced_prompt = ", ".join(enhanced_parts)
        
        negative_prompt = self.negative_library.get_negative_prompt(
            engine_type=engine_type,
            include_brand_safety=True
        )
        
        if style_preset and style_preset in ["photorealistic", "illustration", "minimal", "cinematic"]:
            style_negatives = self.negative_library.get_style_negative_prompts()
            if style_preset in style_negatives:
                negative_prompt += ", " + style_negatives[style_preset]
        
        return {
            "original_prompt": original_prompt,
            "enhanced_prompt": enhanced_prompt,
            "negative_prompt": negative_prompt,
            "brand_context": brand_context,
            "brand_dnai": brand_dnai,
            "metadata": {
                "brand": brand,
                "market": market,
                "template_type": template_type,
                "style_preset": style_preset,
                "lighting_preset": lighting_preset,
                "engine_type": engine_type
            }
        }
    
    def get_brand_context(self, brand: str, market: Optional[str] = None) -> Optional[str]:
        """
        Get formatted brand context text.
        
        Args:
            brand: Brand name
            market: Optional market/region
            
        Returns:
            Formatted brand context string
        """
        try:
            query = f"brand essence tone of voice key messages target audience style"
            if market:
                query += f" {market}"
            
            results = self.vector_store.query(brand, query, k=5)
            
            if not results:
                return None
            
            context = f"Brand: {brand}\n"
            if market:
                context += f"Market: {market}\n"
            
            context += "\nBrand Knowledge:\n"
            for i, result in enumerate(results[:3], 1):
                snippet = result["text"][:200]
                context += f"{i}. {snippet}...\n"
            
            return context
            
        except Exception as e:
            logger.warning(f"Error getting brand context: {e}")
            return None
    
    def _extract_brand_dnai(self, brand: str, market: Optional[str] = None) -> Dict[str, Any]:
        """
        Extract Brand DNAi structure from vector store.
        
        Args:
            brand: Brand name
            market: Optional market/region
            
        Returns:
            Dict with brand DNA structure
        """
        try:
            query = f"brand essence tone of voice key messages target audience style"
            if market:
                query += f" {market}"
            
            results = self.vector_store.query(brand, query, k=5)
            
            if not results:
                return {}
            
            snippets = [r["text"] for r in results]
            
            return {
                "brand": brand,
                "market": market,
                "tone_of_voice": self._extract_tone(snippets),
                "key_messages": self._extract_messages(snippets),
                "target_audience": self._extract_audience(snippets),
                "brand_essence": self._extract_essence(snippets),
                "stylistic_keywords": self._extract_style_keywords(snippets),
                "raw_snippets": snippets
            }
            
        except Exception as e:
            logger.warning(f"Error extracting brand DNAi: {e}")
            return {}
    
    def _extract_tone(self, snippets: List[str]) -> str:
        """Extract tone of voice from snippets."""
        combined = " ".join(snippets[:3]).lower()
        
        tone_keywords = {
            "professional": ["professional", "expert", "reliable", "trustworthy"],
            "friendly": ["friendly", "warm", "approachable", "welcoming"],
            "innovative": ["innovative", "cutting-edge", "modern", "forward-thinking"],
            "luxury": ["luxury", "premium", "exclusive", "sophisticated"],
            "casual": ["casual", "relaxed", "easy", "simple"]
        }
        
        detected_tones = []
        for tone, keywords in tone_keywords.items():
            if any(kw in combined for kw in keywords):
                detected_tones.append(tone)
        
        return ", ".join(detected_tones[:2]) if detected_tones else "professional, authentic"
    
    def _extract_messages(self, snippets: List[str]) -> List[str]:
        """Extract key messages from snippets."""
        messages = []
        for snippet in snippets[:3]:
            sentences = snippet.split(".")
            for sentence in sentences:
                if 20 < len(sentence.strip()) < 200:
                    messages.append(sentence.strip())
                    if len(messages) >= 3:
                        break
            if len(messages) >= 3:
                break
        
        return messages[:3] if messages else ["Quality and innovation", "Customer-focused", "Trusted brand"]
    
    def _extract_audience(self, snippets: List[str]) -> str:
        """Extract target audience from snippets."""
        combined = " ".join(snippets[:2]).lower()
        
        if any(word in combined for word in ["consumer", "everyday", "family", "household"]):
            return "Everyday consumers and families"
        elif any(word in combined for word in ["professional", "business", "enterprise"]):
            return "Business professionals"
        elif any(word in combined for word in ["young", "millennial", "gen z"]):
            return "Young adults and millennials"
        else:
            return "Broad consumer audience"
    
    def _extract_essence(self, snippets: List[str]) -> str:
        """Extract brand essence from snippets."""
        if snippets:
            first_snippet = snippets[0]
            return first_snippet[:100] + "..." if len(first_snippet) > 100 else first_snippet
        return "A trusted brand delivering quality and value"
    
    def _extract_style_keywords(self, snippets: List[str]) -> List[str]:
        """Extract stylistic keywords from snippets."""
        combined = " ".join(snippets).lower()
        
        style_words = [
            "clean", "modern", "vibrant", "bold", "elegant", "minimalist",
            "colorful", "bright", "natural", "authentic", "dynamic", "fresh"
        ]
        
        found_keywords = [word for word in style_words if word in combined]
        
        return found_keywords[:5] if found_keywords else ["clean", "modern", "professional"]
    
    def get_available_templates(self, engine_type: str = "image") -> List[Dict[str, Any]]:
        """Get list of available templates."""
        templates = []
        for key, template in self.TEMPLATES.items():
            if engine_type == "image" and key in ["product_hero", "lifestyle"]:
                templates.append({
                    "id": key,
                    "name": template["name"],
                    "fields": template["fields"]
                })
            elif engine_type == "video" and key in ["promo_short", "social_clip"]:
                templates.append({
                    "id": key,
                    "name": template["name"],
                    "fields": template["fields"]
                })
        return templates
    
    def get_style_presets(self) -> List[Dict[str, str]]:
        """Get list of style presets."""
        return [{"id": k, "name": k.title(), "description": v} for k, v in self.STYLE_PRESETS.items()]
    
    def get_lighting_presets(self) -> List[Dict[str, str]]:
        """Get list of lighting presets."""
        return [{"id": k, "name": k.replace("_", " ").title(), "description": v} for k, v in self.LIGHTING_PRESETS.items()]


def create_prompt_orchestrator(vector_store: VectorStore) -> PromptOrchestrator:
    """Factory function to create a prompt orchestrator."""
    return PromptOrchestrator(vector_store)
