"""Painel administrativo: indicadores e gestão de usuários."""
from flask import Blueprint, flash, redirect, render_template, session, url_for

from services import auth_service, tracking_service
from utils.decorators import admin_required
from utils.validators import ValidationError

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    usuarios = auth_service.listar_usuarios()
    indicadores = {
        "total_usuarios": len(usuarios),
        "admins": sum(1 for u in usuarios if u.get("role") == "admin"),
        "ativos": sum(1 for u in usuarios if u.get("ativo") is True),
        "registros": tracking_service.contar_medicoes(),
    }
    return render_template(
        "admin_dashboard.html", usuarios=usuarios, indicadores=indicadores
    )


@admin_bp.route("/usuario/<user_id>/ativo", methods=["POST"])
@admin_required
def alternar_ativo(user_id):
    if user_id == session["user_id"]:
        flash("Você não pode desativar a própria conta por aqui.", "warning")
        return redirect(url_for("admin.dashboard"))
    alvo = auth_service.buscar_usuario(user_id)
    if not alvo:
        flash("Usuário não encontrado.", "danger")
        return redirect(url_for("admin.dashboard"))
    auth_service.definir_ativo(user_id, not alvo.get("ativo", True))
    flash("Status do usuário atualizado.", "success")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/usuario/<user_id>/perfil", methods=["POST"])
@admin_required
def alternar_perfil(user_id):
    if user_id == session["user_id"]:
        flash("Você não pode alterar o próprio perfil de administrador.", "warning")
        return redirect(url_for("admin.dashboard"))
    alvo = auth_service.buscar_usuario(user_id)
    if not alvo:
        flash("Usuário não encontrado.", "danger")
        return redirect(url_for("admin.dashboard"))
    novo_role = "user" if alvo.get("role") == "admin" else "admin"
    try:
        auth_service.definir_role(user_id, novo_role)
    except ValidationError as erro:
        flash(str(erro), "danger")
        return redirect(url_for("admin.dashboard"))
    flash(f"Perfil alterado para {novo_role}.", "success")
    return redirect(url_for("admin.dashboard"))
