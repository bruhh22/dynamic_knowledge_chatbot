# Vector Store Manager for Dynamic Knowledge Base
import uuid
from typing import List, Dict, Any, Optional, Union, Tuple
from datetime import datetime
import json
import numpy as np
from pathlib import Path

import chromadb
from chromadb.utils import embedding_functions
from langchain.docstore.document import Document as LangchainDocument
from sentence_transformers import SentenceTransformer
from loguru import logger

from config import config

class VectorStore:
    """Manages vector database operations for the dynamic knowledge base"""
    
    def __init__(self):
        self.client = None
        self.collection = None
        self.embedding_function = None
        self.model = None
        self._initialize_database()
    
    def _initialize_database(self):
        """Initialize ChromaDB client and collection"""
        try:
            # Initialize ChromaDB client
            if config.IS_COLAB:
                # For Colab, use persistent client with Google Drive backup
                self.client = chromadb.PersistentClient(path=config.CHROMA_DB_PATH)
            else:
                # For local development
                self.client = chromadb.PersistentClient(path=config.CHROMA_DB_PATH)
            
            # Set up embedding function
            self.embedding_function = embedding_functions.SentenceTransformerEmbeddingFunction(
                model_name=config.EMBEDDING_MODEL
            )
            
            # Initialize SentenceTransformer model for direct use
            self.model = SentenceTransformer(config.EMBEDDING_MODEL)
            
            # Create or get collection
            try:
                self.collection = self.client.get_collection(
                    name=config.COLLECTION_NAME,
                    embedding_function=self.embedding_function
                )
                logger.info(f"Loaded existing collection: {config.COLLECTION_NAME}")
            except:
                self.collection = self.client.create_collection(
                    name=config.COLLECTION_NAME,
                    embedding_function=self.embedding_function,
                    metadata={"hnsw:space": "cosine"}
                )
                logger.info(f"Created new collection: {config.COLLECTION_NAME}")
                
        except Exception as e:
            logger.error(f"Error initializing vector database: {e}")
            raise
    
    def add_documents(self, documents: List[LangchainDocument]) -> bool:
        """Add documents to the vector database"""
        if not documents:
            logger.warning("No documents to add")
            return False
        
        try:
            # Prepare data for ChromaDB
            ids = []
            texts = []
            metadatas = []
            
            for doc in documents:
                # Generate unique ID
                doc_id = str(uuid.uuid4())
                ids.append(doc_id)
                texts.append(doc.page_content)
                
                # Prepare metadata
                metadata = doc.metadata.copy()
                metadata['added_at'] = datetime.now().isoformat()
                metadata['doc_id'] = doc_id
                
                # ChromaDB requires metadata values to be strings, ints, or floats
                clean_metadata = self._clean_metadata(metadata)
                metadatas.append(clean_metadata)
            
            # Add to collection
            self.collection.add(
                documents=texts,
                metadatas=metadatas,
                ids=ids
            )
            
            logger.info(f"Successfully added {len(documents)} documents to vector database")
            return True
            
        except Exception as e:
            logger.error(f"Error adding documents to vector database: {e}")
            return False
    
    def _clean_metadata(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Clean metadata to ensure compatibility with ChromaDB"""
        clean_metadata = {}
        
        for key, value in metadata.items():
            if isinstance(value, (str, int, float)):
                clean_metadata[key] = value
            elif isinstance(value, bool):
                clean_metadata[key] = str(value)
            elif value is None:
                clean_metadata[key] = "None"
            else:
                clean_metadata[key] = str(value)
        
        return clean_metadata
    
    def search_similar(self, query: str, n_results: int = None) -> List[Dict[str, Any]]:
        """Search for similar documents"""
        if n_results is None:
            n_results = config.MAX_SEARCH_RESULTS
        
        try:
            results = self.collection.query(
                query_texts=[query],
                n_results=n_results,
                include=['documents', 'metadatas', 'distances']
            )
            
            # Format results
            formatted_results = []
            if results['documents'] and results['documents'][0]:
                for i in range(len(results['documents'][0])):
                    formatted_results.append({
                        'content': results['documents'][0][i],
                        'metadata': results['metadatas'][0][i],
                        'similarity_score': 1 - results['distances'][0][i],  # Convert distance to similarity
                        'id': results['ids'][0][i] if 'ids' in results else None
                    })
            
            # Filter by similarity threshold
            filtered_results = [
                result for result in formatted_results
                if result['similarity_score'] >= config.SIMILARITY_THRESHOLD
            ]
            
            logger.info(f"Found {len(filtered_results)} similar documents for query: {query[:50]}...")
            return filtered_results
            
        except Exception as e:
            logger.error(f"Error searching for similar documents: {e}")
            return []
    
    def update_document(self, doc_id: str, content: str, metadata: Dict[str, Any]) -> bool:
        """Update an existing document"""
        try:
            clean_metadata = self._clean_metadata(metadata)
            clean_metadata['updated_at'] = datetime.now().isoformat()
            
            self.collection.update(
                ids=[doc_id],
                documents=[content],
                metadatas=[clean_metadata]
            )
            
            logger.info(f"Successfully updated document: {doc_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error updating document {doc_id}: {e}")
            return False
    
    def delete_document(self, doc_id: str) -> bool:
        """Delete a document from the vector database"""
        try:
            self.collection.delete(ids=[doc_id])
            logger.info(f"Successfully deleted document: {doc_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting document {doc_id}: {e}")
            return False
    
    def delete_documents_by_source(self, source: str) -> int:
        """Delete all documents from a specific source"""
        try:
            # Query documents by source
            results = self.collection.get(
                where={"source": source},
                include=['metadatas']
            )
            
            if results['ids']:
                self.collection.delete(ids=results['ids'])
                logger.info(f"Deleted {len(results['ids'])} documents from source: {source}")
                return len(results['ids'])
            
            return 0
            
        except Exception as e:
            logger.error(f"Error deleting documents from source {source}: {e}")
            return 0
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """Get statistics about the collection"""
        try:
            count = self.collection.count()
            
            # Get sample documents to analyze
            sample_results = self.collection.peek(limit=min(100, count))
            
            sources = set()
            file_types = set()
            
            if sample_results['metadatas']:
                for metadata in sample_results['metadatas']:
                    if 'source' in metadata:
                        sources.add(metadata['source'])
                    if 'file_type' in metadata:
                        file_types.add(metadata['file_type'])
            
            return {
                'total_documents': count,
                'unique_sources': len(sources),
                'file_types': list(file_types),
                'collection_name': config.COLLECTION_NAME,
                'embedding_model': config.EMBEDDING_MODEL,
                'database_path': config.CHROMA_DB_PATH
            }
            
        except Exception as e:
            logger.error(f"Error getting collection stats: {e}")
            return {}
    
    def check_duplicate_content(self, content: str, threshold: float = 0.95) -> Optional[Dict[str, Any]]:
        """Check if similar content already exists in the database"""
        try:
            results = self.collection.query(
                query_texts=[content],
                n_results=1,
                include=['documents', 'metadatas', 'distances']
            )
            
            if results['documents'] and results['documents'][0]:
                similarity_score = 1 - results['distances'][0][0]
                
                if similarity_score >= threshold:
                    return {
                        'content': results['documents'][0][0],
                        'metadata': results['metadatas'][0][0],
                        'similarity_score': similarity_score,
                        'id': results['ids'][0][0] if 'ids' in results else None
                    }
            
            return None
            
        except Exception as e:
            logger.error(f"Error checking for duplicate content: {e}")
            return None
    
    def backup_database(self, backup_path: Optional[str] = None) -> bool:
        """Backup the vector database"""
        try:
            if backup_path is None:
                backup_path = config.BASE_DIR / f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            backup_path = Path(backup_path)
            backup_path.mkdir(parents=True, exist_ok=True)
            
            # Export all documents
            all_results = self.collection.get(include=['documents', 'metadatas', 'embeddings'])
            
            backup_data = {
                'collection_name': config.COLLECTION_NAME,
                'backup_date': datetime.now().isoformat(),
                'embedding_model': config.EMBEDDING_MODEL,
                'documents': all_results['documents'],
                'metadatas': all_results['metadatas'],
                'ids': all_results['ids']
            }
            
            # Save to JSON file
            backup_file = backup_path / 'vector_database_backup.json'
            with open(backup_file, 'w', encoding='utf-8') as f:
                json.dump(backup_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Successfully backed up database to: {backup_file}")
            
            # If in Colab, also backup to Google Drive
            if config.IS_COLAB and config.DRIVE_MOUNT:
                drive_backup_path = config.DRIVE_MOUNT / f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                drive_backup_path.mkdir(parents=True, exist_ok=True)
                
                import shutil
                shutil.copy2(backup_file, drive_backup_path / 'vector_database_backup.json')
                logger.info(f"Also backed up to Google Drive: {drive_backup_path}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error backing up database: {e}")
            return False
    
    def restore_database(self, backup_file: str) -> bool:
        """Restore the vector database from backup"""
        try:
            backup_file = Path(backup_file)
            
            if not backup_file.exists():
                logger.error(f"Backup file not found: {backup_file}")
                return False
            
            with open(backup_file, 'r', encoding='utf-8') as f:
                backup_data = json.load(f)
            
            # Clear existing collection
            self.collection.delete(ids=self.collection.get()['ids'])
            
            # Restore documents
            if backup_data['documents']:
                self.collection.add(
                    documents=backup_data['documents'],
                    metadatas=backup_data['metadatas'],
                    ids=backup_data['ids']
                )
            
            logger.info(f"Successfully restored database from: {backup_file}")
            return True
            
        except Exception as e:
            logger.error(f"Error restoring database: {e}")
            return False
    
    def get_recent_documents(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recently added documents"""
        try:
            results = self.collection.get(
                limit=limit,
                include=['documents', 'metadatas']
            )
            
            documents = []
            if results['documents']:
                for i, doc in enumerate(results['documents']):
                    documents.append({
                        'content': doc[:200] + "..." if len(doc) > 200 else doc,
                        'metadata': results['metadatas'][i],
                        'id': results['ids'][i]
                    })
            
            # Sort by added_at if available
            documents.sort(
                key=lambda x: x['metadata'].get('added_at', ''),
                reverse=True
            )
            
            return documents
            
        except Exception as e:
            logger.error(f"Error getting recent documents: {e}")
            return []

# Create global instance
vector_store = VectorStore()