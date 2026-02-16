# utils/query_chroma.py - Query processing with ChromaDB integration

import re
import logging
from typing import List, Dict, Optional, Tuple
from datetime import datetime

from django.conf import settings
from django.core.cache import cache
from django.utils import timezone
from transformers import pipeline, AutoTokenizer, AutoModelForCausalLM
import torch

from ragdoll.utils.embed import EmbeddingManager
from ragdoll.models import DocumentSection, QueryLog, QueryResult

logger = logging.getLogger(__name__)

# TextGenerator class remains the same as before
class TextGenerator:
    """
    Handles text generation using small, CPU-friendly models
    (Same implementation as before)
    """
    
    def __init__(self, model_name: str = None):
        self.model_name = model_name or getattr(settings, 'RAG_GENERATOR_MODEL', 'distilgpt2')
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.tokenizer = None
        self.model = None
        self.generator = None
        self._load_model()
    
    def _load_model(self):
        """Load the text generation model

        - **`max_new_tokens`** is generally preferred in retrieval-augmented generation (RAG) systems and conversational applications. It specifies exactly how many additional tokens the model should generate, independent of the input prompt length. This makes your output length more predictable and avoids accidental truncation or excessively short replies when input prompts are long.[1]

        - **`max_length`** instead sets the *total* length (prompt plus generated), which can lead to confusion or issues if prompt lengths vary, as output will shrink for longer prompts.

        ### Recommendation

        - **Use only `max_new_tokens`** for RAG/conversational and controlled text generation tasks. This ensures the model consistently generates the intended amount of new text, regardless of input prompt length.
        - Remove `max_length` from your generation arguments unless you have a very special case where the absolute total length must be capped (such as for API call safety).
        """
        try:
            logger.info(f"Loading text generation model: {self.model_name}")
            
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            self.model = AutoModelForCausalLM.from_pretrained(self.model_name)
            
            if self.tokenizer.pad_token is None:
                self.tokenizer.pad_token = self.tokenizer.eos_token
            
            self.model.to(self.device)

            self.generator = pipeline(
                'text-generation',
                model=self.model,
                tokenizer=self.tokenizer,
                device=0 if self.device.type == 'cuda' else -1,
                do_sample=True,
                temperature=0.7,
                top_p=0.9,
                # max_length=512,
                pad_token_id=self.tokenizer.eos_token_id
            )
            
            logger.info(f"Text generation model loaded on {self.device}")
            
        except Exception as e:
            logger.error(f"Failed to load text generation model: {e}")
            raise
    
    def generate_response(self, prompt: str, max_new_tokens: int = 300) -> str:
        """Generate response using the loaded model"""
        try:
            logger.info(f"Generating response for prompt length: {len(prompt)} characters")
            logger.debug(f"Prompt preview: {prompt[:100]}...")

            prompt = prompt.strip()
            
            if not prompt:
                return "Please provide a valid question."
            
            outputs = self.generator(
                prompt,
                max_new_tokens=max_new_tokens,
                num_return_sequences=1,
                truncation=True,
                return_full_text=False,
                do_sample=True,
                temperature=0.7,
                top_p=0.9,
                pad_token_id=self.tokenizer.eos_token_id
            )

            response = outputs[0]['generated_text'].strip()
            response = self._clean_response(response, prompt)
            
            ############################ For Logging only ############################
            input_tokens = self.tokenizer.encode(prompt, return_tensors="pt")
            logger.debug(f"Input length: {input_tokens.shape[1]} tokens, generating up to {max_new_tokens} new tokens")
            logger.info(f"Generated response length: {len(response)} characters")
            logger.debug(f"Response preview: {response[:100]}...")
            ##########################################################################
            
            return response
            
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            return "I apologize, but I encountered an error while generating a response. Please try rephrasing your question."
    
    def _clean_response(self, response: str, original_prompt: str) -> str:
        """Clean and post-process the generated response"""
        if response.startswith(original_prompt):
            response = response[len(original_prompt):].strip()
        
        sentences = response.split('.')
        if len(sentences) > 1 and len(sentences[-1].strip()) < 10:
            response = '.'.join(sentences[:-1]) + '.'
        
        response = re.sub(r'\n+', ' ', response)
        response = re.sub(r'\s+', ' ', response)
        
        return response.strip()

