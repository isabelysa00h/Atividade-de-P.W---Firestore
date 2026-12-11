"""Operações nas coleções 'historico_medidas' e 'metas' no Firestore."""
import uuid
from datetime import datetime

from config.firebase_config import get_db
from services.saude_service import calcular_progresso_meta
from utils.validators import ValidationError

COLECAO_HISTORICO = "historico_medidas"
COLECAO_METAS = "metas"
TIPOS_META = {"gordura": "% de gordura", "peso": "Peso (kg)"}


def _agora():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def gerar_historico_id(user_id):
    """ID único no padrão hist_<user_id>_<AAAAMMDDHHMMSS>, com sufixo se já existir."""
    base = f"hist_{user_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
    historico_id, n = base, 1
    while get_db().collection(COLECAO_HISTORICO).document(historico_id).get().exists:
        n += 1
        historico_id = f"{base}_{n}"
    return historico_id


def criar_medicao(user_id, historico_id, metricas, periodicidade, observacoes, url_foto):
    dados = {
        "historico_id": historico_id,
        "user_id": user_id,
        "peso": metricas["peso"],
        "altura": metricas["altura"],
        "imc": metricas["imc"],
        "classificacao_imc": metricas["classificacao_imc"],
        "percentual_gordura": metricas["percentual_gordura"],
        "classificacao_gordura": metricas["classificacao_gordura"],
        "periodicidade": periodicidade,
        "url_foto": url_foto,
        "observacoes": observacoes,
        "data_registro": _agora(),
    }
    get_db().collection(COLECAO_HISTORICO).document(historico_id).set(dados)
    return dados


def listar_medicoes(user_id, periodicidade=None, ordem="antigas"):
    """Consulta somente por user_id (evita índice composto) e ordena em Python."""
    docs = get_db().collection(COLECAO_HISTORICO).where("user_id", "==", user_id).stream()
    registros = [d.to_dict() for d in docs]
    if periodicidade:
        registros = [r for r in registros if r.get("periodicidade") == periodicidade]
    registros = sorted(registros, key=lambda x: x.get("data_registro", ""))
    if ordem == "recentes":
        registros.reverse()
    return registros


def excluir_medicao(user_id, historico_id):
    """Remove o registro somente se pertencer ao usuário informado."""
    doc_ref = get_db().collection(COLECAO_HISTORICO).document(historico_id)
    snap = doc_ref.get()
    if not snap.exists or snap.to_dict().get("user_id") != user_id:
        raise ValidationError("Registro não encontrado.")
    doc_ref.delete()
    return snap.to_dict()


def contar_medicoes():
    return sum(1 for _ in get_db().collection(COLECAO_HISTORICO).stream())


def criar_meta(user_id, titulo, tipo, valor_alvo, prazo):
    if tipo not in TIPOS_META:
        raise ValidationError("Selecione o tipo de meta.")
    if not titulo or len(titulo.strip()) < 3:
        raise ValidationError("Descreva a meta com pelo menos 3 caracteres.")
    if valor_alvo <= 0:
        raise ValidationError("O valor alvo deve ser maior que zero.")

    meta_id = f"meta_{uuid.uuid4().hex[:10]}"
    dados = {
        "meta_id": meta_id,
        "user_id": user_id,
        "titulo": titulo.strip(),
        "tipo": tipo,
        "valor_alvo": float(valor_alvo),
        "prazo": prazo or "",
        "concluida": False,
        "data_criacao": _agora(),
    }
    get_db().collection(COLECAO_METAS).document(meta_id).set(dados)
    return dados


def listar_metas(user_id):
    docs = get_db().collection(COLECAO_METAS).where("user_id", "==", user_id).stream()
    return sorted((d.to_dict() for d in docs), key=lambda m: m.get("data_criacao", ""))


def alternar_meta(user_id, meta_id):
    doc_ref = get_db().collection(COLECAO_METAS).document(meta_id)
    snap = doc_ref.get()
    if not snap.exists or snap.to_dict().get("user_id") != user_id:
        raise ValidationError("Meta não encontrada.")
    novo_estado = not snap.to_dict().get("concluida", False)
    doc_ref.update({"concluida": novo_estado})
    return novo_estado


def excluir_meta(user_id, meta_id):
    doc_ref = get_db().collection(COLECAO_METAS).document(meta_id)
    snap = doc_ref.get()
    if not snap.exists or snap.to_dict().get("user_id") != user_id:
        raise ValidationError("Meta não encontrada.")
    doc_ref.delete()


def montar_dados_grafico(historico, metas):
    """Dados prontos para o Chart.js: séries de peso e % gordura e linhas-alvo das metas ativas."""
    pontos = [
        {
            "label": r["data_registro"][:10],
            "data": r["data_registro"],
            "periodicidade": r.get("periodicidade", "mensal"),
            "peso": r.get("peso"),
            "gordura": r.get("percentual_gordura"),
        }
        for r in historico
    ]
    metas_ativas = [
        {
            "titulo": m["titulo"],
            "tipo": m["tipo"],
            "valor_alvo": m["valor_alvo"],
        }
        for m in metas
        if not m.get("concluida")
    ]
    return {"pontos": pontos, "metas": metas_ativas}


def progresso_metas(metas, historico):
    return [{**m, "progresso": calcular_progresso_meta(m, historico)} for m in metas]
