# Portal Saúde & Bem-Estar

Aplicação web monolítica em **Python (Flask)** com templates **Jinja2**, banco de dados **Firebase Firestore** e fotos corporais salvas no servidor. Permite calcular IMC e percentual de gordura, registrar medições com foto, acompanhar a evolução em gráfico cruzado com metas e visualizar uma linha do tempo fotográfica.

---

## 1. Funcionalidades

| Área | O que faz |
|---|---|
| Público | Início, Sobre (equipe e tecnologias) e calculadora rápida de IMC/gordura (não persiste) |
| Cadastro e login | Senha com `pbkdf2:sha256`, botão de olho, alerta de Caps Lock, e-mail mantido em caso de erro |
| Painel do usuário | Registro de medição (Diário/Semanal/Quinzenal/Mensal) com foto obrigatória |
| Gráfico | Peso e % de gordura por periodicidade, com linhas-alvo das metas ativas (Chart.js) |
| Metas | Criar, concluir, reabrir e remover metas com barra de progresso |
| Linha do tempo | Fotos em ordem cronológica com métricas de cada registro |
| Perfil | Editar dados biométricos, trocar senha (exige a senha atual) e desativar a conta (soft delete) |
| Administração | Indicadores do sistema, ativar/desativar usuários e alternar perfil user/admin |

## 2. Arquitetura e estrutura de pastas

```
portal-saude/
├── app.py                    # Entrada Flask: factory, context_processor, CSRF, erros, CLI
├── config/
│   ├── settings.py           # SECRET_KEY, UPLOAD_BASE_DIR, extensões, periodicidades
│   └── firebase_config.py    # Inicializa firebase-admin (JSON por env ou arquivo local)
├── services/
│   ├── auth_service.py       # Hash, cadastro, login, perfil e coleção 'usuarios'
│   ├── saude_service.py      # IMC, classificação OMS, peso ideal, Deurenberg, progresso de metas
│   └── tracking_service.py   # Coleções 'historico_medidas' e 'metas'
├── routes/                   # Blueprints
│   ├── public_routes.py      # /, /sobre, /calcular
│   ├── auth_routes.py        # /login, /register, /logout
│   ├── user_routes.py        # /dashboard, /historico/novo, /metas, /perfil
│   └── admin_routes.py       # /admin/dashboard, /admin/usuario/<id>/...
├── utils/
│   ├── decorators.py         # @login_required (401) e @admin_required (403)
│   ├── validators.py         # Validação dos formulários
│   ├── uploads.py            # Validação (extensão + assinatura do arquivo) e gravação das fotos
│   └── security.py           # Token CSRF na sessão
├── templates/                # base.html, header.html e as telas (herança Jinja2)
├── static/
│   ├── css/base.css          # Globais: navbar, rodapé, layout, alertas
│   ├── css/style.css         # Cards, formulários, gráficos, timeline, admin
│   ├── js/auth.js            # Olho da senha, Caps Lock, confirmações
│   ├── js/charts.js          # Gráfico evolutivo vs. metas
│   ├── images/               # logo.png, default_avatar.png
│   └── uploads/evolucao/     # <user_id>/<historico_id>.<ext> (criado dinamicamente)
├── tests/                    # 41 testes automatizados (com Firestore em memória)
├── Procfile                  # Render: web: gunicorn app:app
├── vercel.json               # Deploy opcional na Vercel
├── requirements.txt
└── .env.example
```

### Modelo de dados (Firestore, coleções de nível raiz)

- **`usuarios`** (doc id = `user_id`): `nome`, `email`, `senha_hash`, `idade`, `sexo` (1 = masculino, 0 = feminino), `altura`, `role` (`user`/`admin`), `data_cadastro`, `ativo`.
- **`historico_medidas`** (doc id = `historico_id`): `user_id`, `peso`, `altura`, `imc`, `classificacao_imc`, `percentual_gordura`, `classificacao_gordura`, `periodicidade`, `url_foto`, `observacoes`, `data_registro`.
- **`metas`** (doc id = `meta_id`): `user_id`, `titulo`, `tipo` (`gordura` ou `peso`), `valor_alvo`, `prazo`, `concluida`, `data_criacao`.

