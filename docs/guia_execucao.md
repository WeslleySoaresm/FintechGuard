# Guia completo de execução do FintechGuard

Este guia cobre a inicialização da API e do Redis, configuração de ambiente,
criação de usuário, testes e execução das demonstrações do agente TP5. Para
exemplos, use apenas dados fictícios.

## Pré-requisitos

- Git.
- Docker com o plugin Docker Compose (`docker compose`), para a execução
  recomendada.
- Python 3.12 para execução local; o `Dockerfile` também usa Python 3.12.
- Uma chave `OPENAI_API_KEY` somente para executar recursos que chamam o modelo
  e as demonstrações do agente.

## Configuração de segredos

Na raiz do repositório, copie o exemplo:

```bash
cp .env.example .env
```

Gere dois valores independentes para `SECRET_KEY` e `SESSION_SECRET`:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

Execute o comando duas vezes e preencha os dois campos em `.env`. Não reutilize
senhas pessoais nem compartilhe ou versione esse arquivo. Configure também
`OPENAI_API_KEY` quando for usar o agente. As variáveis
`FINTECHGUARD_API_EMAIL` e `FINTECHGUARD_API_PASSWORD` são necessárias para as
ferramentas do agente que se autenticam na API.

Por padrão, a API usa SQLite. No Docker, o banco fica no volume persistente
`fintechguard_data`; na execução local, o padrão é `fintechguard.db` na raiz.
`DATABASE_URL` é opcional e deve ser configurada somente para apontar a um banco
externo devidamente provisionado.

## Opção recomendada: Docker Compose

### Iniciar API e Redis

Depois de completar `.env`:

```bash
docker compose up --build -d
docker compose ps
docker compose logs -f web
```

O container executa `alembic upgrade head` antes de iniciar o Uvicorn. A porta
`8000` do computador é encaminhada à porta `10000` da API no container.

Verifique o serviço:

```bash
curl -i http://localhost:8000/health
```

Abra a documentação interativa em <http://localhost:8000/docs>. O endpoint de
saúde também pode ser consultado em <http://localhost:8000/health>.

### Criar usuário para autenticação

Crie o usuário no mesmo banco utilizado pela API:

```bash
docker compose exec web python scripts/create_user.py
```

O script solicita nome, e-mail e senha sem exibir a senha digitada. Para uso
comum, selecione `CUSTOMER`. Para autenticar ferramentas do agente, informe o
mesmo e-mail e senha em `FINTECHGUARD_API_EMAIL` e
`FINTECHGUARD_API_PASSWORD` no `.env`, depois recrie o serviço para aplicar as
variáveis:

```bash
docker compose up -d --force-recreate web
```

Para validar a autenticação, use `POST /auth/token` na página `/docs` com esse
usuário. Não inclua o token resultante em capturas de tela ou relatórios.

### Parar e preservar os dados

```bash
docker compose down
```

Esse comando mantém os volumes, incluindo o banco SQLite. **Não use**
`docker compose down -v` se quiser preservar o banco e os dados do Redis.

## Opção local: executar a API no host

Use esta opção se quiser executar os comandos Python diretamente no computador.
O Docker será usado somente para fornecer o Redis.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
docker compose up -d redis
```

Carregue as variáveis do arquivo `.env` no shell atual:

```bash
set -a
source .env
set +a
```

Execute as migrações e inicie a API:

```bash
alembic upgrade head
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Deixe esse terminal aberto. Em outro terminal, confira
`http://localhost:8000/health` e `http://localhost:8000/docs`.

Para criar um usuário local, com o ambiente virtual ativado e as variáveis
carregadas:

```bash
python scripts/create_user.py
```

## Executar o agente TP5

As demonstrações abaixo devem ser executadas na raiz do projeto, no ambiente
Python com as dependências instaladas. Configure `OPENAI_API_KEY` e os dados de
um usuário válido em `FINTECHGUARD_API_EMAIL` e
`FINTECHGUARD_API_PASSWORD`. Se a API estiver no Docker, mantenha
`FINTECHGUARD_API_URL=http://127.0.0.1:8000` para executar o script no host.

### Retomar uma conversa após reiniciar o programa

Cada execução abaixo processa um turno. Use exatamente o mesmo
`--session-id` para recuperar o histórico persistido:

```bash
python -m fintechguard_agents.run_customer_service \
  --session-id tp5-demo \
  --message "Meu nome fictício é Ana."

python -m fintechguard_agents.run_customer_service \
  --session-id tp5-demo \
  --message "Qual nome eu informei?"
```

O histórico fica em `data/agent_sessions.sqlite3` por padrão. O ID identifica
a conversa; um novo ID inicia outro histórico. O SQLite da sessão armazena as
mensagens localmente e não é criptografado pelo SDK, portanto não use dados
pessoais, credenciais, tokens ou informações financeiras reais.

Para conversar interativamente até digitar `/sair`:

```bash
python -m fintechguard_agents.run_customer_service --session-id tp5-interativa
```

### Demonstrar controle de ferramentas

```bash
python scripts/run_agent_behavior_demo.py normal \
  --message "Classifique: fui cobrado duas vezes na fatura."

python scripts/run_agent_behavior_demo.py stop-on-first-tool \
  --message "Classifique: fui cobrado duas vezes na fatura."

python scripts/run_agent_behavior_demo.py force-ticket-status \
  --message "Consulte o ticket fictício de número 1."
```

O modo normal permite que o agente escolha uma ferramenta. O segundo encerra
o ciclo após executar a primeira ferramenta, caso ela seja escolhida. O
terceiro exige o uso da ferramenta de status de ticket; substitua o ID pelo
de um ticket fictício pertencente à conta. Ambas as ferramentas chamam a API
autenticada e precisam de API, Redis e conta de teste. A saída lista os tipos
de itens e, quando informado pelo SDK, o nome da ferramenta. Compare os três
resultados observados seguindo as [evidências do TP5](evidencias/tp5/README.md).

## Testes automatizados

Com o ambiente virtual ativado e na raiz do projeto:

```bash
pytest -q
```

Para rodar somente os testes do agente TP5 e autenticação relacionada:

```bash
pytest -q tests/test_tp5_agent.py tests/test_agent.py tests/test_classifier_api.py tests/test_security.py
```

## Solução de problemas

| Sintoma | Verificação ou solução |
|---|---|
| Compose informa que falta `SECRET_KEY` ou `SESSION_SECRET` | Preencha ambos em `.env` e execute `docker compose up --build -d` novamente. |
| `localhost:8000` não responde | Confira `docker compose ps` e `docker compose logs web`; verifique se a porta 8000 está livre. |
| Erro de autenticação ou ferramenta do agente | Confirme que o usuário existe no banco correto e que as variáveis `FINTECHGUARD_API_*` correspondem a ele. |
| Agente não chama o modelo | Configure uma `OPENAI_API_KEY` válida; não a publique nos logs ou evidências. |
| Migração ou banco não encontrado | Consulte os logs do serviço `web`; em Docker, crie o usuário com `docker compose exec web ...` para usar o mesmo banco persistente. |
| Redis não está disponível na execução local | Inicie-o com `docker compose up -d redis` e confirme com `docker compose ps redis`. |

Mais informações estão no [índice principal](../README.md), nas
[evidências](evidencias/README.md) e nos
[relatórios do projeto](relatorios/relatorio_projeto.md).
