# Backup ChromaDB data

import shutil
import datetime
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings

class Command(BaseCommand):
    help = 'Backup ChromaDB data and embeddings'

    def add_arguments(self, parser):
        parser.add_argument(
            '--backup-dir',
            type=str,
            help='Backup directory (default: data/rag/backups/)'
        )

    def handle(self, *args, **options):
        backup_dir = options['backup_dir']
        if not backup_dir:
            backup_dir = Path(settings.BASE_DIR) / 'data' / 'rag' / 'backups'
        
        backup_dir = Path(backup_dir)
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_path = backup_dir / f'chromadb_backup_{timestamp}'
        
        self.stdout.write(f"🔄 Starting ChromaDB backup to: {backup_path}")
        
        try:
            # Backup ChromaDB directory
            chroma_dir = Path(settings.RAG_CHROMA_PERSIST_DIR)
            
            if chroma_dir.exists():
                self.stdout.write("📦 Backing up ChromaDB files...")
                shutil.copytree(chroma_dir, backup_path / 'chroma')
                
                # Calculate backup size
                size_mb = sum(f.stat().st_size for f in backup_path.rglob('*') if f.is_file()) / (1024*1024)
                
                self.stdout.write(self.style.SUCCESS(f"✅ ChromaDB backup completed"))
                self.stdout.write(f"  Backup size: {size_mb:.1f} MB")
                self.stdout.write(f"  Backup location: {backup_path}")
                
                # Cleanup old backups (keep last 7 days)
                self.cleanup_old_backups(backup_dir)
                
            else:
                raise CommandError(f"ChromaDB directory not found: {chroma_dir}")
                
        except Exception as e:
            raise CommandError(f"Backup failed: {e}")

    def cleanup_old_backups(self, backup_dir):
        """Remove backups older than 7 days"""
        cutoff = datetime.datetime.now() - datetime.timedelta(days=7)
        
        removed_count = 0
        for backup_path in backup_dir.glob('chromadb_backup_*'):
            if backup_path.is_dir():
                backup_time = datetime.datetime.fromtimestamp(backup_path.stat().st_mtime)
                if backup_time < cutoff:
                    shutil.rmtree(backup_path)
                    removed_count += 1
        
        if removed_count > 0:
            self.stdout.write(f"🗑️  Cleaned up {removed_count} old backups")
