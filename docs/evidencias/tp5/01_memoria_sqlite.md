# Evidência 01 — Memória persistente com SQLiteSession

## Objetivo

Demonstrar que o histórico do agente é recuperado após fechar e reabrir o
processo, desde que o programa utilize o mesmo `session_id` e o mesmo arquivo
SQLite.

## Implementação

- Script: `fintechguard_agents/run_customer_service.py`
- SDK: `SQLiteSession` do OpenAI Agents SDK.
- Banco padrão: `data/agent_sessions.sqlite3` (arquivo local ignorado pelo Git).
- A cada turno, `Runner.run` recebe a mensagem atual e a mesma instância de
  `SQLiteSession`; não é mantida uma lista de histórico apenas em memória.
- Ao encerrar o script, a sessão é fechada. Uma nova execução com o mesmo ID
  reabre o histórico persistido.

## Demonstração reproduzível

Configure `OPENAI_API_KEY` no ambiente. Use mensagens fictícias, sem dados
financeiros ou pessoais reais.

**Execução 1 — grava o contexto e encerra o processo:**

```bash
python3 -m fintechguard_agents.run_customer_service \
  --session-id tp5-memoria-demo \
  --message "Meu nome de demonstração é Camila e acompanho o ticket 23."
```

**Execução 2 — processo novo, mesmo ID, pergunta sobre o contexto anterior:**

```bash
python3 -m fintechguard_agents.run_customer_service \
  --session-id tp5-memoria-demo \
  --message "Qual é meu nome de demonstração e qual ticket mencionei?"
```

O programa imprime o ID e o caminho do banco nas duas execuções. Use um
`--session-id` diferente para começar uma conversa independente.

## Teste automatizado executado

`tests/test_tp5_agent.py::test_sqlite_session_persists_items_after_reopen`
cria uma sessão, persiste mensagens, fecha o objeto, abre uma nova sessão com o
mesmo ID e comprova a recuperação dos itens.

`tests/test_tp5_agent.py::test_customer_service_reuses_persisted_session_between_runs`
também verifica a passagem da sessão pelo fluxo do agente em duas execuções,
com o `Runner` simulado e sem chamadas a modelos externos.

Execute os testes com:

```bash
python3 -m pytest -q tests/test_tp5_agent.py
```

## Limitações e cuidados

- O teste automatizado verifica persistência real do `SQLiteSession`; a
  conversa com o provedor de modelo após reinicialização deve ser capturada
  usando os comandos acima.
- O SQLite local não criptografa o conteúdo por padrão. Use apenas dados
  fictícios nesta demonstração e proteja o arquivo local.
- A API web `/agent` também persiste conversas no banco da aplicação. Essa
  persistência é independente do `SQLiteSession` usado pelo script de
  demonstração.

**Captura ao vivo:** pendente de anexar após execução com `OPENAI_API_KEY`.
