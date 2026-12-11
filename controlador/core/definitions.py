import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(".env", override=False)

NOME_SQLITE = "controlador.db"
ARQUIVO_SQLITE = Path(__file__).resolve().parents[1] / "database" / NOME_SQLITE

API_KEY = os.getenv("API_KEY", "")
API_GESTAO_URL = os.getenv("API_GESTAO_URL", "http://api_gestao:5000")
CONTROLADOR_API_KEY = os.getenv("CONTROLADOR_API_KEY", "")