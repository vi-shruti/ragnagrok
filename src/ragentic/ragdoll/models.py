from django.db import models
from django.contrib.postgres.fields import ArrayField
import uuid

class DocumentSource(models.Model):
    """
    Represents the source file containing OpenShift documentation
    """
    source_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    file_path = models.CharField(max_length=500, unique=True)  # Relative path from repo root
    file_name = models.CharField(max_length=255)
    product_type = models.CharField(max_length=100)  # e.g., 'openshift-container-platform', 'rosa', 'microshift'
    content_type = models.CharField(max_length=50)   # 'ASSEMBLY', 'CONCEPT', 'PROCEDURE', 'REFERENCE'
    last_modified = models.DateTimeField()
    file_size = models.IntegerField()
    git_commit_hash = models.CharField(max_length=40, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'document_sources'
        indexes = [
            models.Index(fields=['product_type']),
            models.Index(fields=['content_type']),
            models.Index(fields=['file_path']),
        ]

class DocumentSection(models.Model):
    """
    Represents individual sections/chunks of documentation for RAG processing
    """
    section_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    source = models.ForeignKey(DocumentSource, on_delete=models.CASCADE, related_name='sections')
    
    # Content identification
    doc_id = models.CharField(max_length=200, db_index=True)  # AsciiDoc ID attribute
    title = models.CharField(max_length=500)
    heading_level = models.IntegerField(default=0)  # 0=document title, 1-6=heading levels
    anchor = models.CharField(max_length=200, blank=True, null=True)  # AsciiDoc anchor
    
    # Content
    content = models.TextField()  # Raw AsciiDoc content
    rendered_content = models.TextField(blank=True)  # HTML rendered content for display
    word_count = models.IntegerField(default=0)
    
    # Metadata extracted from AsciiDoc attributes
    context = models.CharField(max_length=200, blank=True, null=True)  # :context: attribute
    description = models.TextField(blank=True, null=True)  # :description: attribute
    keywords = ArrayField(models.CharField(max_length=100), blank=True, default=list)
    
    # Hierarchy and navigation
    parent_section = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True)
    section_order = models.IntegerField(default=0)  # Order within parent
    
    # Version and product information
    product_version = models.CharField(max_length=50, blank=True, null=True)
    applies_to_products = ArrayField(models.CharField(max_length=100), blank=True, default=list)
    
    # Processing metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    embedding_created_at = models.DateTimeField(null=True, blank=True)
    embedding_version = models.CharField(max_length=50, blank=True, null=True)  # Track embedding model version
    
    class Meta:
        db_table = 'document_sections'
        indexes = [
            models.Index(fields=['doc_id']),
            models.Index(fields=['title']),
            models.Index(fields=['heading_level']),
            models.Index(fields=['source', 'section_order']),
            models.Index(fields=['product_version']),
            models.Index(fields=['embedding_created_at']),
        ]
        unique_together = ['source', 'doc_id', 'section_order']

class CrossReference(models.Model):
    """
    Stores cross-references between sections (xref links in AsciiDoc)
    """
    from_section = models.ForeignKey(DocumentSection, on_delete=models.CASCADE, related_name='outgoing_refs')
    to_section = models.ForeignKey(DocumentSection, on_delete=models.CASCADE, related_name='incoming_refs')
    link_text = models.CharField(max_length=300, blank=True)
    reference_type = models.CharField(max_length=50, default='xref')  # 'xref', 'link', 'include'
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'cross_references'
        unique_together = ['from_section', 'to_section', 'reference_type']

class EmbeddingVector(models.Model):
    """
    Stores vector embeddings for semantic search
    Note: In production, you might want to use a specialized vector database
    """
    section = models.OneToOneField(DocumentSection, on_delete=models.CASCADE, related_name='embedding')
    embedding_model = models.CharField(max_length=100)  # e.g., 'sentence-transformers/all-MiniLM-L6-v2'
    embedding_dimension = models.IntegerField()
    
    # Store as binary data for efficiency, or use PostgreSQL vector extension
    embedding_data = models.BinaryField()  # Pickled numpy array
    
    # Metadata for embedding quality and processing
    confidence_score = models.FloatField(null=True, blank=True)
    processing_time = models.FloatField(null=True, blank=True)  # Seconds
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'embedding_vectors'
        indexes = [
            models.Index(fields=['embedding_model']),
            models.Index(fields=['created_at']),
        ]

class QueryLog(models.Model):
    """
    Logs user queries for analytics and system improvement
    """
    query_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    query_text = models.TextField()
    query_embedding = models.BinaryField(null=True, blank=True)  # For semantic caching
    
    # Results
    retrieved_sections = models.ManyToManyField(DocumentSection, through='QueryResult')
    response_text = models.TextField(blank=True)
    response_time = models.FloatField(null=True, blank=True)  # Total processing time
    
    # Context
    session_id = models.CharField(max_length=100, blank=True)
    user_agent = models.CharField(max_length=500, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'query_logs'
        indexes = [
            models.Index(fields=['created_at']),
            models.Index(fields=['session_id']),
        ]

class QueryResult(models.Model):
    """
    Through model for QueryLog and DocumentSection relationship
    """
    query = models.ForeignKey(QueryLog, on_delete=models.CASCADE)
    section = models.ForeignKey(DocumentSection, on_delete=models.CASCADE)
    similarity_score = models.FloatField()
    rank = models.IntegerField()  # Ranking in results
    used_in_response = models.BooleanField(default=False)  # Whether this section was used in final response
    
    class Meta:
        db_table = 'query_results'
        unique_together = ['query', 'section']
        indexes = [
            models.Index(fields=['similarity_score']),
            models.Index(fields=['rank']),
        ]

class ProcessingJob(models.Model):
    """
    Tracks background processing jobs (ingestion, embedding generation, etc.)
    """
    JOB_TYPES = [
        ('ingest', 'Document Ingestion'),
        ('embed', 'Embedding Generation'),
        ('update', 'Content Update'),
        ('reindex', 'Full Reindexing'),
    ]
    
    JOB_STATUSES = [
        ('pending', 'Pending'),
        ('running', 'Running'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    ]
    
    job_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    job_type = models.CharField(max_length=20, choices=JOB_TYPES)
    status = models.CharField(max_length=20, choices=JOB_STATUSES, default='pending')
    
    # Job configuration
    source_path = models.CharField(max_length=500, blank=True)  # For file-based jobs
    parameters = models.JSONField(default=dict, blank=True)  # Job-specific parameters
    
    # Progress tracking
    total_items = models.IntegerField(default=0)
    processed_items = models.IntegerField(default=0)
    failed_items = models.IntegerField(default=0)
    progress_percentage = models.FloatField(default=0.0)
    
    # Timing
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Results and errors
    result_summary = models.JSONField(default=dict, blank=True)
    error_message = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'processing_jobs'
        indexes = [
            models.Index(fields=['job_type', 'status']),
            models.Index(fields=['created_at']),
        ]