class SemanticCache:
    """
    Implements semantic caching for similar queries using ChromaDB
    """
    
    def __init__(self, similarity_threshold: float = 0.85, cache_timeout: int = 3600):
        self.similarity_threshold = similarity_threshold
        self.cache_timeout = cache_timeout
        self.embedding_manager = None
    
    def _get_embedding_manager(self):
        """Lazy load embedding manager"""
        if not self.embedding_manager:
            # Use a separate collection for query caching
            self.embedding_manager = EmbeddingManager(collection_name="query_cache")
        return self.embedding_manager
    
    def get_cached_response(self, query: str) -> Optional[Dict]:
        """Check if a similar query exists in cache using ChromaDB"""
        try:
            manager = self._get_embedding_manager()
            
            # Search for similar queries in the query cache collection
            similar_queries = manager.search_similar_sections(query, k=5)
            
            for query_data in similar_queries:
                if query_data['similarity_score'] >= self.similarity_threshold:
                    # Get the actual query log from PostgreSQL
                    try:
                        cached_query = QueryLog.objects.get(
                            query_id=query_data['section']['section_id']
                        )
                        
                        logger.info(f"Cache hit for query similarity: {query_data['similarity_score']:.3f}")
                        return {
                            'response': cached_query.response_text,
                            'similarity': query_data['similarity_score'],
                            'cached_query': cached_query.query_text,
                            'cached_at': cached_query.created_at
                        }
                    except QueryLog.DoesNotExist:
                        continue
            
            return None
            
        except Exception as e:
            logger.error(f"Error checking semantic cache: {e}")
            return None
    
    def cache_response(self, query: str, response: str, query_log: QueryLog):
        """Cache a query-response pair in ChromaDB"""
        try:
            manager = self._get_embedding_manager()
            
            # Generate embedding for the query
            query_embedding, _ = manager.generator.generate_embedding(query)
            
            # Store in ChromaDB query cache collection
            manager.vector_db.add_vectors(
                embeddings=[query_embedding],
                section_ids=[str(query_log.query_id)],
                documents=[query],
                metadatas=[{
                    'query_id': str(query_log.query_id),
                    'query_text': query,
                    'response_text': response[:500],  # Store truncated response
                    'created_at': query_log.created_at.isoformat(),
                    'response_time': query_log.response_time
                }]
            )
            
            logger.info(f"Cached query: {query[:50]}...")
            
        except Exception as e:
            logger.error(f"Error caching response: {e}")

