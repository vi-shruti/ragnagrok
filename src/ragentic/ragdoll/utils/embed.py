# utils/embed_chroma.py - Chroma-based embedding and vector storage for RAG system

import pickle
import uuid
import logging
from typing import List, Dict, Optional, Tuple, Union
from datetime import datetime
from pathlib import Path

import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions
from sentence_transformers import SentenceTransformer
from django.conf import settings
from django.utils import timezone
from django.db import transaction, models
from django.core.cache import cache

from ragdoll.models import DocumentSection, EmbeddingVector, ProcessingJob

logger = logging.getLogger(__name__)

class EmbeddingGenerator:
    """
    Generates embeddings for document sections using sentence-transformers
    (Same as before, no changes needed)
    """
    
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        self.model_name = model_name
        self.model = None
        self.embedding_dimension = None
        self._load_model()
    
    def _load_model(self):
        """Load the sentence transformer model"""
        try:
            logger.info(f"Loading embedding model: {self.model_name}")
            self.model = SentenceTransformer(self.model_name)
            
            # Get embedding dimension
            test_embedding = self.model.encode(["test"])
            self.embedding_dimension = test_embedding.shape[1]
            
            logger.info(f"Model loaded. Embedding dimension: {self.embedding_dimension}")
            
        except Exception as e:
            logger.error(f"Failed to load embedding model {self.model_name}: {e}")
            raise
    
    def generate_embedding(self, text: str) -> Tuple[List[float], float]:
        """Generate embedding for a single text"""
        if not self.model:
            raise RuntimeError("Model not loaded")
            
        # Clean and prepare text
        cleaned_text = self._clean_text(text)
        
        # Generate embedding
        start_time = datetime.now()
        embedding = self.model.encode([cleaned_text])[0]
        processing_time = (datetime.now() - start_time).total_seconds()
        
        # Convert to list for Chroma compatibility
        return embedding.tolist(), processing_time
    
    def generate_embeddings_batch(self, texts: List[str], batch_size: int = 32) -> Tuple[List[List[float]], List[float]]:
        """Generate embeddings for multiple texts in batches"""
        if not self.model:
            raise RuntimeError("Model not loaded")
        
        # Clean texts
        cleaned_texts = [self._clean_text(text) for text in texts]
        
        # Generate embeddings in batches
        all_embeddings = []
        processing_times = []
        
        for i in range(0, len(cleaned_texts), batch_size):
            batch_texts = cleaned_texts[i:i + batch_size]
            
            start_time = datetime.now()
            batch_embeddings = self.model.encode(batch_texts)
            batch_time = (datetime.now() - start_time).total_seconds()
            
            # Convert to list of lists for Chroma
            batch_embeddings_list = [emb.tolist() for emb in batch_embeddings]
            all_embeddings.extend(batch_embeddings_list)
            processing_times.extend([batch_time / len(batch_texts)] * len(batch_texts))
        
        return all_embeddings, processing_times
    
    def _clean_text(self, text: str) -> str:
        """Clean and prepare text for embedding (same as before)"""
        import re
        
        # Remove common AsciiDoc patterns
        text = re.sub(r'^\[.*?\]$', '', text, flags=re.MULTILINE)
        text = re.sub(r'^=+\s*', '', text, flags=re.MULTILINE)
        text = re.sub(r'xref:[^\[]+\[[^\]]*\]', '', text)
        text = re.sub(r'link:[^\[]+\[[^\]]*\]', '', text)
        text = re.sub(r'image:[^\[]+\[[^\]]*\]', '', text)
        text = re.sub(r'include::[^\[]+\[[^\]]*\]', '', text)
        
        # Remove excessive whitespace
        text = re.sub(r'\n\s*\n', '\n\n', text)
        text = re.sub(r' +', ' ', text)
        
        return text.strip()