As consultas usam apenas `.where('user_id', '==', ...)` e a ordenação é feita em Python, para não exigir índices compostos.

### Fotos

Salvas em `static/uploads/evolucao/<user_id>/<historico_id>.<ext>`, com `url_foto = uploads/evolucao/<user_id>/<historico_id>.<ext>` gravado no Firestore. Só são aceitos `.jpg`, `.jpeg`, `.png` e `.webp`, e o conteúdo do arquivo também é verificado (assinatura binária), não apenas a extensão.

## 3. Como rodar localmente

```bash
python -m venv venv
source venv/bin/activate           # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env               # e preencha SECRET_KEY
# Coloque o JSON da conta de serviço do Firebase como firebase-credentials.json
# (ou defina FIREBASE_CREDENTIALS_JSON no .env)

flask --app app run --debug        # http://localhost:5000
```

Sem credenciais do Firebase, as páginas públicas (início, sobre e calculadora) continuam funcionando. As telas que acessam o banco mostram a mensagem "Serviço indisponível" (HTTP 503).

### Configurar o Firebase

1. Crie um projeto no [Firebase Console](https://console.firebase.google.com) e ative o **Cloud Firestore** (modo produção).
2. Em *Configurações do projeto → Contas de serviço*, clique em **Gerar nova chave privada** e salve o JSON.
3. Use esse JSON como `firebase-credentials.json` (local) ou cole o conteúdo em uma linha na variável `FIREBASE_CREDENTIALS_JSON` (produção).

As coleções são criadas automaticamente na primeira escrita; não é preciso criá-las manualmente.

### Criar um administrador

Cadastre a conta normalmente pelo site e depois execute:

```bash
flask --app app promover-admin email@exemplo.com
```

## 4. Testes

```bash
pip install pytest
python -m pytest -q
```

Os testes usam um Firestore em memória (`tests/fake_firestore.py`), então não precisam de conexão com o Firebase. Eles cobrem as fórmulas de saúde, o fluxo de cadastro/login, os decoradores (401/403), o CSRF, o upload de fotos (incluindo arquivos falsos), metas, desativação de conta e o painel admin.

## 5. Deploy

### Render (recomendado)

1. Suba o projeto para o GitHub (o `.gitignore` já exclui `.env`, credenciais e fotos).
2. No Render, crie um **Web Service** apontando para o repositório.
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn app:app` (também está no `Procfile`)
3. Em *Environment*, cadastre:
   - `SECRET_KEY`: uma chave aleatória longa
   - `FIREBASE_CREDENTIALS_JSON`: o conteúdo completo do JSON da conta de serviço, em uma linha

**Atenção ao disco efêmero:** no plano gratuito, as fotos gravadas em `static/uploads/` são apagadas quando o container reinicia ou é reimplantado. Os registros no Firestore continuam, mas a imagem pode sumir. As tags `<img>` usam `onerror` para mostrar um avatar padrão nesses casos. Para fotos permanentes, o caminho é migrar o armazenamento para o Firebase Storage ou um bucket S3.

### Vercel (alternativa)

Use o `vercel.json` incluído, cadastre as mesmas variáveis e faça o deploy. Na Vercel o sistema de arquivos também é efêmero, então as fotos têm o mesmo limite.

## 6. Segurança implementada

- Senhas com `generate_password_hash(..., method='pbkdf2:sha256')`; `senha_hash` nunca vai para templates ou sessão.
- Sessão assinada (`flask.session`) com apenas `user_id`, `nome`, `email` e `role`; cookies `HttpOnly` e `SameSite=Lax`.
- Proteção CSRF em todos os formulários POST.
- Contas desativadas não conseguem entrar; administradores não podem desativar a própria conta.
- Cabeçalhos `X-Content-Type-Options`, `X-Frame-Options` e `Referrer-Policy`.
- Limite de 8 MB por foto e validação do tipo real do arquivo.
- Usuários só acessam os próprios registros e metas (a checagem é feita no servidor).

## 7. Fórmulas

- **IMC** = peso / altura². Classificação pela OMS: Magreza (< 18,5), Normal (18,5–24,9), Sobrepeso (25–29,9), Obesidade (≥ 30).
- **Peso ideal**: faixa do IMC 18,5 a 24,9 e valor central para IMC 22.
- **Percentual de gordura (Deurenberg)**: `%Gordura = 1,20 × IMC + 0,23 × Idade − 10,8 × Sexo − 5,4` (Sexo = 1 para homens e 0 para mulheres).
- **Classificação da gordura** (tabela do ACE, configurável em `services/saude_service.py`):

| Classificação | Homens | Mulheres |
|---|---|---|
| Essencial | até 5% | até 13% |
| Atlético | até 13% | até 20% |
| Fitness | até 17% | até 24% |
| Aceitável | até 24% | até 31% |
| Obesidade | acima de 24% | acima de 31% |

## 8. Status do projeto (critérios de avaliação)

### Concluído

- [x] Estrutura modular: `config/`, `services/`, `routes/` (Blueprints), `utils/`
- [x] Herança Jinja2 (`base.html` + `header.html`) com menu dinâmico por perfil
- [x] Coleções `usuarios`, `historico_medidas` e `metas` vinculadas por `user_id`
- [x] Fotos em `static/uploads/evolucao/<user_id>/<historico_id>.<ext>`, com `url_foto` gravado no Firestore
- [x] Hash `pbkdf2:sha256`, `flask.session`, `@login_required` (401) e `@admin_required` (403)
- [x] Botão de olho e detector de Caps Lock no login (e nos formulários de senha)
- [x] Calculadora pública que não persiste dados; rota `/math` removida
- [x] Registro unificado com foto obrigatória e periodicidade
- [x] Gráfico Chart.js de peso e % gordura cruzado com as metas ativas
- [x] Linha do tempo fotográfica com filtros de ordem e periodicidade
- [x] Perfil com edição, troca de senha e desativação (soft delete)
- [x] Painel admin com indicadores e gestão de usuários
- [x] Procfile (`gunicorn app:app`), `vercel.json`, `.gitignore` e `.env.example`
- [x] 41 testes automatizados passando

### Pendente (depende de ação no seu ambiente)

- [ ] **Conectar ao seu projeto Firebase real**: gerar a chave de serviço e configurar `FIREBASE_CREDENTIALS_JSON`. Os testes usam um banco em memória, então a integração real ainda precisa ser validada no seu projeto.
- [ ] **Publicar no Render ou na Vercel** e obter a URL pública. Isso exige sua conta e não pode ser feito a partir do código.
- [ ] **Validar visualmente no navegador** (layout, gráfico e menus em celular). A verificação automática cobre o HTML e a lógica, não a aparência final.
- [ ] **Criar o primeiro administrador** com `flask --app app promover-admin <email>` após o cadastro.

### Melhorias sugeridas (além do escopo do PDF)

- Limite de tentativas de login (proteção contra força bruta).
- Migrar as fotos para Firebase Storage, para que não se percam no disco efêmero.
- Editar uma medição já registrada (hoje é possível excluir e criar outra).
- Recuperação de senha por e-mail.

## 9. Observação sobre o exemplo do PDF

O exemplo da seção de Firestore (peso 70,5 kg, 1,75 m, 25 anos, homem) dá IMC 23,02 (confere), mas a fórmula de Deurenberg resulta em **17,2%** e não nos 18,4% mostrados no exemplo. Os valores do PDF são ilustrativos, e a implementação segue a fórmula descrita no documento. Se a sua disciplina usar outra tabela de classificação de gordura, basta ajustar `FAIXAS_GORDURA` em `services/saude_service.py`.

