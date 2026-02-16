import os
import logging
from pathlib import Path
from huggingface_hub import login, logout, whoami
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

logger = logging.getLogger(__name__)

# ========================================
# Usage Instructions
# ========================================

"""
SETUP INSTRUCTIONS:

1. Get HuggingFace Token:
   - Go to https://huggingface.co/settings/tokens
   - Create a new token (read access is sufficient)
   - Copy the token

2. Set Environment Variable:
   export HUGGINGFACE_HUB_TOKEN=your_token_here

3. Run Setup Command:
   python manage.py setup_huggingface --token your_token_here

4. Or for anonymous access:
   python manage.py setup_huggingface --download-models

5. Test Connection:
   python manage.py setup_huggingface --test-connection

TROUBLESHOOTING:

- If models fail to download: Check internet connection and token validity
- If getting rate limited: Use authenticated access with token
- If disk space issues: Models can be 100MB-500MB each
- If offline mode needed: Set HUGGINGFACE_OFFLINE=true in environment

CACHING:

- Models are cached in: data/rag/models/
- Cache persists between runs
- To clear cache: python manage.py shell -c "from utils.huggingface_setup import HuggingFaceHelper; HuggingFaceHelper.clear_cache()"
"""

class Command(BaseCommand):
    """
    Management command: python manage.py setup_huggingface
    """
    help = 'Setup HuggingFace authentication and download models'

    def add_arguments(self, parser):
        parser.add_argument(
            '--token',
            type=str,
            help='HuggingFace API token (or set HUGGINGFACE_HUB_TOKEN env var)'
        )
        
        parser.add_argument(
            '--login-only',
            action='store_true',
            help='Only authenticate, don\'t download models'
        )
        
        parser.add_argument(
            '--download-models',
            action='store_true',
            help='Download and cache models without authentication'
        )
        
        parser.add_argument(
            '--test-connection',
            action='store_true',
            help='Test HuggingFace connection and authentication'
        )

        parser.add_argument(
            '--debug-tokens',
            action='store_true',
            help='Debug HuggingFace token access'
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("\n\nSetting up HuggingFace Integration"))
        
        # Get token
        token = options.get('token') or os.getenv('HUGGINGFACE_HUB_TOKEN')
        
        if options['test_connection']:
            self.test_huggingface_connection(token)
            return
        
        if options['debug_tokens']:
            self.debug_tokens()
            return
        
        if token and not options['download_models']:
            self.authenticate_huggingface(token)
        
        if not options['login_only']:
            self.download_models()
        
        self.show_setup_status()

    def authenticate_huggingface(self, token):
        """Authenticate with HuggingFace Hub"""
        try:
            self.stdout.write("\nAuthenticating with HuggingFace Hub...")
            login(token=token, add_to_git_credential=False)
            
            # Test authentication
            user_info = whoami()
            self.stdout.write(
                self.style.SUCCESS(f"✅ Authenticated as: {user_info['name']}")
            )
            
        except Exception as e:
            raise CommandError(f"HuggingFace authentication failed: {e}")

    def download_models(self):
        """Download and cache required models"""
        models_to_download = [
            settings.RAG_EMBEDDING_MODEL,
            settings.RAG_GENERATOR_MODEL,
        ]
        
        for model_name in models_to_download:
            self.download_model(model_name)

    def download_model(self, model_name):
        """Download a specific model"""
        try:
            self.stdout.write(f"📥 Downloading model: {model_name}")
            
            if 'sentence-transformers' in model_name:
                # Download sentence transformer
                from sentence_transformers import SentenceTransformer
                model = SentenceTransformer(model_name)
                self.stdout.write(f"  ✅ Sentence transformer downloaded: {model_name}")
                
            else:
                # Download regular transformer model
                from transformers import AutoTokenizer, AutoModelForCausalLM
                
                self.stdout.write(f"  📝 Downloading tokenizer...")
                tokenizer = AutoTokenizer.from_pretrained(model_name)
                
                self.stdout.write(f"  🧠 Downloading model...")
                model = AutoModelForCausalLM.from_pretrained(model_name)
                
                self.stdout.write(f"  ✅ Transformer model downloaded: {model_name}")
            
        except Exception as e:
            self.stdout.write(
                self.style.WARNING(f"  ⚠️  Failed to download {model_name}: {e}")
            )

    def test_huggingface_connection(self, token=None):
        """Test HuggingFace connection"""
        self.stdout.write("🔍 Testing HuggingFace connection...")
        
        try:
            if token:
                login(token=token, add_to_git_credential=False)
                user_info = whoami()
                self.stdout.write(f"✅ Authenticated as: {user_info['name']}")
            else:
                self.stdout.write("ℹ️  No token provided, testing anonymous access...")
            
            # Test model download (small model)
            from transformers import AutoTokenizer
            tokenizer = AutoTokenizer.from_pretrained('gpt2')  # Small test model
            self.stdout.write("✅ Model download test successful")
            
            # Test sentence transformers
            from sentence_transformers import SentenceTransformer
            model = SentenceTransformer('all-MiniLM-L6-v2')  # Small embedding model
            self.stdout.write("✅ Sentence transformers test successful")
            
            self.stdout.write(self.style.SUCCESS("✅ HuggingFace connection working properly"))
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"❌ HuggingFace connection failed: {e}"))

    def show_setup_status(self):
        """Show current setup status"""
        self.stdout.write("\n" + "="*50)
        self.stdout.write("📊 HuggingFace Setup Status")
        self.stdout.write("="*50)
        
        # Check authentication
        try:
            user_info = whoami()
            self.stdout.write(f"🔐 Authentication: ✅ Logged in as {user_info['name']}")
        except:
            self.stdout.write("🔐 Authentication: ⚠️  Not authenticated (anonymous mode)")
        
        # Check cache directory
        cache_dir = Path(settings.HUGGINGFACE_CACHE_DIR)
        if cache_dir.exists():
            cache_size = sum(f.stat().st_size for f in cache_dir.rglob('*') if f.is_file())
            cache_size_mb = cache_size / (1024 * 1024)
            self.stdout.write(f"📁 Cache directory: ✅ {cache_dir} ({cache_size_mb:.1f} MB)")
        else:
            self.stdout.write(f"📁 Cache directory: ⚠️  {cache_dir} (not created yet)")
        
        # Check models
        models_to_check = [
            settings.RAG_EMBEDDING_MODEL,
            settings.RAG_GENERATOR_MODEL,
        ]
        
        self.stdout.write("🤖 Model Status:")
        for model_name in models_to_check:
            if self.is_model_cached(model_name):
                self.stdout.write(f"  ✅ {model_name}")
            else:
                self.stdout.write(f"  ⚠️  {model_name} (not downloaded)")

    def is_model_cached(self, model_name):
        """Check if model is cached locally"""
        try:
            cache_dir = Path(settings.HUGGINGFACE_CACHE_DIR)
            
            # Check for sentence transformers
            if 'sentence-transformers' in model_name:
                st_cache = cache_dir / 'sentence_transformers' / model_name.replace('/', '_')
                return st_cache.exists()
            
            # Check for regular transformers
            model_cache = cache_dir / 'models--' + model_name.replace('/', '--')
            return model_cache.exists()
            
        except Exception:
            return False

    def debug_tokens(self):
        """Debug what's happening with your tokens"""
        print("🔍 Debug Info:")
        
        # What environment says
        env_token = os.getenv('HUGGINGFACE_HUB_TOKEN')
        env_name = os.getenv('HUGGINGFACE_HUB_TOKEN_NAME') 
        print(f"ENV TOKEN: {env_token[:8] if env_token else None}...{env_token[-4:] if env_token else None}")
        print(f"ENV NAME: {env_name}")
        
        # What HF thinks
        try:
            login(token=env_token, add_to_git_credential=False)
            user_info = whoami()
            active_name = user_info['auth']['accessToken']['displayName']
            print(f"ACTIVE TOKEN: {active_name}")
            print(f"MATCH: {active_name == env_name}")
        except Exception as e:
            print(f"ERROR: {e}")
