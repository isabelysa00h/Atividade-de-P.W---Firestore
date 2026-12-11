"""Inicialização do firebase-admin e acesso ao cliente Firestore.

Ordem de busca das credenciais:
1. Variável de ambiente FIREBASE_CREDENTIALS_JSON (conteúdo do JSON, usada em produção).
2. Arquivo local indicado por FIREBASE_CREDENTIALS_PATH (padrão: firebase-credentials.json).
"""
import json
import os

import firebase_admin
from firebase_admin import credentials, firestore

from config import settings


class FirebaseNotConfigured(RuntimeError):
    """Lançada quando nenhuma credencial do Firebase está disponível."""


_db = None


def _build_credentials():
    raw_json = os.getenv("FIREBASE_CREDENTIALS_JSON")
    if raw_json:
        return credentials.Certificate(json.loads(raw_json))
    if os.path.exists(settings.FIREBASE_CREDENTIALS_PATH):
        return credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
    raise FirebaseNotConfigured(
        "Credenciais do Firebase não encontradas. Defina FIREBASE_CREDENTIALS_JSON "
        "ou coloque o arquivo JSON da conta de serviço em "
        f"{settings.FIREBASE_CREDENTIALS_PATH}."
    )


def get_db():
    """Retorna o cliente Firestore, inicializando o app Firebase na primeira chamada."""
    global _db
    if _db is None:
        if not firebase_admin._apps:
            firebase_admin.initialize_app(_build_credentials())
        _db = firestore.client()
    return _db


def set_db(client):
    """Permite injetar outro cliente (ex.: fake nos testes)."""
    global _db
    _db = client
