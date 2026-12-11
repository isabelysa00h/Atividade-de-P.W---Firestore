import io


from tests.conftest import cadastrar, fazer_login, pegar_csrf

PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
JPG_BYTES = b"\xff\xd8\xff\xe0" + b"\x00" * 32


def foto(nome="foto.jpg", conteudo=JPG_BYTES):
    return (io.BytesIO(conteudo), nome)


def test_rota_math_foi_removida(client):
    assert client.get("/math").status_code == 404


def test_pagina_inicial_e_sobre(client):
    assert client.get("/").status_code == 200
    assert client.get("/sobre").status_code == 200


def test_calculadora_publica_nao_persiste(client, fake_db):
    token = pegar_csrf(client, "/")
    resp = client.post("/calcular", data={"csrf_token": token, "peso": "70.5", "altura": "1.75", "idade": "25", "sexo": "masculino"})
    assert resp.status_code == 200
    assert b"23.02" in resp.data
    assert fake_db.raw("usuarios") == {}
    assert fake_db.raw("historico_medidas") == {}


def test_calculadora_rejeita_valor_invalido(client):
    token = pegar_csrf(client, "/")
    resp = client.post("/calcular", data={"csrf_token": token, "peso": "abc", "altura": "1.75", "idade": "25", "sexo": "masculino"})
    assert resp.status_code == 400


def test_post_sem_csrf_e_bloqueado(client):
    resp = client.post("/login", data={"email": "a@b.com", "senha": "x"})
    assert resp.status_code == 400


def test_cadastro_salva_usuario_com_hash_e_loga(client, fake_db):
    resp = cadastrar(client)
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/dashboard")
    usuarios = list(fake_db.raw("usuarios").values())
    assert len(usuarios) == 1
    assert usuarios[0]["senha_hash"].startswith("pbkdf2:sha256:")
    assert usuarios[0]["sexo"] == 1 and usuarios[0]["ativo"] is True and usuarios[0]["role"] == "user"


def test_cadastro_nao_repete_email(client):
    cadastrar(client)
    client.get("/logout")
    resp = cadastrar(client)
    assert resp.status_code == 400
    assert "Já existe uma conta" in resp.get_data(as_text=True)


def test_login_senha_errada_mantem_email_e_retorna_401(client):
    cadastrar(client)
    client.get("/logout")
    resp = fazer_login(client, senha="errada")
    assert resp.status_code == 401
    assert 'value="maykol@gmail.com"' in resp.get_data(as_text=True)


def test_senha_hash_nunca_aparece_nas_paginas(client):
    cadastrar(client)
    html = client.get("/perfil").get_data(as_text=True)
    assert "pbkdf2" not in html and "senha_hash" not in html


def test_login_required_retorna_401_sem_sessao(client):
    resp = client.get("/dashboard")
    assert resp.status_code == 401


def test_admin_required_retorna_403_para_usuario_comum(client):
    cadastrar(client)
    assert client.get("/admin/dashboard").status_code == 403


def test_admin_sem_sessao_retorna_401(client):
    assert client.get("/admin/dashboard").status_code == 401