class ChromaVectorDatabase:
    """
    Manages vector storage and similarity search using ChromaDB
    """
    
    def __init__(self, collection_name: str = "openshift_docs", persist_directory: str = None):
        """
        Initialize ChromaDB client and collection
        
        Args:
            collection_name: Name of the collection
            persist_directory: Directory to persist the database
        """
        self.collection_name = collection_name
        self.persist_directory = persist_directory or str(
            getattr(settings, 'RAG_CHROMA_PERSIST_DIR', Path(settings.DATA_DIR) / 'data' / 'chroma')
        )
        
        # Ensure persist directory exists
        Path(self.persist_directory).mkdir(parents=True, exist_ok=True)
        
        # Initialize ChromaDB client
        self.client = chromadb.PersistentClient(
            path=self.persist_directory,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # Get or create collection
        self.collection = self._get_or_create_collection()
        
        logger.info(f"ChromaDB initialized with collection '{collection_name}' at {self.persist_directory}")
    
    def _get_or_create_collection(self):
        """Get existing collection or create new one"""
        try:
            # Try to get existing collection
            collection = self.client.get_collection(name=self.collection_name)
            logger.info(f"Using existing collection '{self.collection_name}' with {collection.count()} documents")
            return collection
        except Exception:
            # Create new collection
            collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"description": "OpenShift documentation sections for RAG"}
            )
            logger.info(f"Created new collection '{self.collection_name}'")
            return collection
    
    def add_vectors(self, embeddings: List[List[float]], section_ids: List[str], 
                   documents: List[str], metadatas: List[Dict] = None):
        """Add vectors to the collection"""
        if len(embeddings) != len(section_ids) or len(embeddings) != len(documents):
            raise ValueError("Number of embeddings, section IDs, and documents must match")
        
        # Convert section IDs to strings (Chroma requirement)
        ids = [str(section_id) for section_id in section_ids]
        
        # Prepare metadata
        if metadatas is None:
            metadatas = [{"section_id": section_id} for section_id in section_ids]
        
        try:
            # Add to collection
            self.collection.add(
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            
            logger.info(f"Added {len(embeddings)} vectors to collection")
            
        except Exception as e:
            logger.error(f"Error adding vectors to ChromaDB: {e}")
            raise
    
    def search(self, query_embedding: List[float], k: int = 10) -> Tuple[List[str], List[float]]:
        """Search for similar vectors"""
        try:
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=min(k, self.collection.count())
            )
            
            if not results['ids'] or not results['ids'][0]:
                return [], []
            
            # Extract results
            section_ids = results['ids'][0]
            distances = results['distances'][0]
            
            # Convert distances to similarity scores (Chroma uses L2 distance by default)
            # For cosine similarity, use: similarity = 1 - (distance / 2)
            similarities = [1 - (dist / 2) for dist in distances]
            
            return section_ids, similarities
            
        except Exception as e:
            logger.error(f"Error searching ChromaDB: {e}")
            return [], []
    
    def update_vectors(self, section_ids: List[str], embeddings: List[List[float]], 
                      documents: List[str], metadatas: List[Dict] = None):
        """Update existing vectors"""
        ids = [str(section_id) for section_id in section_ids]
        
        if metadatas is None:
            metadatas = [{"section_id": section_id} for section_id in section_ids]
        
        try:
            self.collection.update(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas
            )
            logger.info(f"Updated {len(embeddings)} vectors in collection")
        except Exception as e:
            logger.error(f"Error updating vectors in ChromaDB: {e}")
            raise
    
    def delete_vectors(self, section_ids: List[str]):
        """Delete vectors by section IDs"""
        ids = [str(section_id) for section_id in section_ids]
        
        try:
            self.collection.delete(ids=ids)
            logger.info(f"Deleted {len(ids)} vectors from collection")
        except Exception as e:
            logger.error(f"Error deleting vectors from ChromaDB: {e}")
            raise
    
    def get_collection_info(self) -> Dict:
        """Get information about the collection"""
        try:
            count = self.collection.count()
            return {
                'name': self.collection_name,
                'count': count,
                'persist_directory': self.persist_directory
            }
        except Exception as e:
            logger.error(f"Error getting collection info: {e}")
            return {}
    
    def reset_collection(self):
        """Reset (clear) the collection"""
        try:
            self.client.delete_collection(name=self.collection_name)
            self.collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"description": "OpenShift documentation sections for RAG"}
            )
            logger.info(f"Reset collection '{self.collection_name}'")
        except Exception as e:
            logger.error(f"Error resetting collection: {e}")
            raise

