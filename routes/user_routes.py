"""Área restrita do usuário: painel, medições, metas e perfil."""
import os

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from config import settings
from services import auth_service, tracking_service
from services.saude_service import calcular_metricas, peso_ideal
from utils.decorators import login_required
from utils.uploads import remover_arquivo, salvar_foto_medicao
from utils.validators import (
    ValidationError,
    parse_float,
    parse_int,
    parse_nome,
    parse_periodicidade,
    parse_sexo,
)

user_bp = Blueprint("user", __name__)


def _usuario_atual():
    return auth_service.buscar_usuario(session["user_id"])


@user_bp.route("/dashboard")
@login_required
def dashboard():
    user_id = session["user_id"]
    periodicidade = request.args.get("periodicidade") or None
    if periodicidade not in settings.PERIODICIDADES:
        periodicidade = None
    ordem = request.args.get("ordem", "recentes")

    historico_completo = tracking_service.listar_medicoes(user_id)
    historico_filtrado = tracking_service.listar_medicoes(user_id, periodicidade, ordem)
    metas = tracking_service.listar_metas(user_id)

    return render_template(
        "dashboard.html",
        usuario=_usuario_atual(),
        periodicidades=settings.PERIODICIDADES,
        periodicidade=periodicidade,
        ordem=ordem,
        timeline=historico_filtrado,
        grafico=tracking_service.montar_dados_grafico(historico_completo, metas),
        metas=tracking_service.progresso_metas(metas, historico_completo),
        ultima=historico_completo[-1] if historico_completo else None,
        tipos_meta=tracking_service.TIPOS_META,
    )


@user_bp.route("/historico/novo", methods=["POST"])
@login_required
def novo_historico():
    user_id = session["user_id"]
    form = request.form
    arquivo_salvo = None
    try:
        peso = parse_float(form.get("peso"), "Peso", 20, 400)
        periodicidade = parse_periodicidade(form.get("periodicidade"))
        observacoes = (form.get("observacoes") or "").strip()[:500]

        usuario = _usuario_atual()
        if not usuario:
            raise ValidationError("Usuário não encontrado.")
        metricas = calcular_metricas(peso, usuario["altura"], usuario["idade"], usuario["sexo"])

        historico_id = tracking_service.gerar_historico_id(user_id)
        url_foto, caminho_fisico = salvar_foto_medicao(
            user_id, historico_id, request.files.get("foto")
        )
        arquivo_salvo = caminho_fisico
        tracking_service.criar_medicao(
            user_id, historico_id, metricas, periodicidade, observacoes, url_foto
        )
    except ValidationError as erro:
        if arquivo_salvo:
            remover_arquivo(arquivo_salvo)
        flash(str(erro), "danger")
        return redirect(url_for("user.dashboard") + "#registro")

    flash(
        f"Medição salva! IMC {metricas['imc']} ({metricas['classificacao_imc']}) · "
        f"Gordura {metricas['percentual_gordura']}% ({metricas['classificacao_gordura']}).",
        "success",
    )
    return redirect(url_for("user.dashboard") + "#linha-do-tempo")


@user_bp.route("/historico/<historico_id>/excluir", methods=["POST"])
@login_required
def excluir_historico(historico_id):
    try:
        registro = tracking_service.excluir_medicao(session["user_id"], historico_id)
    except ValidationError as erro:
        flash(str(erro), "danger")
        return redirect(url_for("user.dashboard"))
    if registro.get("url_foto"):
        remover_arquivo(os.path.join(settings.BASE_DIR, "static", registro["url_foto"]))
    flash("Medição removida.", "info")
    return redirect(url_for("user.dashboard") + "#linha-do-tempo")


@user_bp.route("/metas", methods=["POST"])
@login_required
def nova_meta():
    try:
        titulo = request.form.get("titulo", "")
        tipo = request.form.get("tipo", "")
        valor_alvo = parse_float(request.form.get("valor_alvo"), "Valor alvo", 0.1, 500)
        prazo = request.form.get("prazo", "")
        tracking_service.criar_meta(session["user_id"], titulo, tipo, valor_alvo, prazo)
        flash("Meta adicionada.", "success")
    except ValidationError as erro:
        flash(str(erro), "danger")
    return redirect(url_for("user.dashboard") + "#metas")


@user_bp.route("/metas/<meta_id>/alternar", methods=["POST"])
@login_required
def alternar_meta(meta_id):
    try:
        concluida = tracking_service.alternar_meta(session["user_id"], meta_id)
        flash("Meta marcada como concluída." if concluida else "Meta reaberta.", "success")
    except ValidationError as erro:
        flash(str(erro), "danger")
    return redirect(url_for("user.dashboard") + "#metas")


@user_bp.route("/metas/<meta_id>/excluir", methods=["POST"])
@login_required
def excluir_meta(meta_id):
    try:
        tracking_service.excluir_meta(session["user_id"], meta_id)
        flash("Meta removida.", "info")
    except ValidationError as erro:
        flash(str(erro), "danger")
    return redirect(url_for("user.dashboard") + "#metas")


@user_bp.route("/perfil", methods=["GET", "POST"])
@login_required
def perfil():
    usuario = _usuario_atual()
    if not usuario:
        session.clear()
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        form = request.form
        try:
            nome = parse_nome(form.get("nome"))
            idade = parse_int(form.get("idade"), "Idade", 1, 120)
            sexo = parse_sexo(form.get("sexo"))
            altura = parse_float(form.get("altura"), "Altura", 0.5, 2.5)
            nova_senha = form.get("nova_senha") or ""
            atualizado = auth_service.atualizar_perfil(
                session["user_id"], nome, idade, sexo, altura,
                senha_atual=form.get("senha_atual"), nova_senha=nova_senha or None,
            )
        except ValidationError as erro:
            flash(str(erro), "danger")
            return redirect(url_for("user.perfil"))

        session["nome"] = atualizado["nome"]
        flash("Dados atualizados com sucesso.", "success")
        return redirect(url_for("user.perfil"))

    return render_template("profile.html", usuario=usuario, ideal=peso_ideal(usuario["altura"]))


@user_bp.route("/perfil/desativar", methods=["POST"])
@login_required
def desativar_conta():
    if request.form.get("confirmar") != "sim":
        flash("Confirme a desativação marcando a caixa de confirmação.", "warning")
        return redirect(url_for("user.perfil"))
    auth_service.desativar_conta(session["user_id"])
    session.clear()
    flash("Sua conta foi desativada.", "info")
    return redirect(url_for("public.index"))
