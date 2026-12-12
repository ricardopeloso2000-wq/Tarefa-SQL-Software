# Monitoramento de Cadeia de Frio no HU — Integração de Sistemas

Trabalho Prático de Fundamentos de Software e Arquitetura (USP – Poli/PSI).

Ecossistema que simula um controlador de sensores (temperatura, umidade, porta e energia) de câmaras frias e refrigeradores do HU. O controlador lê as leituras de um **SQLite local**, envia-as por **HTTPie** a uma **API REST Flask**, que as grava em **PostgreSQL**, avalia regras de alarme e aciona uma segunda API que simula o envio de e-mails de alarmes críticos.

## Tecnologias

Python 3 · Flask · Flask-HTTPAuth · Gunicorn · PostgreSQL 16 · SQLite · psycopg 3 · HTTPie · Faker · python-dotenv · Docker / Docker Compose. Acesso a dados com classes DAO e SQL explícito (sem ORM).

## Arquitetura

```mermaid
flowchart LR
    subgraph C["Contêiner controlador"]
        S[(SQLite controlador.db)]
        P["main.py + HTTPie"]
        S --> P
    end
    subgraph G["Contêiner api_gestao :5000"]
        GA["Flask / Gunicorn"]
    end
    subgraph N["Contêiner api_notificacao :5001"]
        NA["Flask / Gunicorn"]
    end
    subgraph D["Contêiner db"]
        PG[(PostgreSQL)]
    end
    P -- "HTTP POST /status  X-Controlador-API-Key" --> GA
    GA -- "HTTP POST /notificar  X-Internal-API-Key" --> NA
    GA -- "SQL (psycopg)" --> PG
    NA -- "SQL (psycopg)" --> PG
    U["Cliente HTTPie / usuário"] -- "HTTP  X-API-Key + Basic" --> GA
    U -- "HTTP  X-API-Key + Basic admin" --> NA
```

| Contêiner | Pasta | Função |
| --- | --- | --- |
| `controlador` | `controlador/` | Cria e popula o SQLite com Faker (100 leituras, semente 42) e envia cada leitura com HTTPie |
| `api_gestao` | `api_gestao/` | API REST principal: recebe leituras, gera ocorrências de alarme, CRUD de dispositivos/usuários e consultas |
| `api_notificacao` | `api_notificacao/` | Simula envio de e-mail (≈80% de sucesso) para operadores e audita as entregas |
| `db` | `sql/` | PostgreSQL 16; esquema carregado por `sql/schema_postgres.sql` |

## Estrutura do repositório

```text
.
├── api_gestao/          # Flask + DAO (Dockerfile, requirements.txt, código)
├── api_notificacao/     # Flask + DAO (Dockerfile, requirements.txt, código)
├── controlador/         # Simulador: SQLite + Faker + HTTPie (Dockerfile, requirements.txt)
├── sql/
│   ├── schema_postgres.sql   # banco da aplicação
│   └── schema_sqlite.sql     # banco local do controlador
├── docker-compose.yml
├── .env-example
├── criar_e_popular.sh / criar_e_popular.ps1   # sobem tudo e executam o controlador
├── verificar_docker.ps1                       # teste ponta a ponta
├── COMANDOS_HTTPie.txt
└── README.md
```

## Como executar

Pré-requisito: Docker com Docker Compose.

1. Crie o `.env` a partir do exemplo e preencha **todos** os valores (o `.env` não vai para o GitHub):

   ```bash
   cp .env-example .env        # PowerShell: Copy-Item .env-example .env
   ```

   | Variável | Uso |
   | --- | --- |
   | `API_KEY` | Chave exigida pelas rotas das duas APIs (cabeçalho `X-API-Key`) |
   | `CONTROLADOR_API_KEY` | Chave exclusiva do controlador para `POST /status` (`X-Controlador-API-Key`) |
   | `INTERNAL_API_KEY` | Chave entre `api_gestao` → `api_notificacao` (`X-Internal-API-Key`) |
   | `DEBUG` | Modo debug do Flask (`true`/`false`) |
   | `DB_NAME`, `DB_USER`, `DB_PASSWORD` | Credenciais do PostgreSQL (`DB_PASSWORD` é obrigatória) |