class EmbeddingManager:
    """
    High-level manager for embedding operations using ChromaDB
    """
    
    def __init__(self, model_name: str = None, collection_name: str = "openshift_docs"):
        self.model_name = model_name or getattr(settings, 'RAG_EMBEDDING_MODEL', 
                                               'sentence-transformers/all-MiniLM-L6-v2')
        self.generator = EmbeddingGenerator(self.model_name)
        self.collection_name = collection_name
        
        # Initialize ChromaDB
        self.vector_db = ChromaVectorDatabase(collection_name=collection_name)
        
        logger.info(f"EmbeddingManager initialized with model {self.model_name}")
    
    def generate_embeddings_for_sections(self, section_ids: List[str] = None, 
                                       batch_size: int = 32, force_regenerate: bool = False) -> Dict:
        """Generate embeddings for document sections"""
        # Get sections to process
        queryset = DocumentSection.objects.select_related('source')
        
        if section_ids:
            queryset = queryset.filter(section_id__in=section_ids)
        elif not force_regenerate:
            # Only process sections without embeddings or with outdated embeddings
            queryset = queryset.filter(
                models.Q(embedding__isnull=True) |
                ~models.Q(embedding__embedding_model=self.model_name)
            )

            # # ALTERNAIVE: Get sections without embeddings OR with different model
            # queryset = queryset.filter(
            #     models.Q(embedding__isnull=True)
            # ).union(
            #     queryset.exclude(
            #         embedding__embedding_model=self.model_name
            #     ).exclude(embedding__isnull=True)
            # )

        
        sections = list(queryset)
        
        if not sections:
            logger.info("No sections to process")
            return {'processed': 0, 'errors': 0}
        
        logger.info(f"Processing {len(sections)} sections")
        
        results = {'processed': 0, 'errors': 0, 'section_ids': []}
        
        # Process in batches
        for i in range(0, len(sections), batch_size):
            batch_sections = sections[i:i + batch_size]
            
            try:
                # Prepare texts (combine title and content)
                texts = []
                documents = []  # Full text for ChromaDB storage
                metadatas = []
                section_ids_batch = []
                
                for section in batch_sections:
                    text = f"{section.title}\n\n{section.content}"
                    texts.append(text)
                    documents.append(text)  # Store full text in ChromaDB
                    
                    metadatas.append({
                        'section_id': str(section.section_id),
                        'title': section.title,
                        'product_type': section.source.product_type,
                        'source_path': section.source.file_path,
                        'heading_level': section.heading_level,
                        'word_count': section.word_count
                    })
                    
                    section_ids_batch.append(str(section.section_id))
                
                # Generate embeddings
                embeddings, processing_times = self.generator.generate_embeddings_batch(texts, batch_size)
                
                # Save to database (PostgreSQL) and ChromaDB
                with transaction.atomic():
                    for j, section in enumerate(batch_sections):
                        # Delete existing embedding
                        EmbeddingVector.objects.filter(section=section).delete()
                        
                        # Create new embedding record in PostgreSQL
                        embedding_data = pickle.dumps(embeddings[j])
                        
                        EmbeddingVector.objects.create(
                            section=section,
                            embedding_model=self.model_name,
                            embedding_dimension=self.generator.embedding_dimension,
                            embedding_data=embedding_data,
                            processing_time=processing_times[j]
                        )
                        
                        # Update section timestamp
                        section.embedding_created_at = timezone.now()
                        section.embedding_version = self.model_name
                        section.save(update_fields=['embedding_created_at', 'embedding_version'])
                        
                        results['section_ids'].append(str(section.section_id))
                
                # Add to ChromaDB
                self.vector_db.add_vectors(
                    embeddings=embeddings,
                    section_ids=section_ids_batch,
                    documents=documents,
                    metadatas=metadatas
                )
                
                results['processed'] += len(batch_sections)
                logger.info(f"Processed batch {i//batch_size + 1}/{(len(sections) + batch_size - 1)//batch_size}")
                
            except Exception as e:
                logger.error(f"Error processing batch starting at {i}: {e}")
                results['errors'] += len(batch_sections)
        
        return results
    
    def rebuild_vector_index(self) -> Dict:
        """Rebuild the entire ChromaDB vector index"""
        logger.info("Rebuilding ChromaDB vector index")
        
        # Reset the collection
        self.vector_db.reset_collection()
        
        # Get all sections with embeddings
        embeddings_qs = EmbeddingVector.objects.select_related('section__source').filter(
            embedding_model=self.model_name
        )
        
        if not embeddings_qs.exists():
            logger.warning("No embeddings found for current model")
            return {'indexed_vectors': 0}
        
        # Load embeddings in batches
        batch_size = 1000
        total_processed = 0
        
        for i in range(0, embeddings_qs.count(), batch_size):
            batch = embeddings_qs[i:i + batch_size]
            
            embeddings = []
            section_ids = []
            documents = []
            metadatas = []
            
            for embedding_obj in batch:
                section = embedding_obj.section
                
                # Unpickle embedding
                embedding_vector = pickle.loads(embedding_obj.embedding_data)
                embeddings.append(embedding_vector)
                section_ids.append(str(section.section_id))
                
                # Prepare document text and metadata
                document_text = f"{section.title}\n\n{section.content}"
                documents.append(document_text)
                
                metadatas.append({
                    'section_id': str(section.section_id),
                    'title': section.title,
                    'product_type': section.source.product_type,
                    'source_path': section.source.file_path,
                    'heading_level': section.heading_level,
                    'word_count': section.word_count
                })
            
            # Add to ChromaDB
            self.vector_db.add_vectors(
                embeddings=embeddings,
                section_ids=section_ids,
                documents=documents,
                metadatas=metadatas
            )
            
            total_processed += len(embeddings)
            logger.info(f"Indexed {total_processed} vectors")
        
        return {'indexed_vectors': total_processed}
    
    def search_similar_sections(self, query: str, k: int = 10) -> List[Dict]:
        """Search for sections similar to query"""
        # Generate query embedding
        query_embedding, _ = self.generator.generate_embedding(query)
        
        # Search in ChromaDB
        section_ids, scores = self.vector_db.search(query_embedding, k)
        
        if not section_ids:
            return []
        
        # Convert string IDs back to UUIDs and get section details
        section_uuids = []
        for section_id in section_ids:
            try:
                section_uuids.append(uuid.UUID(section_id))
            except ValueError:
                logger.warning(f"Invalid UUID format: {section_id}")
                continue
        
        # Get section details from PostgreSQL
        sections = DocumentSection.objects.select_related('source').filter(
            section_id__in=section_uuids
        )
        
        # Create results with scores
        section_dict = {str(s.section_id): s for s in sections}
        
        results = []
        for section_id, score in zip(section_ids, scores):
            if section_id in section_dict:
                section = section_dict[section_id]
                results.append({
                    'section': section,
                    'similarity_score': score,
                    'title': section.title,
                    'content_preview': section.content[:200] + '...' if len(section.content) > 200 else section.content,
                    'source_path': section.source.file_path,
                    'product_type': section.source.product_type
                })
        
        return results
    
    def get_collection_stats(self) -> Dict:
        """Get statistics about the ChromaDB collection"""
        return self.vector_db.get_collection_info()

