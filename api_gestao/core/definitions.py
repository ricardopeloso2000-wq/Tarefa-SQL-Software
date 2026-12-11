import os
from dotenv import load_dotenv

load_dotenv(".env", override=False)

DEBUG = os.getenv("DEBUG", "False").strip().lower() in ("true", "1", "yes")
API_KEY = os.getenv("API_KEY", "")
INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY", "")
API_NOTIFICACAO_URL = os.getenv("API_NOTIFICACAO_URL", "http://api_notificacao:5001")
CONTROLADOR_API_KEY = os.getenv("CONTROLADOR_API_KEY", "")

DB_HOST = os.getenv("DB_HOST", "db")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "monitoramento")
DB_USER = os.getenv("DB_USER", "hu_user")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")