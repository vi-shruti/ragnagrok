# Rebuild vector index command

from django.core.management.base import BaseCommand, CommandError

from ragdoll.utils.embed import EmbeddingManager

import logging
logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Rebuild FAISS vector index from existing embeddings'

    def add_arguments(self, parser):
        parser.add_argument(
            '--confirm',
            action='store_true',
            help='Confirm that you want to rebuild the index'
        )

    def handle(self, *args, **options):
        if not options['confirm']:
            self.stdout.write(
                self.style.WARNING(
                    "This will rebuild the entire vector index. "
                    "Use --confirm to proceed."
                )
            )
            return
        
        self.stdout.write("Rebuilding vector index...")
        
        try:
            manager = EmbeddingManager()
            results = manager.rebuild_vector_index()
            
            self.stdout.write(
                self.style.SUCCESS(
                    f"Vector index rebuilt successfully!\n"
                    f"Indexed vectors: {results['indexed_vectors']}"
                )
            )
            
        except Exception as e:
            logger.error(f"Vector index rebuild failed: {e}")
            raise CommandError(f"Vector index rebuild failed: {e}")