def test_registro_de_medicao_salva_foto_no_padrao_e_firestore(client, fake_db, upload_dir):
    cadastrar(client)
    token = pegar_csrf(client, "/dashboard")
    resp = client.post(
        "/historico/novo",
        data={"csrf_token": token, "peso": "70.5", "periodicidade": "mensal",
              "observacoes": "Medição em jejum", "foto": foto()},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 302
    registros = list(fake_db.raw("historico_medidas").values())
    assert len(registros) == 1
    reg = registros[0]
    assert reg["historico_id"].startswith("hist_usr-")
    assert reg["url_foto"] == f"uploads/evolucao/{reg['user_id']}/{reg['historico_id']}.jpg"
    import os
    assert os.path.exists(os.path.join(upload_dir, reg["user_id"], reg["historico_id"] + ".jpg"))
    assert reg["imc"] == 23.02 and reg["classificacao_imc"] == "Normal"


def test_registro_sem_foto_e_recusado(client, fake_db):
    cadastrar(client)
    token = pegar_csrf(client, "/dashboard")
    client.post("/historico/novo", data={"csrf_token": token, "peso": "70", "periodicidade": "mensal"},
                content_type="multipart/form-data")
    assert fake_db.raw("historico_medidas") == {}


def test_arquivo_com_extensao_falsa_e_recusado(client, fake_db):
    cadastrar(client)
    token = pegar_csrf(client, "/dashboard")
    client.post("/historico/novo",
                data={"csrf_token": token, "peso": "70", "periodicidade": "mensal",
                      "foto": foto("virus.jpg", b"MZ-executavel")},
                content_type="multipart/form-data")
    assert fake_db.raw("historico_medidas") == {}


def test_extensao_nao_permitida_e_recusada(client, fake_db):
    cadastrar(client)
    token = pegar_csrf(client, "/dashboard")
    client.post("/historico/novo",
                data={"csrf_token": token, "peso": "70", "periodicidade": "mensal",
                      "foto": foto("doc.gif", b"GIF89a")},
                content_type="multipart/form-data")
    assert fake_db.raw("historico_medidas") == {}


def test_dashboard_mostra_grafico_metas_e_timeline(client):
    cadastrar(client)
    token = pegar_csrf(client, "/dashboard")
    client.post("/historico/novo", data={"csrf_token": token, "peso": "70.5", "periodicidade": "mensal", "foto": foto()},
                content_type="multipart/form-data")
    token = pegar_csrf(client, "/dashboard")
    client.post("/metas", data={"csrf_token": token, "titulo": "Atingir 18% de gordura corporal",
                                "tipo": "gordura", "valor_alvo": "18", "prazo": "2027-02-01"})
    html = client.get("/dashboard").get_data(as_text=True)
    assert 'id="dados-grafico"' in html
    assert "Atingir 18% de gordura corporal" in html
    assert "uploads/evolucao/" in html


def test_meta_concluir_e_excluir(client, fake_db):
    cadastrar(client)
    token = pegar_csrf(client, "/dashboard")
    client.post("/metas", data={"csrf_token": token, "titulo": "Chegar a 69 kg", "tipo": "peso", "valor_alvo": "69"})
    meta_id = list(fake_db.raw("metas").keys())[0]
    token = pegar_csrf(client, "/dashboard")
    client.post(f"/metas/{meta_id}/alternar", data={"csrf_token": token})
    assert fake_db.raw("metas")[meta_id]["concluida"] is True
    token = pegar_csrf(client, "/dashboard")
    client.post(f"/metas/{meta_id}/excluir", data={"csrf_token": token})
    assert fake_db.raw("metas") == {}


def test_desativar_conta_faz_soft_delete_e_limpa_sessao(client, fake_db):
    cadastrar(client)
    token = pegar_csrf(client, "/perfil")
    resp = client.post("/perfil/desativar", data={"csrf_token": token, "confirmar": "sim"})
    assert resp.status_code == 302
    usuario = list(fake_db.raw("usuarios").values())[0]
    assert usuario["ativo"] is False
    assert client.get("/dashboard").status_code == 401


def test_conta_desativada_nao_consegue_logar(client, fake_db):
    cadastrar(client)
    usuario = list(fake_db.raw("usuarios").values())[0]
    usuario["ativo"] = False
    client.get("/logout")
    resp = fazer_login(client)
    assert resp.status_code == 401
    assert "desativada" in resp.get_data(as_text=True)


def test_perfil_altera_dados_e_senha_exige_senha_atual(client, fake_db):
    cadastrar(client)
    token = pegar_csrf(client, "/perfil")
    client.post("/perfil", data={"csrf_token": token, "nome": "Maykol S.", "idade": "26", "sexo": "masculino",
                                 "altura": "1.80", "senha_atual": "errada", "nova_senha": "nova12345"})
    usuario = list(fake_db.raw("usuarios").values())[0]
    # senha atual errada: nenhuma alteração deve ser gravada (atômico)
    assert usuario["idade"] == 25 and usuario["altura"] == 1.75
    token = pegar_csrf(client, "/perfil")
    client.post("/perfil", data={"csrf_token": token, "nome": "Maykol S.", "idade": "26", "sexo": "masculino",
                                 "altura": "1.80", "senha_atual": "segredo123", "nova_senha": "nova12345"})
    usuario = list(fake_db.raw("usuarios").values())[0]
    assert usuario["idade"] == 26 and usuario["altura"] == 1.8
    client.get("/logout")
    assert fazer_login(client, senha="nova12345").status_code == 302


def test_admin_pode_gerenciar_usuarios(client, fake_db):
    cadastrar(client, email="admin@x.com")
    usuario_admin = list(fake_db.raw("usuarios").values())[0]
    usuario_admin["role"] = "admin"
    client.get("/logout")
    client.get("/")
    fazer_login(client, email="admin@x.com")
    cadastrar_usuario_extra(client, fake_db)
    resp = client.get("/admin/dashboard")
    assert resp.status_code == 200
    comum = [u for u in fake_db.raw("usuarios").values() if u["email"] == "comum@x.com"][0]
    token = pegar_csrf(client, "/admin/dashboard")
    client.post(f"/admin/usuario/{comum['user_id']}/ativo", data={"csrf_token": token})
    assert comum["ativo"] is False
    token = pegar_csrf(client, "/admin/dashboard")
    client.post(f"/admin/usuario/{comum['user_id']}/perfil", data={"csrf_token": token})
    assert comum["role"] == "admin"


def cadastrar_usuario_extra(client, fake_db):
    client.get("/logout")
    client.get("/")
    cadastrar(client, email="comum@x.com", senha="senha1234")
    client.get("/logout")
    fazer_login(client, email="admin@x.com")


def test_admin_nao_pode_desativar_a_si_mesmo(client, fake_db):
    cadastrar(client, email="admin@x.com")
    list(fake_db.raw("usuarios").values())[0]["role"] = "admin"
    client.get("/logout")
    fazer_login(client, email="admin@x.com")
    uid = [u for u in fake_db.raw("usuarios").values()][0]["user_id"]
    token = pegar_csrf(client, "/admin/dashboard")
    client.post(f"/admin/usuario/{uid}/ativo", data={"csrf_token": token})
    assert fake_db.raw("usuarios")[uid]["ativo"] is True


def test_firestore_indisponivel_mostra_503(client, monkeypatch):
    from config import firebase_config
    firebase_config.set_db(None)
    monkeypatch.setattr(firebase_config.settings, "FIREBASE_CREDENTIALS_PATH", "/nao/existe.json")
    monkeypatch.delenv("FIREBASE_CREDENTIALS_JSON", raising=False)
    cadastrar_resp = client.get("/login")
    assert cadastrar_resp.status_code == 200
    token = pegar_csrf(client, "/login")
    resp = client.post("/login", data={"csrf_token": token, "email": "a@b.com", "senha": "x"})
    assert resp.status_code == 503


def test_comando_promover_admin(app, client, fake_db):
    cadastrar(client, email="novo@x.com")
    client.get("/logout")
    runner = app.test_cli_runner()
    resultado = runner.invoke(args=["promover-admin", "novo@x.com"])
    assert "agora é administrador" in resultado.output
    assert list(fake_db.raw("usuarios").values())[0]["role"] == "admin"
