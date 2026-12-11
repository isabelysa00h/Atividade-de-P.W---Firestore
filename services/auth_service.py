"""Cadastro, login, perfil e gestão da coleção 'usuarios' no Firestore."""
import uuid
from datetime import datetime

from werkzeug.security import check_password_hash, generate_password_hash

from config.firebase_config import get_db
from utils.validators import ValidationError, validate_password

COLECAO = "usuarios"


class AuthError(ValidationError):
    """Erro de regra de negócio em autenticação (e-mail duplicado, senha errada...)."""


def hash_senha(senha):
    return generate_password_hash(senha, method="pbkdf2:sha256")


def _agora():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def public_user(dados):
    """Remove campos sensíveis antes de enviar o usuário a templates ou sessão."""
    if not dados:
        return None
    return {k: v for k, v in dados.items() if k != "senha_hash"}


def buscar_usuario(user_id):
    """Dados públicos do usuário (sem senha_hash)."""
    snap = get_db().collection(COLECAO).document(user_id).get()
    return public_user(snap.to_dict()) if snap.exists else None


def buscar_por_email(email):
    resultados = get_db().collection(COLECAO).where("email", "==", email).stream()
    for doc in resultados:
        return doc.to_dict()
    return None


def cadastrar_usuario(nome, email, idade, sexo, altura, senha):
    validate_password(senha)
    if buscar_por_email(email):
        raise AuthError("Já existe uma conta com este e-mail.")

    user_id = f"usr-{uuid.uuid4().hex[:8]}"
    dados = {
        "user_id": user_id,
        "nome": nome,
        "email": email,
        "senha_hash": hash_senha(senha),
        "idade": idade,
        "sexo": sexo,
        "altura": altura,
        "role": "user",
        "data_cadastro": _agora(),
        "ativo": True,
    }
    get_db().collection(COLECAO).document(user_id).set(dados)
    return public_user(dados)


def autenticar(email, senha):
    """Retorna o usuário público se as credenciais forem válidas e a conta estiver ativa."""
    dados = buscar_por_email(email)
    if not dados or not check_password_hash(dados.get("senha_hash", ""), senha or ""):
        raise AuthError("E-mail ou senha incorretos.")
    if dados.get("ativo") is not True:
        raise AuthError("Esta conta está desativada. Entre em contato com o administrador.")
    return public_user(dados)


def atualizar_perfil(user_id, nome, idade, sexo, altura, senha_atual=None, nova_senha=None):
    doc_ref = get_db().collection(COLECAO).document(user_id)
    snap = doc_ref.get()
    if not snap.exists:
        raise AuthError("Usuário não encontrado.")
    atual = snap.to_dict()

    alteracoes = {"nome": nome, "idade": idade, "sexo": sexo, "altura": altura}
    if nova_senha:
        if not check_password_hash(atual.get("senha_hash", ""), senha_atual or ""):
            raise AuthError("Senha atual incorreta.")
        validate_password(nova_senha)
        alteracoes["senha_hash"] = hash_senha(nova_senha)

    doc_ref.update(alteracoes)
    atual.update(alteracoes)
    return public_user(atual)


def desativar_conta(user_id):
    """Soft delete: mantém os dados e marca ativo = False."""
    get_db().collection(COLECAO).document(user_id).update({"ativo": False})


def definir_ativo(user_id, ativo):
    get_db().collection(COLECAO).document(user_id).update({"ativo": bool(ativo)})


def definir_role(user_id, role):
    if role not in ("user", "admin"):
        raise AuthError("Perfil inválido.")
    get_db().collection(COLECAO).document(user_id).update({"role": role})


def listar_usuarios():
    usuarios = [public_user(doc.to_dict()) for doc in get_db().collection(COLECAO).stream()]
    return sorted(usuarios, key=lambda u: u.get("data_cadastro", ""), reverse=True)
