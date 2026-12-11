# Monitoramento de Cadeia de Frio no HU — Flask, DAO e SQLite

Projeto didático baseado no notebook de Python e SQLite. Utiliza `Usuário`, `Dispositivo`, `alarme`, `Ocorrencia_alarme`, `Notificacao_alarme` e `status_dispositivo`, classes DAO com SQL explícito e `BancoSQLite` Singleton, sem ORM.

```text
.
├── COMANDOS_HTTPie.txt
├── core
│   ├── banco.py
│   └── definitions.py
├── criar_e_popular.sh
├── data
│   ├── criar_banco.py
│   └── popular_banco.py
├── main.py
├── model
│   ├── dao.py
│   └── modelos.py
├── README.md
├── requirements.txt
└── rotas.py
```

## Instalação

Na raiz do projeto, com Python 3.10 ou superior:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Criar e popular o banco

Execute o script que reúne as duas etapas:

```bash
bash criar_e_popular.sh
```

Ele executa a criação das tabelas e a população com dados fictícios usando Faker. A geração utiliza semente 42 e cria 10 usuários, 5 dispositivos, 100 status de dispositivos, 10 ocorrências de alarme e 56 notificações de alarme. A população pode ser executada novamente sem duplicar os registros existentes.

> Execute o comando a partir da raiz do projeto. Como `data/criar_banco.py` e `data/popular_banco.py` importam `core` e `model`, o script deve assegurar que a raiz do projeto esteja no caminho de importação do Python.

## Executar a API

```bash
python main.py
```

Por padrão, a aplicação estará disponível em `http://127.0.0.1:5000`.

As configurações `NOME_BANCO`, `ARQUIVO_BANCO` e `DEBUG` estão em `core/definitions.py`.

## Rotas

| Método | URL | Operação |
| --- | --- | --- |
| GET | `/` | Informações da API |
| GET | `/dispositivos` | Consulta aglomerada de Dispositivos |
| GET | `/alarmes` | Catálogo dos 4 tipos de alarmes cadastrados no sistema|
| GET | `/usuarios` | Consulta dos usuários que podem receber alarmes (e os que não receberam) |
| GET | `/status` | Consulta de quantas vezes a porta foi aberta (ou fechada) em um período |
| GET | `/notificacoes` | Consulta de notificações por e-mail enviadas (apenas ocorrências Critical) |
| GET | `/ocorrencias` | Consulta de ocorrências de alarmes ativos por período e, opcionalmente, por severidade |
| GET | `/ocorrencias/<int:id_ocorrencia>` | Consulta de uma ocorrência específica pelo ID |
| GET | `/dispositivos/<int:id_dispositivo>` | Consulta dos dados de um dispositivo |
| GET | `/dispositivos/<int:id_dispositivo>/alarmes` | Consulta de ocorrências de alarmes de um dispositivo |
| GET | `/dispositivos/<int:id_dispositivo>/status` | Consulta de um período de tempo de um dispositivo |

## Testes com HTTPie

Consulte o arquivo `COMANDOS_HTTPie.txt` para os comandos de teste. HTTPie é opcional e não faz parte das dependências do servidor.


## Verificação do ambiente Docker

Com o Docker Desktop aberto, execute na raiz do projeto (PowerShell):

```powershell
.\verificar_docker.ps1          # sobe os containers e testa o fluxo completo
.\verificar_docker.ps1 -Limpar  # apaga o volume do banco antes (teste do zero)
```

O script confere se os containers sobem saudáveis, se o controlador envia `status_dispositivo` e se a `api_gestao` grava os dados e dispara a `api_notificacao` em alarmes Critical. Também verifica se apenas operadores autorizados recebem e-mails, se o admin vê quais e-mails foram ou não enviados (`GET /notificacoes/verificacao` e `GET /notificacoes?enviou=false` na porta 5001), se o operador vê só os próprios e-mails e se apenas o admin cria e atualiza dispositivos. Por fim, simula a `api_notificacao` fora do ar: o status continua sendo gravado e os e-mails ficam registrados como **não enviados** para auditoria do admin.
