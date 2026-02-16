# import os
import logging
from pathlib import Path
from django.conf import settings

logger = logging.getLogger(__name__)

class HuggingFaceHelper:
    """Helper class for HuggingFace operations"""
    
    @staticmethod
    def get_model_info(model_name):
        """Get information about a model"""
        from huggingface_hub import model_info
        try:
            info = model_info(model_name)
            return {
                'name': info.modelId,
                'downloads': info.downloads,
                'tags': info.tags,
                'size_mb': getattr(info, 'safetensors', {}).get('total', 0) / (1024*1024),
            }
        except Exception as e:
            logger.error(f"Error getting model info for {model_name}: {e}")
            return None
    
    @staticmethod
    def list_cached_models():
        """List all cached models"""
        cache_dir = Path(settings.HUGGINGFACE_CACHE_DIR)
        if not cache_dir.exists():
            return []
        
        cached_models = []
        
        # Sentence transformers
        st_dir = cache_dir / 'sentence_transformers'
        if st_dir.exists():
            for model_dir in st_dir.iterdir():
                if model_dir.is_dir():
                    cached_models.append(f"sentence-transformers/{model_dir.name}")
        
        # Regular transformers
        for model_dir in cache_dir.glob('models--*'):
            if model_dir.is_dir():
                model_name = model_dir.name.replace('models--', '').replace('--', '/')
                cached_models.append(model_name)
        
        return cached_models
    
    @staticmethod
    def clear_cache():
        """Clear HuggingFace cache"""
        import shutil
        cache_dir = Path(settings.HUGGINGFACE_CACHE_DIR)
        
        if cache_dir.exists():
            shutil.rmtree(cache_dir)
            cache_dir.mkdir(parents=True)
            return True
        return False
