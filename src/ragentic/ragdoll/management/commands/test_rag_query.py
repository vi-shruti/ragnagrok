# Test RAG query processing

from django.core.management.base import BaseCommand, CommandError

from ragentic.ragdoll.utils.query import RAGQueryProcessor

import logging
logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Test RAG query processing with a sample question'

    def add_arguments(self, parser):
        parser.add_argument(
            'query',
            type=str,
            help='Question to test with the RAG system'
        )
        
        parser.add_argument(
            '--no-cache',
            action='store_true',
            help='Disable semantic caching for this query'
        )

    def handle(self, *args, **options):
        query = options['query']
        use_cache = not options['no_cache']
        
        self.stdout.write(f"Testing query: '{query}'")
        self.stdout.write(f"Cache enabled: {use_cache}")
        self.stdout.write("-" * 50)
        
        try:
            processor = RAGQueryProcessor()
            result = processor.process_query(query, use_cache=use_cache)
            
            self.stdout.write(self.style.SUCCESS("✅ Query processed successfully!\n"))
            
            self.stdout.write(f"📝 Response ({result['source']}):")
            self.stdout.write(f"  {result['response']}\n")
            
            self.stdout.write(f"⏱️ Processing time: {result['processing_time']:.3f}s")
            
            if result['retrieved_sections']:
                self.stdout.write(f"\n📚 Retrieved {len(result['retrieved_sections'])} sections:")
                for i, section_data in enumerate(result['retrieved_sections'], 1):
                    section = section_data['section']
                    self.stdout.write(
                        f"  {i}. {section.title} "
                        f"(similarity: {section_data['similarity_score']:.3f}, "
                        f"product: {section.source.product_type})"
                    )
            else:
                self.stdout.write("\n📚 No relevant sections found")
                
        except Exception as e:
            logger.error(f"Query test failed: {e}")
            raise CommandError(f"Query test failed: {e}")