# Complete setup command for OpenShift docs with ChromaDB

import os
import subprocess
import logging
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings

from ragdoll.utils.ingest import DocumentIngestionPipeline
from ragdoll.utils.embed import EmbeddingManager

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Complete setup: clone OpenShift docs, ingest, generate embeddings, and build ChromaDB index'

    def add_arguments(self, parser):
        parser.add_argument(
            '--repo-url',
            type=str,
            default='https://github.com/openshift/openshift-docs.git',
            help='OpenShift documentation repository URL'
        )
        
        parser.add_argument(
            '--target-dir',
            type=str,
            help='Directory to clone/update repository (default: DATA_DIR/data/rag/chroma/openshift_docs)'
        )
        
        parser.add_argument(
            '--skip-clone',
            action='store_true',
            help='Skip cloning/updating repository'
        )
        
        parser.add_argument(
            '--skip-ingest',
            action='store_true',
            help='Skip document ingestion'
        )
        
        parser.add_argument(
            '--skip-embeddings',
            action='store_true',
            help='Skip embedding generation'
        )
        
        parser.add_argument(
            '--patterns',
            nargs='+',
            help='File patterns to ingest',
            default=getattr(settings, 'OPENSHIFT_DOCS_PATTERNS', ['**/*.adoc'])
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("🚀 Starting OpenShift RAG System Setup"))
        
        # Step 1: Setup repository
        if not options['skip_clone']:
            repo_path = self.setup_repository(
                options['repo_url'], 
                options['target_dir']
            )
        else:
            repo_path = options['target_dir'] or getattr(settings, 'OPENSHIFT_DOCS_REPO_PATH')
            if not repo_path or not Path(repo_path).exists():
                raise CommandError("Repository path not found. Use --target-dir or run without --skip-clone")
        
        # Update settings
        settings.OPENSHIFT_DOCS_REPO_PATH = repo_path
        
        # Step 2: Ingest documents
        if not options['skip_ingest']:
            self.stdout.write("📄 Starting document ingestion...")
            ingest_results = self.ingest_documents(repo_path, options['patterns'])
            self.report_ingestion_results(ingest_results)
        
        # Step 3: Generate embeddings
        if not options['skip_embeddings']:
            self.stdout.write("🧠 Generating embeddings...")
            embedding_results = self.generate_embeddings()
            self.report_embedding_results(embedding_results)
        
        # Step 4: Build ChromaDB index
        self.stdout.write("🔍 Building ChromaDB index...")
        index_results = self.build_chromadb_index()
        self.report_index_results(index_results)
        
        self.stdout.write(self.style.SUCCESS("✅ OpenShift RAG System setup complete!"))
        
        # Final status report
        self.display_system_status()

    def setup_repository(self, repo_url, target_dir):
        """Clone or update the OpenShift documentation repository"""
        if target_dir:
            repo_path = Path(target_dir)
        else:
            repo_path = Path(settings.DATA_DIR) / 'data' / 'rag' / 'chroma' / 'openshift_docs'
        
        self.stdout.write(f"📦 Setting up repository at: {repo_path}")
        
        try:
            if repo_path.exists() and (repo_path / '.git').exists():
                # Update existing repository
                self.stdout.write("🔄 Updating existing repository...")
                result = subprocess.run(
                    ['git', 'pull', '--ff-only'], 
                    cwd=repo_path, 
                    check=True,
                    capture_output=True,
                    text=True
                )
                self.stdout.write(f"✅ Repository updated: {result.stdout.strip()}")
            else:
                # Clone repository
                self.stdout.write("📥 Cloning repository...")
                repo_path.parent.mkdir(parents=True, exist_ok=True)
                
                subprocess.run([
                    'git', 'clone', '--depth', '1',  # Shallow clone for faster setup
                    repo_url, 
                    str(repo_path)
                ], check=True, capture_output=True)
                
                self.stdout.write("✅ Repository cloned successfully")
            
            return str(repo_path)
            
        except subprocess.CalledProcessError as e:
            raise CommandError(f"Git operation failed: {e.stderr}")
        except Exception as e:
            raise CommandError(f"Repository setup failed: {e}")

    def ingest_documents(self, repo_path, patterns):
        """Ingest AsciiDoc documents"""
        try:
            pipeline = DocumentIngestionPipeline()
            results = pipeline.ingest_directory(repo_path, patterns)
            return results
        except Exception as e:
            raise CommandError(f"Document ingestion failed: {e}")

    def generate_embeddings(self):
        """Generate embeddings for all document sections"""
        try:
            manager = EmbeddingManager()
            results = manager.generate_embeddings_for_sections()
            return results
        except Exception as e:
            raise CommandError(f"Embedding generation failed: {e}")

    def build_chromadb_index(self):
        """Build ChromaDB vector index"""
        try:
            manager = EmbeddingManager()
            results = manager.rebuild_vector_index()
            return results
        except Exception as e:
            raise CommandError(f"ChromaDB index build failed: {e}")

    def report_ingestion_results(self, results):
        """Report ingestion results"""
        self.stdout.write("📊 Ingestion Results:")
        self.stdout.write(f"  ✅ Processed: {results['processed']} files")
        self.stdout.write(f"  ⏭️ Skipped: {results['skipped']} files") 
        self.stdout.write(f"  ❌ Errors: {results['errors']} files")
        self.stdout.write(f"  📄 Created sources: {results['created_sources']}")
        self.stdout.write(f"  📝 Created sections: {results['created_sections']}")
        
        if results['error_files']:
            self.stdout.write(self.style.WARNING(f"Files with errors: {len(results['error_files'])}"))

    def report_embedding_results(self, results):
        """Report embedding generation results"""
        self.stdout.write("🧠 Embedding Results:")
        self.stdout.write(f"  ✅ Processed: {results['processed']} sections")
        self.stdout.write(f"  ❌ Errors: {results['errors']} sections")

    def report_index_results(self, results):
        """Report ChromaDB index build results"""
        self.stdout.write("🔍 ChromaDB Index Results:")
        self.stdout.write(f"  📊 Indexed vectors: {results['indexed_vectors']}")

    def display_system_status(self):
        """Display final system status"""
        from ...models import DocumentSource, DocumentSection, EmbeddingVector
        
        self.stdout.write("\n" + "="*50)
        self.stdout.write(self.style.SUCCESS("📈 SYSTEM STATUS"))
        self.stdout.write("="*50)
        
        # Document statistics
        total_sources = DocumentSource.objects.count()
        total_sections = DocumentSection.objects.count()
        sections_with_embeddings = EmbeddingVector.objects.count()
        
        self.stdout.write(f"📚 Documents:")
        self.stdout.write(f"  Total source files: {total_sources}")
        self.stdout.write(f"  Total sections: {total_sections}")
        self.stdout.write(f"  Sections with embeddings: {sections_with_embeddings}")
        
        if total_sections > 0:
            coverage = (sections_with_embeddings / total_sections) * 100
            self.stdout.write(f"  Embedding coverage: {coverage:.1f}%")
        
        # ChromaDB status
        try:
            manager = EmbeddingManager()
            chroma_stats = manager.get_collection_stats()
            self.stdout.write(f"\n🔍 ChromaDB:")
            self.stdout.write(f"  Collection: {chroma_stats.get('name', 'N/A')}")
            self.stdout.write(f"  Vector count: {chroma_stats.get('count', 0)}")
            self.stdout.write(f"  Storage path: {chroma_stats.get('persist_directory', 'N/A')}")
        except Exception as e:
            self.stdout.write(f"\n🔍 ChromaDB: Error getting status - {e}")
        
        # Next steps
        self.stdout.write(f"\n🎯 NEXT STEPS:")
        self.stdout.write("  1. Start the Django development server:")
        self.stdout.write("     run_ragen") # python manage.py runserver
        self.stdout.write("  2. Visit http://localhost:8000/ to use the system")
        self.stdout.write("  3. Test with a sample query:")
        self.stdout.write("     python manage.py test_rag_query 'How do I install OpenShift?'")


