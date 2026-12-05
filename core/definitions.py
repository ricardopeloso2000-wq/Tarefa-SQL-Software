import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(".env", override=True)

NOME_BANCO = "universidade.db"
ARQUIVO_BANCO = Path(__file__).resolve().parents[1] / "database" / NOME_BANCO
DEBUG = os.environ.get("DEBUG", False)