"""
Vector store module using ChromaDB for persistent vector storage.
Based on working-demo implementation with brand-scoped collections.
"""
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Optional
from pathlib import Path
import logging
import hashlib
import json
from datetime import datetime

from config.default import settings, CHROMA_DIR

logger = logging.getLogger(__name__)


class VectorStore:
    """ChromaDB-based vector store with brand-scoped collections."""
    
    def __init__(self, persist_directory: str = None):
        """
        Initialize the vector store.
        
        Args:
            persist_directory: Directory for persistent storage
        """
        if persist_directory is None:
            persist_directory = str(CHROMA_DIR)
        
        self.persist_directory = Path(persist_directory)
        self.persist_directory.mkdir(parents=True, exist_ok=True)
        
        # Initialize ChromaDB client
        self.client = chromadb.PersistentClient(
            path=str(self.persist_directory),
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # Initialize embedding model
        logger.info(f"Loading embedding model: {settings.EMBEDDING_MODEL}")
        self.embedding_model = SentenceTransformer(settings.EMBEDDING_MODEL)
        
        # Metadata file for tracking collections
        self.metadata_file = self.persist_directory / "metadata.json"
        self.metadata = self._load_metadata()
    
    def _load_metadata(self) -> dict:
        """Load metadata from file."""
        if self.metadata_file.exists():
            try:
                with open(self.metadata_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Error loading metadata: {e}")
                return {}
        return {}
    
    def _save_metadata(self):
        """Save metadata to file."""
        try:
            with open(self.metadata_file, 'w') as f:
                json.dump(self.metadata, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving metadata: {e}")
    
    def _get_collection_name(self, brand: str) -> str:
        """
        Get sanitized collection name for a brand.
        
        Args:
            brand: Brand name
            
        Returns:
            Sanitized collection name
        """
        # Sanitize brand name for collection naming
        sanitized = brand.lower().replace(' ', '_').replace('-', '_')
        sanitized = ''.join(c for c in sanitized if c.isalnum() or c == '_')
        
        # Ensure it starts with a letter
        if not sanitized[0].isalpha():
            sanitized = 'brand_' + sanitized
        
        # Truncate if too long
        if len(sanitized) > 63:
            sanitized = sanitized[:63]
        
        # Ensure minimum length
        if len(sanitized) < 3:
            sanitized = sanitized + '_collection'
        
        return sanitized
    
    def add_documents(self, brand: str, documents: List[Dict[str, str]]):
        """
        Add documents to the vector store for a specific brand.
        
        Args:
            brand: Brand name
            documents: List of document dicts with 'text' key
        """
        if not documents:
            logger.warning(f"No documents to add for brand: {brand}")
            return
        
        collection_name = self._get_collection_name(brand)
        
        try:
            # Get or create collection
            collection = self.client.get_or_create_collection(
                name=collection_name,
                metadata={"brand": brand}
            )
            
            # Prepare documents
            texts = [doc['text'] for doc in documents]
            
            # Generate embeddings
            logger.info(f"Generating embeddings for {len(texts)} documents...")
            embeddings = self.embedding_model.encode(texts, show_progress_bar=True)
            
            ids = []
            metadatas = []
            for i, doc in enumerate(documents):
                text_hash = hashlib.md5(doc['text'].encode()).hexdigest()
                doc_id = f"{brand}_{text_hash}_{i}"
                ids.append(doc_id)
                
                metadata = {
                    'brand': brand,
                    'chunk_id': doc.get('chunk_id', 0),
                    'total_chunks': doc.get('total_chunks', 1),
                }
                metadatas.append(metadata)
            
            # Add to collection
            collection.add(
                embeddings=embeddings.tolist(),
                documents=texts,
                metadatas=metadatas,
                ids=ids
            )
            
            # Update metadata
            if brand not in self.metadata:
                self.metadata[brand] = {
                    'collection_name': collection_name,
                    'created_at': datetime.now().isoformat(),
                }
            
            self.metadata[brand].update({
                'last_ingested_at': datetime.now().isoformat(),
                'total_documents': collection.count(),
            })
            self._save_metadata()
            
            logger.info(f"Added {len(documents)} documents to collection '{collection_name}'")
        
        except Exception as e:
            logger.error(f"Error adding documents for brand {brand}: {e}")
            raise
    
    def query(self, brand: str, query_text: str, k: int = None) -> List[Dict]:
        """
        Query the vector store for a specific brand.
        
        Args:
            brand: Brand name
            query_text: Query text
            k: Number of results to return
            
        Returns:
            List of result dicts with 'text', 'metadata', and 'distance' keys
        """
        if k is None:
            k = settings.K_RETRIEVAL
        
        collection_name = self._get_collection_name(brand)
        
        try:
            # Get collection
            collection = self.client.get_collection(name=collection_name)
            
            # Generate query embedding
            query_embedding = self.embedding_model.encode([query_text])[0]
            
            # Query
            results = collection.query(
                query_embeddings=[query_embedding.tolist()],
                n_results=k
            )
            
            # Format results
            formatted_results = []
            if results['documents'] and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    formatted_results.append({
                        'text': doc,
                        'metadata': results['metadatas'][0][i] if results['metadatas'] else {},
                        'distance': results['distances'][0][i] if results['distances'] else 0.0
                    })
            
            logger.info(f"Retrieved {len(formatted_results)} results for brand '{brand}'")
            return formatted_results
        
        except Exception as e:
            logger.error(f"Error querying brand {brand}: {e}")
            return []
    
    def get_all_brands(self) -> List[str]:
        """Get list of all brands in the vector store."""
        return list(self.metadata.keys())
    
    def get_brand_stats(self, brand: str) -> Dict:
        """Get statistics for a specific brand."""
        if brand not in self.metadata:
            return {}
        
        collection_name = self._get_collection_name(brand)
        
        try:
            collection = self.client.get_collection(name=collection_name)
            count = collection.count()
            
            stats = {
                'brand': brand,
                'collection_name': collection_name,
                'total_documents': count,
                'created_at': self.metadata[brand].get('created_at', 'Unknown'),
                'last_ingested_at': self.metadata[brand].get('last_ingested_at', 'Unknown'),
            }
            
            return stats
        
        except Exception as e:
            logger.error(f"Error getting stats for brand {brand}: {e}")
            return {}
    
    def get_all_stats(self) -> List[Dict]:
        """Get statistics for all brands."""
        stats = []
        for brand in self.get_all_brands():
            brand_stats = self.get_brand_stats(brand)
            if brand_stats:
                stats.append(brand_stats)
        return stats
    
    def clear_brand(self, brand: str):
        """Clear all data for a specific brand."""
        collection_name = self._get_collection_name(brand)
        
        try:
            self.client.delete_collection(name=collection_name)
            if brand in self.metadata:
                del self.metadata[brand]
                self._save_metadata()
            logger.info(f"Cleared data for brand: {brand}")
        except Exception as e:
            logger.error(f"Error clearing brand {brand}: {e}")
    
    def clear_all(self):
        """Clear all data from the vector store."""
        try:
            collections = self.client.list_collections()
            for collection in collections:
                self.client.delete_collection(name=collection.name)
            
            self.metadata = {}
            self._save_metadata()
            
            logger.info("Cleared all data from vector store")
        except Exception as e:
            logger.error(f"Error clearing all data: {e}")
