"""
QA Chain for RAG-based question answering.
Based on working-demo implementation.
"""
import logging
from typing import Dict, List, Optional

from services.vector_store import VectorStore

logger = logging.getLogger(__name__)


class QAChain:
    """QA chain that combines retrieval with simple answer generation."""
    
    def __init__(self, vector_store: VectorStore):
        """
        Initialize QA chain.
        
        Args:
            vector_store: VectorStore instance for retrieval
        """
        self.vector_store = vector_store
    
    def answer(self, brand: str, query: str) -> Dict:
        """
        Answer a question for a specific brand.
        
        Args:
            brand: Brand name
            query: User question
            
        Returns:
            Dict with 'answer' and 'sources' keys
        """
        try:
            results = self.vector_store.query(brand, query, k=4)
            
            if not results:
                return {
                    'answer': f"I don't have any information about {brand} to answer that question.",
                    'sources': []
                }
            
            context_parts = []
            for i, result in enumerate(results):
                context_parts.append(f"[{i+1}] {result['text']}")
            
            context = "\n\n".join(context_parts)
            
            answer = f"Based on {brand} information:\n\n{results[0]['text']}"
            
            if len(results) > 1:
                answer += f"\n\nAdditional context: {results[1]['text'][:200]}..."
            
            sources = [
                {
                    'text': r['text'],
                    'metadata': r['metadata'],
                    'relevance': 1.0 - r['distance']  # Convert distance to relevance score
                }
                for r in results
            ]
            
            return {
                'answer': answer,
                'sources': sources
            }
            
        except Exception as e:
            logger.error(f"Error answering question for brand {brand}: {e}")
            return {
                'answer': f"Sorry, I encountered an error while searching for information about {brand}.",
                'sources': []
            }
    
    def answer_multi_brand(self, brands: List[str], query: str) -> Dict:
        """
        Answer a question across multiple brands.
        
        Args:
            brands: List of brand names
            query: User question
            
        Returns:
            Dict with 'answer' and 'sources' keys
        """
        all_results = []
        
        for brand in brands:
            results = self.vector_store.query(brand, query, k=2)
            for result in results:
                result['metadata']['brand'] = brand
                all_results.append(result)
        
        if not all_results:
            return {
                'answer': "I don't have any information to answer that question.",
                'sources': []
            }
        
        all_results.sort(key=lambda x: x['distance'])
        
        top_results = all_results[:4]
        
        answer_parts = []
        for result in top_results:
            brand = result['metadata'].get('brand', 'Unknown')
            answer_parts.append(f"**{brand}**: {result['text'][:300]}...")
        
        answer = "Here's what I found:\n\n" + "\n\n".join(answer_parts)
        
        sources = [
            {
                'text': r['text'],
                'metadata': r['metadata'],
                'relevance': 1.0 - r['distance']
            }
            for r in top_results
        ]
        
        return {
            'answer': answer,
            'sources': sources
        }
