"""Validação de dados de formulário."""
import re

from config import settings

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LEN = 6


class ValidationError(ValueError):
    """Erro de validação com mensagem amigável para o usuário."""


def parse_float(value, campo, minimo, maximo):
    texto = (value or "").strip().replace(",", ".")
    try:
        numero = float(texto)
    except ValueError:
        raise ValidationError(f"Informe um valor numérico válido para {campo}.")
    if not (minimo <= numero <= maximo):
        raise ValidationError(
            f"{campo} deve estar entre {minimo} e {maximo}."
        )
    return numero


def parse_int(value, campo, minimo, maximo):
    numero = parse_float(value, campo, minimo, maximo)
    if numero != int(numero):
        raise ValidationError(f"{campo} deve ser um número inteiro.")
    return int(numero)


def parse_sexo(value):
    """Converte 'masculino'/'feminino' (ou 1/0) para 1 (homem) ou 0 (mulher)."""
    valor = (value or "").strip().lower()
    if valor in ("masculino", "m", "1", "homem"):
        return 1
    if valor in ("feminino", "f", "0", "mulher"):
        return 0
    raise ValidationError("Selecione o sexo.")


def parse_email(value):
    email = (value or "").strip().lower()
    if not EMAIL_RE.match(email):
        raise ValidationError("Informe um e-mail válido.")
    return email


def validate_password(senha):
    if not senha or len(senha) < MIN_PASSWORD_LEN:
        raise ValidationError(
            f"A senha deve ter pelo menos {MIN_PASSWORD_LEN} caracteres."
        )
    return senha


def parse_periodicidade(value):
    valor = (value or "").strip().lower()
    if valor not in settings.PERIODICIDADES:
        raise ValidationError("Selecione uma periodicidade válida.")
    return valor


def parse_nome(value):
    nome = (value or "").strip()
    if len(nome) < 2 or len(nome) > 120:
        raise ValidationError("Informe um nome entre 2 e 120 caracteres.")
    return nome
