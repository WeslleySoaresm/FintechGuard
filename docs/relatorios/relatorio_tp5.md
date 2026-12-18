# Relatório técnico — TP5 FintechGuard

## 1. Objetivo e escopo

O TP5 integra o agente de atendimento com memória persistente, ferramentas
tipadas e controle do ciclo de uso de ferramentas. A entrega também registra
como as evidências adversariais disponíveis se relacionam com a etapa de
segurança do projeto.

Esta implementação cobre o componente do agente e a organização das
respectivas evidências. Não executa novos ataques contra a API adversária. Os
testes de injeção e os ataques avançados listados no enunciado precisam ser
realizados somente no escopo explicitamente autorizado e não são considerados
concluídos sem evidência reproduzível.

## 2. Memória persistente entre execuções

O script `fintechguard_agents/run_customer_service.py` utiliza
`SQLiteSession` do OpenAI Agents SDK. O identificador da conversa é passado
explicitamente como `session_id`; o arquivo padrão fica em
`data/agent_sessions.sqlite3`, ignorado pelo Git. Cada turno chama
`Runner.run(..., session=session)`, em vez de reconstruir o histórico apenas
em memória.

Ao fechar o processo, a sessão é fechada. Para continuar a conversa, o usuário
reabre o programa com o mesmo arquivo SQLite e o mesmo ID. Um ID diferente
inicia uma conversa independente. A demonstração reproduzível e o teste de
persistência estão descritos em
[Evidência 01](../evidencias/tp5/01_memoria_sqlite.md).

O endpoint web `/agent` já guarda conversas e mensagens nas tabelas SQLModel da
aplicação. Esse histórico é distinto da sessão SQLite do script de demonstração;
esta entrega não substitui nem migra o armazenamento do endpoint.

## 3. Ferramenta tipada para atendimento

Foi adicionada a ferramenta `lookup_own_ticket_status` em
`fintechguard_agents/ticket_status_tool.py`. Sua entrada é
`TicketStatusInput`, um modelo Pydantic que exige `ticket_id` inteiro positivo
e rejeita campos extras. O SDK deriva o schema da função decorada com
`@function_tool`.

A ferramenta utiliza `httpx` para chamar `GET /tickets/{ticket_id}` da API
FastAPI local, autentica com as credenciais de teste configuradas no ambiente
e retorna somente ID, status e prioridade. O endpoint da aplicação filtra pelo
usuário autenticado. Uma resposta 404 é comunicada como ticket não encontrado
ou não pertencente à conta, sem tentar outros IDs.

O cliente de API compartilhado em `fintechguard_agents/api_client.py` também é
usado pela ferramenta existente de classificação. A nova ferramenta foi
incluída no agente de atendimento e nas instruções do agente. Ver
[Evidência 02](../evidencias/tp5/02_ferramenta_tipada.md).

## 4. Controle do uso de ferramentas

O agente principal mantém a configuração normal do SDK: escolha de ferramenta
automática e `tool_use_behavior="run_llm_again"`. Se uma ferramenta for chamada,
o modelo pode analisar seu resultado e produzir uma resposta final.

Foram preparados dois agentes de demonstração em
`fintechguard_agents/agent_modes.py`:

1. `classification_stop_agent` utiliza a ferramenta de classificação e
   `tool_use_behavior="stop_on_first_tool"`. Depois da primeira execução de
   ferramenta, o Runner encerra o ciclo sem uma nova chamada ao modelo.
2. `forced_ticket_status_agent` configura `tool_choice="required"` e oferece
   somente `lookup_own_ticket_status`. Assim, o uso da ferramenta específica é
   obrigatório neste agente de demonstração.

A combinação de `tool_choice="required"` com uma única ferramenta exposta
força a seleção de `lookup_own_ticket_status`. O agente mantém
`run_llm_again`, permitindo que o modelo processe o resultado da ferramenta
e componha uma resposta. O script
`scripts/run_agent_behavior_demo.py` mostra os itens retornados pelo Runner.
As diferenças e os comandos estão em
[Evidência 03](../evidencias/tp5/03_comportamento_tools.md).

## 5. Segurança e privacidade

- O acesso a tickets continua dependente da autenticação da API e da
  autorização por usuário implementada em `GET /tickets/{ticket_id}`.
- A ferramenta não altera nem exclui tickets.
- Mensagens da demonstração devem ser fictícias. O SQLite local armazena texto
  sem criptografia por padrão e deve ser tratado como dado sensível.
- Credenciais de API e `OPENAI_API_KEY` devem permanecer em variáveis de
  ambiente ou arquivo `.env` local, nunca em código, relatórios ou capturas.
- O agente usa um provedor de modelo configurado pelo SDK; antes de utilizar
  dados reais, deve-se avaliar o compartilhamento e a retenção de conteúdo pelo
  provedor.

## 6. Validação e evidências

### Testes automatizados

Com `openai-agents==0.27.0` e `openai==3.68.0` instalados no ambiente
Python 3.13.17, foi executado:

```bash
python3 -m pytest -q tests/test_tp5_agent.py tests/test_agent.py \
  tests/test_classifier_api.py tests/test_security.py
```
**Resultado observado:** 47 testes passaram, sem falhas.

A cobertura inclui persistência do `SQLiteSession` após reabertura,
schema Pydantic, chamada HTTP autenticada simulada e configurações
`tool_use_behavior`/`tool_choice`.

O transporte da ferramenta foi simulado com `httpx.MockTransport`; isso
comprova o formato da chamada e o tratamento da resposta, mas não equivale a
uma chamada de integração à API em execução. As demonstrações ao vivo exigem
`OPENAI_API_KEY` e, para a ferramenta de ticket, a API local com credenciais e
um ticket de teste pertencente à conta.

### Pentest adversarial

Os relatórios existentes contêm resultados de reconhecimento, autenticação,
controle de acesso, validação de entradas, injection e segurança HTTP. Há
limitações expressamente registradas, incluindo um HTTP 500 em entrada extensa
e a análise HS256 pendente. Os testes descritos no TP5 — XSS com Burp Intruder,
SQLmap, NoSQL/GraphQL injection, mass assignment, race conditions, SSRF e XXE
com Collaborator — não foram executados nesta alteração. Não devem ser
marcados como aprovados ou negativos sem evidências específicas da execução.

O índice de estado e as hipóteses para a próxima etapa constam em
[Pentest/README.md](../../Pentest/README.md). As evidências ainda precisam de
revisão visual para garantir que capturas não exponham tokens ou credenciais.

## 7. Procedimento de demonstração

1. Configure `OPENAI_API_KEY` localmente e inicie a API FastAPI.
2. Execute o primeiro comando da Evidência 01 com um texto fictício.
3. Encerre o processo e repita o comando em uma nova execução com o mesmo
   `--session-id`; peça ao agente para recordar o contexto fictício.
4. Execute os dois modos de `scripts/run_agent_behavior_demo.py`, usando um
   ticket de teste próprio no modo de status.
5. Capture as saídas sem exibir credenciais, tokens ou dados de clientes.

**Estado final:** implementação e testes locais concluídos; capturas de
demonstração com o provedor de modelo e a API real de desenvolvimento ainda
devem ser anexadas.
