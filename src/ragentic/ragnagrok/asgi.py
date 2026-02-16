"""
ASGI config for ragnagrok project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.1/howto/deployment/asgi/
"""

# from channels.auth import AuthMiddlewareStack
# from channels.routing import ProtocolTypeRouter, URLRouter
# from channels.security.websocket import AllowedHostsOriginValidator

from django.core.asgi import get_asgi_application
# from django.urls import path

from dotenv import load_dotenv
from pathlib import Path

import os

# ENV_DIR = Path(__file__).resolve().parent
# print("\n\n\nENV_DIR:", ENV_DIR, "\tdotenv_path=", ENV_DIR / ".env","\n\n\n")

# load_dotenv(dotenv_path=ENV_DIR / ".env")
load_dotenv()

os.environ.setdefault("DJANGO_SETTINGS_MODULE", os.getenv('DJANGO_SETTINGS_MODULE', "ragnagrok.settings"))

application = get_asgi_application()


# gunicorn ragnagrok.asgi:application --config gunicorn.conf.py

############## OLD ##############

# conda run -n nlp gunicorn ragnagrok.asgi:application --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000

# gunicorn ragnagrok.asgi:application --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000 --reload
