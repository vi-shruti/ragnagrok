# Test ChromaDB integration

from django.core.management.base import BaseCommand, CommandError

from ragdoll.utils.query import RAGQueryProcessor

class Command(BaseCommand):
    help = 'Test RAG query processing with ChromaDB backend'

    def add_arguments(self, parser):
        parser.add_argument(
            'query',
            type=str,
            help='Question to test with the RAG system'
        )
        
        parser.add_argument(
            '--detailed',
            action='store_true',
            help='Show detailed retrieval information'
        )

    def handle(self, *args, **options):
        query = options['query']
        
        self.stdout.write(f"🔍 Testing ChromaDB Query: '{query}'")
        self.stdout.write("-" * 60)
        
        try:
            processor = RAGQueryProcessor()
            result = processor.process_query(query, use_cache=False)  # Disable cache for testing
            
            self.stdout.write(self.style.SUCCESS("✅ Query processed successfully!"))
            
            # Response
            self.stdout.write(f"\n💬 Response ({result['source']}):")
            self.stdout.write(f"  {result['response']}")
            
            # Performance
            self.stdout.write(f"\nPerformance:")
            self.stdout.write(f"  Processing time: {result['processing_time']:.3f}s")
            
            # Retrieved sections
            if result['retrieved_sections']:
                self.stdout.write(f"\n📚 Retrieved {len(result['retrieved_sections'])} sections:")
                for i, section_data in enumerate(result['retrieved_sections'], 1):
                    section = section_data['section']
                    similarity = section_data['similarity_score']
                    
                    self.stdout.write(f"  {i}. [{similarity:.3f}] {section.title}")
                    self.stdout.write(f"     Product: {section.source.product_type}")
                    self.stdout.write(f"     Source: {section.source.file_path}")
                    
                    if options['detailed']:
                        preview = section_data['content_preview']
                        self.stdout.write(f"     Preview: {preview}")
                        self.stdout.write("")
            else:
                self.stdout.write("\n📚 No relevant sections found")
            
            # ChromaDB stats
            self.stdout.write(f"\n🔍 ChromaDB Info:")
            chroma_stats = processor.embedding_manager.get_collection_stats()
            self.stdout.write(f"  Collection: {chroma_stats.get('name')}")
            self.stdout.write(f"  Total vectors: {chroma_stats.get('count')}")
                
        except Exception as e:
            raise CommandError(f"Query test failed: {e}")

