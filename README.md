# Portal Saúde & Bem-Estar

Aplicação web monolítica em **Python (Flask)** com templates **Jinja2**, banco de dados **Firebase Firestore** e fotos corporais salvas no servidor. Permite calcular IMC e percentual de gordura, registrar medições com foto, acompanhar a evolução em gráfico cruzado com metas e visualizar uma linha do tempo fotográfica.

## 1. Arquitetura e estrutura de pastas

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



ura, basta ajustar `FAIXAS_GORDURA` em `services/saude_service.py`.

