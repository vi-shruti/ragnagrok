# Django management command for document ingestion

import os
import logging
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings

from ragdoll.utils.ingest import DocumentIngestionPipeline

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Ingest OpenShift documentation from AsciiDoc files'

    def add_arguments(self, parser):
        parser.add_argument(
            'repo_path',
            nargs='?',
            type=str,
            help='Path to OpenShift documentation repository',
            default=getattr(settings, 'OPENSHIFT_DOCS_REPO_PATH', None)
        )
        
        parser.add_argument(
            '--patterns',
            nargs='+',
            help='File patterns to match (e.g., "*.adoc" "modules/*.adoc")',
            default=getattr(settings, 'OPENSHIFT_DOCS_PATTERNS', ['**/*.adoc'])
        )
        
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be processed without actually ingesting'
        )
        
        parser.add_argument(
            '--force',
            action='store_true', 
            help='Force re-ingestion of existing documents'
        )

    def handle(self, *args, **options):
        repo_path = options['repo_path']
        
        if not repo_path:
            raise CommandError(
                "Repository path is required. Set OPENSHIFT_DOCS_REPO_PATH in settings "
                "or provide it as an argument."
            )
        
        repo_path = Path(repo_path)
        if not repo_path.exists():
            raise CommandError(f"Repository path does not exist: {repo_path}")
        
        if not repo_path.is_dir():
            raise CommandError(f"Repository path is not a directory: {repo_path}")

        self.stdout.write(f"Starting ingestion from: {repo_path}")
        self.stdout.write(f"Patterns: {options['patterns']}")
        
        if options['dry_run']:
            self.stdout.write(self.style.WARNING("DRY RUN MODE - No changes will be made"))
        
        try:
            pipeline = DocumentIngestionPipeline()
            
            if options['dry_run']:
                # Just show what would be processed
                files_to_process = []
                for pattern in options['patterns']:
                    files_to_process.extend(repo_path.glob(pattern))
                
                self.stdout.write(f"Would process {len(files_to_process)} files:")
                for file_path in files_to_process[:10]:  # Show first 10
                    self.stdout.write(f"  - {file_path}")
                
                if len(files_to_process) > 10:
                    self.stdout.write(f"  ... and {len(files_to_process) - 10} more files")
                
                return
            
            # Actually ingest
            results = pipeline.ingest_directory(
                str(repo_path), 
                options['patterns']
            )
            
            # Report results
            self.stdout.write(
                self.style.SUCCESS(
                    f"Ingestion completed successfully!\n"
                    f"Processed: {results['processed']} files\n"
                    f"Skipped: {results['skipped']} files\n" 
                    f"Errors: {results['errors']} files\n"
                    f"Created sources: {results['created_sources']}\n"
                    f"Created sections: {results['created_sections']}"
                )
            )
            
            if results['error_files']:
                self.stdout.write(
                    self.style.WARNING(
                        f"Files with errors: {', '.join(results['error_files'])}"
                    )
                )
                
        except Exception as e:
            logger.error(f"Ingestion failed: {e}")
            raise CommandError(f"Ingestion failed: {e}")