# Celery tasks for asynchronous embedding generation (updated for ChromaDB)
from celery import shared_task

@shared_task(bind=True)
def generate_embeddings_task(self, section_ids: List[str] = None):
    """Celery task for generating embeddings with ChromaDB"""
    job = ProcessingJob.objects.create(
        job_id=self.request.id,
        job_type='embed',
        status='running',
        started_at=timezone.now(),
        parameters={'section_ids': section_ids}
    )
    
    try:
        manager = EmbeddingManager()
        results = manager.generate_embeddings_for_sections(section_ids)
        
        job.status = 'completed'
        job.completed_at = timezone.now()
        job.result_summary = results
        job.processed_items = results['processed']
        job.failed_items = results['errors']
        job.progress_percentage = 100.0
        job.save()
        
        return results
        
    except Exception as e:
        logger.error(f"Embedding generation task failed: {e}")
        job.status = 'failed'
        job.error_message = str(e)
        job.completed_at = timezone.now()
        job.save()
        raise

@shared_task(bind=True)
def rebuild_vector_index_task(self):
    """Celery task for rebuilding ChromaDB vector index"""
    job = ProcessingJob.objects.create(
        job_id=self.request.id,
        job_type='reindex',
        status='running',
        started_at=timezone.now()
    )
    
    try:
        manager = EmbeddingManager()
        results = manager.rebuild_vector_index()
        
        job.status = 'completed'
        job.completed_at = timezone.now()
        job.result_summary = results
        job.progress_percentage = 100.0
        job.save()
        
        return results
        
    except Exception as e:
        logger.error(f"Vector index rebuild task failed: {e}")
        job.status = 'failed'
        job.error_message = str(e)
        job.completed_at = timezone.now()
        job.save()
        raise