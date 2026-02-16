import multiprocessing
from dotenv import load_dotenv
import os



# Development settings (set to False in production)
load_dotenv(dotenv_path='.env')
reload = True   # os.getenv("GUNICORN_RELOAD", "False").lower() == "true"
debug = True

### Prod
# load_dotenv(dotenv_path='../azure/.env.auto_azure')
# reload = False
# debug = False


######################################################

# Binding
# bind = os.getenv("GUNICORN_BIND", "0.0.0.0:8000")
is_local = os.getenv('ENVIRONMENT')
http_addr = '127.0.0.1' if is_local == 'local' else '0.0.0.0'
bind_port = os.getenv("GUNICORN_PORT")
bind = f"{http_addr}:{bind_port}"


# Worker processes
cpu_workers = 4     # multiprocessing.cpu_count() * 2 + 1
workers = int(os.getenv("GUNICORN_WORKERS", cpu_workers))
worker_class = "uvicorn.workers.UvicornWorker"
# worker_class = 'sync'


# Timeout: Workers silent for more than this many seconds are killed and restarted
timeout = int(os.getenv("GUNICORN_TIMEOUT", 120))


# Keep-alive: The number of seconds to wait for requests on a Keep-Alive connection
keepalive = int(os.getenv("GUNICORN_KEEPALIVE", 5))


# Logging: '-' means Log to stdout/stderr
errorlog = os.getenv("GUNICORN_ERROR_LOG", "-")
accesslog = os.getenv("GUNICORN_ACCESS_LOG", "-")
loglevel = os.getenv("GUNICORN_LOG_LEVEL", "info")


# wsgi_app = 


# SSL (uncomment if using HTTPS)
# keyfile = "/path/to/keyfile"
# certfile = "/path/to/certfile"


# Max requests
max_requests = int(os.getenv("GUNICORN_MAX_REQUESTS", 1000))
max_requests_jitter = int(os.getenv("GUNICORN_MAX_REQUESTS_JITTER", 50))


# Worker connections
worker_connections = int(os.getenv("GUNICORN_WORKER_CONNECTIONS", 1000))


# Limit request line and headers
limit_request_line = int(os.getenv("GUNICORN_LIMIT_REQUEST_LINE", 4094))
limit_request_fields = int(os.getenv("GUNICORN_LIMIT_REQUEST_FIELDS", 100))


# Server mechanics
# preload_app = os.getenv("GUNICORN_PRELOAD_APP", "False").lower() == "true"
preload_app = False


