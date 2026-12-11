"""Configurações globais carregadas de variáveis de ambiente (.env em desenvolvimento)."""
import logging
import os
import secrets
from datetime import timedelta

from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
load_dotenv(os.path.join(BASE_DIR, ".env"))

logger = logging.getLogger(__name__)

_secret_from_env = os.getenv("SECRET_KEY")
if not _secret_from_env:
    logger.warning(
        "SECRET_KEY não definida: usando chave temporária. "
        "Defina SECRET_KEY no .env ou no painel de hospedagem."
    )
SECRET_KEY = _secret_from_env or secrets.token_hex(32)

# Pasta raiz das fotos corporais: static/uploads/evolucao/<user_id>/<historico_id>.<ext>
UPLOAD_BASE_DIR = os.path.join(BASE_DIR, "static", "uploads", "evolucao")
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
MAX_UPLOAD_BYTES = 8 * 1024 * 1024  # 8 MB

FIREBASE_CREDENTIALS_PATH = os.path.join(
    BASE_DIR, os.getenv("FIREBASE_CREDENTIALS_PATH", "firebase-credentials.json")
)

PERIODICIDADES = {
    "diario": "Diário",
    "semanal": "Semanal",
    "quinzenal": "Quinzenal",
    "mensal": "Mensal",
}

SESSION_LIFETIME = timedelta(days=7)
