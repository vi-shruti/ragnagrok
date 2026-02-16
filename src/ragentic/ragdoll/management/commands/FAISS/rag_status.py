# Show RAG system status

from django.core.management.base import BaseCommand
from django.db.models import Count, Avg

from ragdoll.models import DocumentSource, DocumentSection, EmbeddingVector, QueryLog, ProcessingJob

class Command(BaseCommand):
    help = 'Show RAG system status and statistics'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("=== RAG System Status ===\n"))
        
        # Document statistics
        total_sources = DocumentSource.objects.count()
        total_sections = DocumentSection.objects.count()
        sections_with_embeddings = EmbeddingVector.objects.count()
        
        self.stdout.write("📄 Documents:")
        self.stdout.write(f"  Total sources: {total_sources}")
        self.stdout.write(f"  Total sections: {total_sections}")
        self.stdout.write(f"  Sections with embeddings: {sections_with_embeddings}")
        
        if total_sections > 0:
            embedding_percentage = (sections_with_embeddings / total_sections) * 100
            self.stdout.write(f"  Embedding coverage: {embedding_percentage:.1f}%")
        
        # Product type distribution
        product_stats = DocumentSource.objects.values('product_type').annotate(
            count=Count('id')
        ).order_by('-count')
        
        if product_stats:
            self.stdout.write("\n📦 Product Types:")
            for stat in product_stats:
                self.stdout.write(f"  {stat['product_type']}: {stat['count']} documents")
        
        # Query statistics
        total_queries = QueryLog.objects.count()
        
        if total_queries > 0:
            avg_response_time = QueryLog.objects.filter(
                response_time__isnull=False
            ).aggregate(avg_time=Avg('response_time'))['avg_time'] or 0
            
            self.stdout.write(f"\n🔍 Queries:")
            self.stdout.write(f"  Total queries: {total_queries}")
            self.stdout.write(f"  Average response time: {avg_response_time:.3f}s")
        
        # Job statistics
        active_jobs = ProcessingJob.objects.filter(status__in=['pending', 'running']).count()
        completed_jobs = ProcessingJob.objects.filter(status='completed').count() 
        failed_jobs = ProcessingJob.objects.filter(status='failed').count()
        
        self.stdout.write(f"\n⚙️ Background Jobs:")
        self.stdout.write(f"  Active jobs: {active_jobs}")
        self.stdout.write(f"  Completed jobs: {completed_jobs}")
        self.stdout.write(f"  Failed jobs: {failed_jobs}")
        
        if active_jobs > 0:
            running_jobs = ProcessingJob.objects.filter(
                status__in=['pending', 'running']
            ).values('job_type', 'status', 'progress_percentage')
            
            self.stdout.write("\n  Running jobs:")
            for job in running_jobs:
                self.stdout.write(
                    f"    {job['job_type']}: {job['status']} "
                    f"({job['progress_percentage']:.1f}%)"
                )
        
        self.stdout.write(f"\n✅ System is operational")


