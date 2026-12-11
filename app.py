import logging
from datetime import datetime

import click
from flask import Flask, abort, render_template, request, session

from config import settings
from config.firebase_config import FirebaseNotConfigured
from routes import ALL_BLUEPRINTS
from utils.security import CSRF_FIELD, csrf_is_valid, get_csrf_token

logging.basicConfig(level=logging.INFO)


def create_app(config_overrides=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=settings.SECRET_KEY,
        MAX_CONTENT_LENGTH=settings.MAX_UPLOAD_BYTES + 64 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        PERMANENT_SESSION_LIFETIME=settings.SESSION_LIFETIME,
        SESSION_COOKIE_SECURE=False,  # definir True em produção com HTTPS
    )
    if config_overrides:
        app.config.update(config_overrides)

    for bp in ALL_BLUEPRINTS:
        app.register_blueprint(bp)

    register_hooks(app)
    register_error_handlers(app)
    register_filters(app)
    register_cli(app)
    return app


def register_hooks(app):
    @app.context_processor
    def inject_globals():
        usuario = None
        if session.get("user_id"):
            usuario = {
                "user_id": session.get("user_id"),
                "nome": session.get("nome", ""),
                "email": session.get("email", ""),
                "role": session.get("role", "user"),
            }
        return {
            "usuario_sessao": usuario,
            "csrf_token": get_csrf_token,
            "csrf_field": CSRF_FIELD,
            "ano_atual": datetime.now().year,
        }

    @app.before_request
    def proteger_formularios():
        if request.method == "POST" and not csrf_is_valid():
            abort(400, description="Sessão expirada ou formulário inválido. Recarregue a página.")

    @app.after_request
    def cabecalhos_seguranca(resposta):
        resposta.headers.setdefault("X-Content-Type-Options", "nosniff")
        resposta.headers.setdefault("X-Frame-Options", "DENY")
        resposta.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return resposta


def register_error_handlers(app):
    def _erro(codigo, titulo, mensagem):
        return render_template("erro.html", codigo=codigo, titulo=titulo, mensagem=mensagem), codigo

    @app.errorhandler(400)
    def bad_request(e):
        return _erro(400, "Requisição inválida", e.description or "Verifique os dados enviados.")

    @app.errorhandler(403)
    def forbidden(e):
        return _erro(403, "Acesso Negado", "Permissão insuficiente: esta área é restrita a administradores.")

    @app.errorhandler(404)
    def not_found(e):
        return _erro(404, "Página não encontrada", "O endereço que você acessou não existe.")

    @app.errorhandler(413)
    def too_large(e):
        return _erro(413, "Arquivo muito grande", "A foto deve ter no máximo 8 MB.")

    @app.errorhandler(FirebaseNotConfigured)
    def firebase_off(e):
        app.logger.error("Firebase não configurado: %s", e)
        return _erro(503, "Serviço indisponível", "O banco de dados ainda não está configurado.")


def register_filters(app):
    @app.template_filter("data_br")
    def data_br(valor):
        """Aceita 'AAAA-MM-DD HH:MM:SS' ou 'AAAA-MM-DD' e exibe 'DD/MM/AAAA'."""
        for formato in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
            try:
                return datetime.strptime(valor, formato).strftime("%d/%m/%Y")
            except (TypeError, ValueError):
                continue
        return valor or ""

    @app.template_filter("data_hora_br")
    def data_hora_br(valor):
        try:
            return datetime.strptime(valor, "%Y-%m-%d %H:%M:%S").strftime("%d/%m/%Y %H:%M")
        except (TypeError, ValueError):
            return valor or ""


def register_cli(app):
    @app.cli.command("promover-admin")
    @click.argument("email")
    def promover_admin(email):
        """Define o perfil de um usuário existente como admin: flask promover-admin <email>."""
        from services import auth_service

        email = email.strip().lower()
        usuario = auth_service.buscar_por_email(email)
        if not usuario:
            click.echo("Usuário não encontrado.")
            return
        auth_service.definir_role(usuario["user_id"], "admin")
        click.echo(f"{email} agora é administrador.")


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, port=5000)

