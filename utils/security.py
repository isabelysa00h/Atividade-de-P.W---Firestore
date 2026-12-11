"""Proteção CSRF simples baseada na sessão assinada do Flask."""
import hmac
import secrets

from flask import request, session

CSRF_FIELD = "csrf_token"
_SESSION_KEY = "_csrf_token"


def get_csrf_token():
    token = session.get(_SESSION_KEY)
    if not token:
        token = secrets.token_urlsafe(32)
        session[_SESSION_KEY] = token
    return token


def csrf_is_valid():
    enviado = request.form.get(CSRF_FIELD, "")
    esperado = session.get(_SESSION_KEY, "")
    return bool(enviado and esperado) and hmac.compare_digest(enviado, esperado)