2. Suba tudo:

   ```bash
   docker compose up --build
   ```

   ou use o script que sobe banco e APIs, garante tabelas/cadastros e então executa o controlador:

   ```bash
   bash criar_e_popular.sh          # PowerShell: .\criar_e_popular.ps1
   ```

3. A `api_gestao` fica em `http://127.0.0.1:5000` e a `api_notificacao` em `http://127.0.0.1:5001`. Ao subir, a `api_gestao` cria as tabelas e os cadastros-base (admin, 10 operadores com Faker, 5 dispositivos e 4 tipos de alarme) sem duplicar registros.

Usuário admin padrão (dados fictícios de demonstração): `admin@HU.com.br` / `1234`. Operadores têm a senha igual ao próprio e-mail (liste-os com `GET /usuarios`).

## Fluxo do controlador

1. `controlador/main.py` cria o SQLite local (`controlador/database/controlador.db`) e o popula com 100 leituras fictícias (Faker, semente 42), se estiver vazio.
2. Aguarda a `api_gestao` responder.
3. Para cada leitura do SQLite, executa o **HTTPie** (`http POST .../status X-Controlador-API-Key:... temperatura:=... ...`).
4. A `api_gestao` valida, grava em PostgreSQL (envio repetido não duplica), avalia as regras de alarme e, para alarmes **Critical**, chama `POST /notificar` na `api_notificacao`. Se ela estiver fora do ar, a leitura é gravada e os e-mails ficam registrados como **não enviados**.

Regras de alarme: temperatura fora de 2–8 °C (Critical), umidade fora de 50–75% (Critical), energia desligada (Critical) e porta aberta (Warning).

## Autenticação

- **API Key (obrigatória)**: toda requisição exige uma chave no cabeçalho — `X-API-Key` nas rotas de consulta/administração, `X-Controlador-API-Key` em `POST /status` e `X-Internal-API-Key` em `POST /notificar`. Chave ausente ou inválida retorna `401`.
- **Usuário e perfil (opcional, adotado)**: HTTP Basic com e-mail e senha (hash no banco). Perfis `admin` e `operador`; o operador só vê os próprios e-mails e só altera o próprio cadastro.

## Endpoints

### api_gestao (porta 5000)

| Método | URL | Autenticação | Finalidade |
| --- | --- | --- | --- |
| GET | `/` | API Key | Informações da API |
| POST | `/status` | Chave do controlador | Recebe leitura do controlador, grava e gera alarmes |
| GET | `/status` | API Key + usuário | Conta leituras por estado da porta e período |
| GET | `/dispositivos` | API Key + usuário | Lista dispositivos (filtros: temperatura, umidade, severidade) |
| GET | `/dispositivos/<id>` | API Key + usuário | Dados de um dispositivo |
| GET | `/dispositivos/<id>/status` | API Key + usuário | Leituras no período (`data_inicio`, `data_fim`) |
| GET | `/dispositivos/<id>/alarmes` | API Key + usuário | Ocorrências de alarme do dispositivo |
| POST / PUT / DELETE | `/dispositivos[/<id>]` | API Key + admin | Cria, atualiza e exclui dispositivos |
| GET | `/alarmes` | API Key + usuário | Catálogo dos tipos de alarme |
| GET | `/ocorrencias` | API Key + usuário | Ocorrências por período, severidade e dispositivo |
| GET | `/ocorrencias/<id>` | API Key + usuário | Uma ocorrência |
| GET | `/notificacoes` | API Key + usuário | Notificações (operador vê só as suas) |
| GET | `/usuarios` | API Key + admin | Lista usuários (filtros `pode_receber`, `recebeu_alarme`) |
| POST / PUT / DELETE | `/usuarios[/<email>]` | API Key + admin (PUT: o próprio operador também) | Gerencia usuários |

### api_notificacao (porta 5001)