class RAGQueryProcessor:
    """
    Main RAG query processor using ChromaDB for vector search
    """
    
    def __init__(self):
        self.embedding_manager = EmbeddingManager()
        self.text_generator = TextGenerator()
        self.semantic_cache = SemanticCache()
        
        # Configuration
        self.max_context_length = getattr(settings, 'RAG_MAX_CONTEXT_LENGTH', 2000)
        self.min_similarity_score = getattr(settings, 'RAG_MIN_SIMILARITY_SCORE', 0.3)
        self.max_retrieved_sections = getattr(settings, 'RAG_MAX_RETRIEVED_SECTIONS', 5)
    
    def process_query(self, query: str, session_id: Optional[str] = None,
                     use_cache: bool = True) -> Dict:
        """
        Process a user query and return RAG-enhanced response using ChromaDB
        """
        start_time = datetime.now()
        
        # Check semantic cache first
        cached_response = None
        if use_cache:
            cached_response = self.semantic_cache.get_cached_response(query)
            if cached_response:
                return {
                    'response': cached_response['response'],
                    'source': 'cache',
                    'similarity_to_cached': cached_response['similarity'],
                    'cached_query': cached_response['cached_query'],
                    'retrieved_sections': [],
                    'processing_time': (datetime.now() - start_time).total_seconds()
                }
        
        # Retrieve relevant sections using ChromaDB
        retrieved_sections = self.embedding_manager.search_similar_sections(
            query, k=self.max_retrieved_sections
        )

        # Filter by minimum similarity
        retrieved_sections = [
            section for section in retrieved_sections 
            if section['similarity_score'] >= self.min_similarity_score
        ]
        
        if not retrieved_sections:
            response = self._generate_no_context_response(query)
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # Log query
            query_log = self._log_query(query, [], response, processing_time, session_id)
            
            return {
                'response': response,
                'source': 'no_context',
                'retrieved_sections': [],
                'processing_time': processing_time,
                'query_id': str(query_log.query_id)
            }
        
        # Generate contextualized response
        context = self._build_context(retrieved_sections)
        response = self._generate_rag_response(query, context)
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        # Log query
        query_log = self._log_query(query, retrieved_sections, response, 
                                   processing_time, session_id)
        
        # Cache for future similar queries
        if use_cache:
            self.semantic_cache.cache_response(query, response, query_log)
        
        return {
            'response': response,
            'source': 'rag',
            'retrieved_sections': retrieved_sections,
            'processing_time': processing_time,
            'query_id': str(query_log.query_id)
        }
    
    def _build_context(self, retrieved_sections: List[Dict]) -> str:
        """Build context string from retrieved sections"""
        context_parts = []
        current_length = 0
        
        for section_data in retrieved_sections:
            section = section_data['section']
            
            section_context = f"From {section.source.product_type} documentation:\n"
            section_context += f"Title: {section.title}\n"
            section_context += f"Content: {section.content}\n"
            section_context += f"(Similarity: {section_data['similarity_score']:.3f})\n\n"
            
            if current_length + len(section_context) > self.max_context_length:
                remaining_length = self.max_context_length - current_length
                if remaining_length > 200:
                    truncated_content = section.content[:remaining_length-100] + "..."
                    truncated_context = f"From {section.source.product_type} documentation:\n"
                    truncated_context += f"Title: {section.title}\n"
                    truncated_context += f"Content: {truncated_content}\n\n"
                    context_parts.append(truncated_context)
                break
            
            context_parts.append(section_context)
            current_length += len(section_context)
        
        return ''.join(context_parts)
    
    def _generate_rag_response(self, query: str, context: str) -> str:
        """Generate response using retrieved context"""
        prompt = f"""Based on the following OpenShift documentation, please answer the user's question.

        Documentation Context:
        {context}

        User Question: {query}

        Answer: Based on the provided OpenShift documentation,"""
        
        try:
            response = self.text_generator.generate_response(prompt, max_new_tokens=250)
            response = self._postprocess_rag_response(response, query)
            return response
            
        except Exception as e:
            logger.error(f"Error generating RAG response: {e}")
            return self._generate_fallback_response(query, context)
    
    def _generate_no_context_response(self, query: str) -> str:
        """Generate response when no relevant context is found"""
        responses = [
            f"I couldn't find specific information about '{query}' in the OpenShift documentation. Could you try rephrasing your question or being more specific?",
            f"I don't have relevant information about '{query}' in the current OpenShift documentation index. You might want to check the official OpenShift documentation directly.",
            f"No matching documentation was found for '{query}'. Please try a different search term or check if your question relates to OpenShift Container Platform, ROSA, or MicroShift."
        ]
        
        return responses[len(query) % len(responses)]
    
    def _generate_fallback_response(self, query: str, context: str) -> str:
        """Generate fallback response when main generation fails"""
        return f"I found relevant information in the OpenShift documentation, but encountered an issue generating a complete response. The documentation mentions topics related to your query about '{query}'. Please refer to the source sections for detailed information."
    
    def _postprocess_rag_response(self, response: str, query: str) -> str:
        """Post-process and clean up the RAG response"""
        response = response.strip()
        
        if response.lower().startswith(query.lower()):
            response = response[len(query):].strip()
        
        if not response.endswith(('.', '!', '?')) and len(response) > 50:
            response += "."
        
        if len(response.split()) < 10:
            response += " For more detailed information, please refer to the relevant OpenShift documentation sections."
        
        return response
    
    def _log_query(self, query: str, retrieved_sections: List[Dict], 
                   response: str, processing_time: float, 
                   session_id: Optional[str] = None) -> QueryLog:
        """Log query and results to database"""
        try:
            query_log = QueryLog.objects.create(
                query_text=query,
                response_text=response,
                response_time=processing_time,
                session_id=session_id or ''
            )
            
            # Create query results
            for i, section_data in enumerate(retrieved_sections):
                QueryResult.objects.create(
                    query=query_log,
                    section=section_data['section'],
                    similarity_score=section_data['similarity_score'],
                    rank=i + 1,
                    used_in_response=True
                )
            
            return query_log
            
        except Exception as e:
            logger.error(f"Error logging query: {e}")
            return QueryLog(query_text=query, response_text=response)

# Question templates remain the same
class QuestionTemplates:
    """Pre-built question templates for common OpenShift queries"""
    
    TEMPLATES = {
        'installation': [
            "How do I install OpenShift Container Platform?",
            "What are the system requirements for OpenShift installation?",
            "How to install OpenShift on AWS?",
            "What is the difference between UPI and IPI installation?"
        ],
        'operators': [
            "How do I install an operator in OpenShift?",
            "What is the Operator Lifecycle Manager?",
            "How to manage operator subscriptions?",
            "How to create a custom operator?"
        ],
        'networking': [
            "How does OpenShift networking work?",
            "How to configure OpenShift SDN?",
            "What is the difference between OVN-Kubernetes and OpenShift SDN?",
            "How to configure ingress in OpenShift?"
        ],
        'storage': [
            "How to configure persistent storage in OpenShift?",
            "What storage classes are available in OpenShift?",
            "How to use OpenShift Data Foundation?",
            "How to backup and restore OpenShift applications?"
        ],
        'security': [
            "How to configure RBAC in OpenShift?",
            "What are Security Context Constraints?",
            "How to implement network policies in OpenShift?",
            "How to scan images for vulnerabilities?"
        ],
        'troubleshooting': [
            "How to troubleshoot pod startup issues?",
            "How to debug network connectivity problems?",
            "How to check cluster health?",
            "How to analyze cluster logs?"
        ]
    }
    
    @classmethod
    def get_all_templates(cls) -> Dict[str, List[str]]:
        return cls.TEMPLATES
    
    @classmethod
    def get_flat_list(cls) -> List[str]:
        questions = []
        for category_questions in cls.TEMPLATES.values():
            questions.extend(category_questions)
        return questions