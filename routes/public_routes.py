"""Rotas públicas: início, sobre e calculadora rápida (sem persistência)."""
from flask import Blueprint, flash, render_template, request

from services.saude_service import calcular_metricas
from utils.validators import ValidationError, parse_float, parse_int, parse_sexo

public_bp = Blueprint("public", __name__)


@public_bp.route("/")
def index():
    return render_template("index.html", resultado=None, valores={})


@public_bp.route("/sobre")
def sobre():
    return render_template("sobre.html")


@public_bp.route("/calcular", methods=["POST"])
def calcular():
    valores = {k: request.form.get(k, "") for k in ("peso", "altura", "idade", "sexo")}
    try:
        peso = parse_float(valores["peso"], "Peso", 20, 400)
        altura = parse_float(valores["altura"], "Altura", 0.5, 2.5)
        idade = parse_int(valores["idade"], "Idade", 1, 120)
        sexo = parse_sexo(valores["sexo"])
    except ValidationError as erro:
        flash(str(erro), "danger")
        return render_template("index.html", resultado=None, valores=valores), 400

    resultado = calcular_metricas(peso, altura, idade, sexo)
    return render_template("index.html", resultado=resultado, valores=valores)
