"""Decoradores de proteção de rotas.

- login_required: sem sessão ativa responde 401 renderizando a tela de login.
- admin_required: sessão sem papel 'admin' recebe 403 Forbidden.
"""
from functools import wraps

from flask import abort, flash, render_template, session


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("Acesso restrito: faça login para acessar seu painel.", "warning")
            return render_template("login.html", email=""), 401
        return view(*args, **kwargs)

    return wrapper


def admin_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("Acesso restrito: faça login para acessar seu painel.", "warning")
            return render_template("login.html", email=""), 401
        if session.get("role") != "admin":
            abort(403)
        return view(*args, **kwargs)

    return wrapper
