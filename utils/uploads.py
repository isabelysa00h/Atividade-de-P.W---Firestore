"""Validação e gravação das fotos corporais por usuário e ID do registro."""
import os

from config import settings
from utils.validators import ValidationError

# Assinaturas (magic bytes) dos formatos aceitos, para não confiar só na extensão.
_SIGNATURES = {
    "jpg": [b"\xff\xd8\xff"],
    "jpeg": [b"\xff\xd8\xff"],
    "png": [b"\x89PNG\r\n\x1a\n"],
    "webp": [b"RIFF"],  # confirmado abaixo com a marca WEBP
}


def extensao_permitida(filename):
    if "." not in (filename or ""):
        return None
    ext = filename.rsplit(".", 1)[1].lower()
    return ext if ext in settings.ALLOWED_EXTENSIONS else None


def _conteudo_confere(ext, header):
    if ext == "webp":
        return header[:4] == b"RIFF" and header[8:12] == b"WEBP"
    return any(header.startswith(sig) for sig in _SIGNATURES[ext])


def salvar_foto_medicao(user_id, historico_id, arquivo):
    """Salva a foto em static/uploads/evolucao/<user_id>/<historico_id>.<ext>.

    Retorna o caminho relativo a /static (campo url_foto), por exemplo
    'uploads/evolucao/usr-001/hist_usr-001_20261203131500.jpg'.
    """
    if arquivo is None or not arquivo.filename:
        raise ValidationError("A foto corporal da medição é obrigatória.")

    ext = extensao_permitida(arquivo.filename)
    if ext is None:
        raise ValidationError("Formato inválido. Envie .jpg, .jpeg, .png ou .webp.")

    header = arquivo.stream.read(16)
    arquivo.stream.seek(0)
    if not _conteudo_confere(ext, header):
        raise ValidationError("O arquivo enviado não é uma imagem válida.")

    pasta_usuario = os.path.join(settings.UPLOAD_BASE_DIR, user_id)
    os.makedirs(pasta_usuario, exist_ok=True)

    nome_arquivo = f"{historico_id}.{ext}"
    caminho_fisico = os.path.join(pasta_usuario, nome_arquivo)
    arquivo.save(caminho_fisico)
    return f"uploads/evolucao/{user_id}/{nome_arquivo}", caminho_fisico


def remover_arquivo(caminho_fisico):
    """Remove um arquivo (usado para desfazer o upload se a gravação no banco falhar)."""
    try:
        os.remove(caminho_fisico)
    except OSError:
        pass