| Método | URL | Autenticação | Finalidade |
| --- | --- | --- | --- |
| GET | `/` | API Key | Informações do serviço |
| POST | `/notificar` | Chave interna | Registra/simula e-mails de uma ocorrência Critical |
| GET | `/notificacoes` | API Key + admin | Auditoria (filtros `id_ocorrencia`, `email`, `enviou`) |
| GET | `/notificacoes/verificacao` | API Key + admin | Resumo de e-mails entregues e não entregues |

## Bancos de dados

- **PostgreSQL** (aplicação): `Usuario`, `Dispositivo`, `status_dispositivos`, `Alarme`, `Ocorrencia_alarme`, `Notificacao_alarme` — [sql/schema_postgres.sql](sql/schema_postgres.sql).
- **SQLite** (local no contêiner do controlador): `status_dispositivos` — [sql/schema_sqlite.sql](sql/schema_sqlite.sql).

```mermaid
erDiagram
    Dispositivo ||--o{ status_dispositivos : gera
    Dispositivo ||--o{ Ocorrencia_alarme : possui
    Alarme ||--o{ Ocorrencia_alarme : classifica
    Ocorrencia_alarme ||--o{ Notificacao_alarme : dispara
    Usuario ||--o{ Notificacao_alarme : recebe
```

## Exemplos HTTPie

Com `API_KEY` e `CONTROLADOR_API_KEY` iguais aos do `.env` (mais exemplos em [COMANDOS_HTTPie.txt](COMANDOS_HTTPie.txt)):

```bash
# Enviar uma leitura (como o controlador)
http POST http://127.0.0.1:5000/status X-Controlador-API-Key:$CONTROLADOR_API_KEY \
  temperatura:=9.5 umidade:=60 status_porta:=false status_energia:=true \
  tempo="2026-12-01 08:00:00" id_dispositivo:=1

# Consultar dispositivos
http -a admin@HU.com.br:1234 GET http://127.0.0.1:5000/dispositivos X-API-Key:$API_KEY

# Ocorrências Critical
http -a admin@HU.com.br:1234 GET http://127.0.0.1:5000/ocorrencias severidade==Critical X-API-Key:$API_KEY

# Auditoria de e-mails não enviados
http -a admin@HU.com.br:1234 GET http://127.0.0.1:5001/notificacoes enviou==false X-API-Key:$API_KEY

# Sem chave → 401
http GET http://127.0.0.1:5000/dispositivos
```

## Verificação do ambiente Docker

Com o Docker Desktop aberto (PowerShell):

```powershell
.\verificar_docker.ps1          # sobe os contêineres e testa o fluxo completo
.\verificar_docker.ps1 -Limpar  # apaga o volume do banco antes (teste do zero)
```

O script confere se os contêineres sobem saudáveis, se o controlador envia leituras, se a `api_gestao` grava e aciona a `api_notificacao` em alarmes Critical, as permissões por perfil e o comportamento com a `api_notificacao` fora do ar.

## Checklist da entrega

| Item exigido | Situação |
| --- | --- |
| SQLite + script Python com HTTPie obrigatório | Atendido (`controlador/main.py`) |
| Faker para popular o SQLite | Atendido (`controlador/data/popular_banco.py`) |
| API REST Flask | Atendido (`api_gestao`, `api_notificacao`) |
| PostgreSQL | Atendido (`db`) |
| Docker Compose com ≥ 3 contêineres | Atendido (4 contêineres) |
| API Key obrigatória | Atendido |
| Uma subpasta por aplicação com Dockerfile e requirements.txt | Atendido |
| Pasta de SQLs, um arquivo por banco | Atendido (`sql/`) |
| Raiz: compose, README, `.env-example`, scripts | Atendido |
| `.env-example` só com nomes | Atendido; `.env` ignorado no `.gitignore` |
| Entrega no e-Disciplinas (ZIP com `.env` + PDF ≤ 5 págs. com link, MER, arquitetura, endpoints/fluxo) | **Pendente**: feita fora do repositório |
