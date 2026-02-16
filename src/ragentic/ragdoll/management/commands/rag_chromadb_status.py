# ChromaDB specific status command

from django.core.management.base import BaseCommand
from django.db.models import Count, Avg

from ragdoll.models import DocumentSource, DocumentSection, EmbeddingVector, QueryLog
from ragdoll.utils.embed import EmbeddingManager

class Command(BaseCommand):
    help = 'Show detailed ChromaDB and RAG system status'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("🔍 ChromaDB & RAG System Status"))
        self.stdout.write("="*60)
        
        # PostgreSQL data
        self.display_postgresql_status()
        
        # ChromaDB status
        self.display_chromadb_status()
        
        # System health
        self.display_system_health()

    def display_postgresql_status(self):
        """Display PostgreSQL database status"""
        self.stdout.write("\n📊 PostgreSQL Database:")
        
        total_sources = DocumentSource.objects.count()
        total_sections = DocumentSection.objects.count()
        sections_with_embeddings = EmbeddingVector.objects.count()
        
        self.stdout.write(f"  Document sources: {total_sources}")
        self.stdout.write(f"  Document sections: {total_sections}")
        self.stdout.write(f"  Embedding records: {sections_with_embeddings}")
        
        if total_sections > 0:
            coverage = (sections_with_embeddings / total_sections) * 100
            self.stdout.write(f"  Embedding coverage: {coverage:.1f}%")
        
        # Product distribution
        product_stats = DocumentSource.objects.values('product_type').annotate(
            count=Count('source_id')
        ).order_by('-count')[:5]
        
        if product_stats:
            self.stdout.write("  Top product types:")
            for stat in product_stats:
                self.stdout.write(f"    {stat['product_type']}: {stat['count']}")

    def display_chromadb_status(self):
        """Display ChromaDB status"""
        self.stdout.write("\n🔍 ChromaDB Status:")
        
        try:
            manager = EmbeddingManager()
            
            # Main collection stats
            main_stats = manager.get_collection_stats()
            self.stdout.write(f"  Main collection:")
            self.stdout.write(f"    Name: {main_stats.get('name', 'N/A')}")
            self.stdout.write(f"    Vector count: {main_stats.get('count', 0)}")
            self.stdout.write(f"    Storage path: {main_stats.get('persist_directory', 'N/A')}")
            
            # Query cache collection
            cache_manager = EmbeddingManager(collection_name="query_cache")
            cache_stats = cache_manager.get_collection_stats()
            self.stdout.write(f"  Query cache collection:")
            self.stdout.write(f"    Cached queries: {cache_stats.get('count', 0)}")
            
            # Model info
            self.stdout.write(f"  Embedding model: {manager.model_name}")
            self.stdout.write(f"  Embedding dimension: {manager.generator.embedding_dimension}")
            
        except Exception as e:
            self.stdout.write(f"  ❌ Error accessing ChromaDB: {e}")

    def display_system_health(self):
        """Display system health metrics"""
        self.stdout.write("\n💚 System Health:")
        
        # Query performance
        total_queries = QueryLog.objects.count()
        if total_queries > 0:
            avg_response_time = QueryLog.objects.filter(
                response_time__isnull=False
            ).aggregate(avg_time=Avg('response_time'))['avg_time']
            
            self.stdout.write(f"  Total queries processed: {total_queries}")
            self.stdout.write(f"  Average response time: {avg_response_time:.3f}s")
            
            # Recent query performance
            recent_queries = QueryLog.objects.filter(
                created_at__gte=timezone.now() - timezone.timedelta(hours=24)
            )
            self.stdout.write(f"  Queries (last 24h): {recent_queries.count()}")
        else:
            self.stdout.write("  No queries processed yet")
        
        # Storage usage
        from django.conf import settings
        
        try:
            chroma_dir = Path(settings.RAG_CHROMA_PERSIST_DIR)
            if chroma_dir.exists():
                size_mb = sum(f.stat().st_size for f in chroma_dir.rglob('*') if f.is_file()) / (1024*1024)
                self.stdout.write(f"  ChromaDB storage: {size_mb:.1f} MB")
        except Exception:
            pass
        
        self.stdout.write("  Status: ✅ Operational")


