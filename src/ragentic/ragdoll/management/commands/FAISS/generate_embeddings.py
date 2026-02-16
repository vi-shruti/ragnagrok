# Generate embeddings command

from django.core.management.base import BaseCommand, CommandError
# from django.db.models import Count

from ragdoll.utils.embed import EmbeddingManager
from ragdoll.models import DocumentSection, EmbeddingVector

import logging
logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Generate embeddings for document sections'

    def add_arguments(self, parser):
        parser.add_argument(
            '--section-ids',
            nargs='+',
            help='Specific section IDs to process (optional)'
        )
        
        parser.add_argument(
            '--batch-size',
            type=int,
            default=32,
            help='Batch size for processing (default: 32)'
        )
        
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force regeneration of existing embeddings'
        )

    def handle(self, *args, **options):
        self.stdout.write("Starting embedding generation...")
        
        # Show current status
        total_sections = DocumentSection.objects.count()
        sections_with_embeddings = EmbeddingVector.objects.count()
        
        self.stdout.write(
            f"Current status: {sections_with_embeddings}/{total_sections} sections have embeddings"
        )
        
        try:
            manager = EmbeddingManager()
            
            results = manager.generate_embeddings_for_sections(
                section_ids=options.get('section_ids'),
                batch_size=options['batch_size']
            )
            
            self.stdout.write(
                self.style.SUCCESS(
                    f"Embedding generation completed!\n"
                    f"Processed: {results['processed']} sections\n"
                    f"Errors: {results['errors']} sections"
                )
            )
            
            if results['errors'] > 0:
                self.stdout.write(
                    self.style.WARNING(
                        f"Some sections had errors during processing"
                    )
                )
                
        except Exception as e:
            logger.error(f"Embedding generation failed: {e}")
            raise CommandError(f"Embedding generation failed: {e}")


