"""Autenticação: cadastro, login e logout."""
from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from services import auth_service
from utils.validators import (
    ValidationError,
    parse_email,
    parse_float,
    parse_int,
    parse_nome,
    parse_sexo,
    validate_password,
)

auth_bp = Blueprint("auth", __name__)


def _iniciar_sessao(usuario):
    """Sessão assinada com apenas os campos permitidos (nunca a senha_hash)."""
    session.clear()
    session.permanent = True
    session["user_id"] = usuario["user_id"]
    session["nome"] = usuario["nome"]
    session["email"] = usuario["email"]
    session["role"] = usuario.get("role", "user")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("user.dashboard"))

    email = ""
    if request.method == "POST":
        email = (request.form.get("email") or "").strip()
        senha = request.form.get("senha") or ""
        try:
            usuario = auth_service.autenticar(parse_email(email), senha)
        except ValidationError as erro:
            flash(str(erro), "danger")
            return render_template("login.html", email=email), 401
        _iniciar_sessao(usuario)
        flash(f"Bem-vindo, {usuario['nome']}!", "success")
        return redirect(url_for("user.dashboard"))

    return render_template("login.html", email="")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        return redirect(url_for("user.dashboard"))

    valores = {}
    if request.method == "POST":
        valores = {k: request.form.get(k, "") for k in ("nome", "email", "idade", "sexo", "altura")}
        try:
            nome = parse_nome(valores["nome"])
            email = parse_email(valores["email"])
            idade = parse_int(valores["idade"], "Idade", 1, 120)
            sexo = parse_sexo(valores["sexo"])
            altura = parse_float(valores["altura"], "Altura", 0.5, 2.5)
            senha = request.form.get("senha") or ""
            validate_password(senha)
            usuario = auth_service.cadastrar_usuario(nome, email, idade, sexo, altura, senha)
        except ValidationError as erro:
            flash(str(erro), "danger")
            return render_template("register.html", valores=valores), 400

        _iniciar_sessao(usuario)
        flash("Conta criada com sucesso. Bem-vindo ao portal!", "success")
        return redirect(url_for("user.dashboard"))

    return render_template("register.html", valores=valores)


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("Você saiu da sua conta.", "info")
    return redirect(url_for("public.index"))
