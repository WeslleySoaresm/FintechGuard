# Relatório técnico consolidado — FintechGuard

## 1. Visão geral

FintechGuard é um projeto acadêmico de atendimento financeiro que combina uma
API FastAPI, persistência de tickets e conversas, autenticação JWT, análise de
mensagens, classificador de intenções e um agente conversacional. O repositório
também documenta análise exploratória dos dados e testes de segurança
realizados ou planejados.

O objetivo não é executar operações bancárias. As respostas automatizadas
orientam o cliente, classificam a solicitação e encaminham cenários de risco
para atendimento humano; não devem afirmar saldo, transferências ou
reembolsos que não tenham sido consultados ou executados por um serviço
autorizado.

## 2. Arquitetura e componentes

### API e interface

`main.py` cria a aplicação FastAPI e registra as rotas de autenticação,
tickets, predição, dashboard, administração, conteúdo público, agente e
classificação. A API também serve páginas HTML e arquivos estáticos e expõe
`/health`.

As rotas são organizadas em `router/`. Entre as operações centrais estão:

- `/auth/token`: autenticação por e-mail e senha;
- `/tickets`: criação e consulta paginada de tickets;
- `/tickets/{ticket_id}`: consulta do ticket, limitada ao dono autenticado;
- `/agent`: atendimento conversacional;
- `/agent/conversations`: listagem e consulta do histórico do usuário;
- `/classify/`: classificação autenticada de texto.

### Dados e persistência

Os modelos SQLModel em `models/model_events.py` representam usuários,
tickets, conversas e mensagens. `data/db.py` usa SQLite por padrão e aceita
PostgreSQL quando `DATABASE_URL` estiver configurada. As migrações de esquema
são geridas por Alembic.

O endpoint web de conversa grava mensagens e associa conversas a usuários e,
opcionalmente, a tickets. A verificação de propriedade ocorre antes de
associar ou consultar recursos. Para a demonstração do agente no TP5, um
segundo armazenamento independente — `SQLiteSession` do Agents SDK — preserva
o histórico pelo ID da sessão.

### Autenticação e controles da API

`utils/auth.py` cria e valida JWTs com algoritmo configurado e validade
limitada. As credenciais são armazenadas como hashes de senha. O login aplica
rate limiting por IP e e-mail usando Redis (`utils/rate_limiter.py`). As rotas
de recursos autenticados filtram resultados pelo usuário atual.

`main.py` configura origens CORS locais, cabeçalhos como CSP,
`X-Frame-Options` e `X-Content-Type-Options`, além de HSTS em produção. Esses
controles devem ser avaliados em conjunto com configuração efetiva do
ambiente; sua presença no código não prova, isoladamente, que todos os
cenários de segurança estejam cobertos.

## 3. Classificação de intenções e análise de dados

### EDA

A EDA documentada usa `data/customer_support_tickets.csv`. O relatório do
TP2 descreve 8.484 linhas de origem e uma amostra final de 8.473 após limpeza.
Examina a distribuição de tipos de tickets, correlações e um teste
Mann–Whitney. A variável `First Response Time` representa o horário da primeira
resposta, não necessariamente o tempo de espera; por isso, o relatório evita
interpretação causal.

### Modelo

O modelo V3 utilizado pela inferência é o pipeline TF-IDF e regressão
logística multiclasse, serializado como
`fintechguard_agents/intent_classifier_v3.joblib`. Ele prevê cinco intenções:
`billing inquiry`, `cancellation request`, `product inquiry`, `refund
request` e `technical issue`. Há rotinas de treinamento, busca de
hiperparâmetros e comparação com baseline.

A avaliação registrada sobre 996 mensagens sintéticas obteve accuracy,
precision/recall/F1 macro e ROC-AUC OVR macro de 1,00. A matriz de confusão foi
diagonal. Em contraste, as 20 mensagens independentes escritas para teste
obtiveram accuracy 0,90 e F1 macro 0,89; o recall de `refund request` foi 0,50.
Essa diferença mostra por que o resultado sintético não deve ser apresentado
como generalização para atendimento real.

É necessário ampliar a validação com exemplos independentes e rotulados,
revisar a confusão de reembolsos e registrar versões de dados e modelos.
Detalhes reproduzíveis estão em
[docs/evidencias/README.md](../evidencias/README.md).

## 4. Agente e fluxo de atendimento

O sistema contém dois níveis relacionados, mas distintos:

1. `fintechguard_agents/orchestrator.py` coordena classificação híbrida,
   análise de risco, decisão e geração de resposta.
2. `fintechguard_agents/customer_service_agent.py` define o agente do OpenAI
   Agents SDK, com instruções conversacionais e ferramentas.

No endpoint `/agent`, a mensagem é analisada. Casos que exigem escalonamento
recebem uma resposta controlada; os demais podem ser encaminhados ao agente
conversacional. O histórico web é lido e gravado no banco da aplicação.

Para o TP5, o script `fintechguard_agents/run_customer_service.py` usa
`SQLiteSession` para preservar o histórico entre processos, e
`lookup_own_ticket_status` consulta o estado de um ticket próprio usando a
API FastAPI. O input é um modelo Pydantic estrito. Agentes de demonstração
separados ilustram `stop_on_first_tool` e `tool_choice="required"` com uma
única ferramenta disponível.

O agente possui instruções para não pedir senhas, CVV, códigos SMS ou tokens,
não prometer operações financeiras e escalar suspeitas de fraude ou
comprometimento.

## 5. Testes e evidências de segurança

Os testes automatizados existentes cobrem contratos da API, autenticação,
isolamento por usuário, fluxo de agente, histórico de conversa e classificação.

Na execução da suíte focada na validação TP5, que reúne testes
do agente, classificador, segurança e funcionalidades relacionadas,
47 testes passaram, sem falhas.

Na execução completa da suíte automatizada (`python -m pytest -q`),
88 testes passaram, sem falhas. Esse resultado inclui os testes
da suíte focada e os demais testes automatizados do projeto.

A resposta do provedor de modelo é simulada em parte da suíte; esses testes
confirmam lógica local, não uma integração completa com o serviço externo.

O diretório `Pentest/` contém escopo/termo de autorização e relatórios
relacionados a reconhecimento, autenticação, autorização, injection,
validação de entradas, JWT e segurança HTTP. O estado atual ainda tem
limitações:

- o relatório ATK-06 registra um HTTP 500 em entrada textual extensa, cuja
  causa precisa ser investigada;
- os resultados e capturas de alguns testes de autenticação/autorização
  precisam ser vinculados e sanitizados;
- o resultado da análise de resistência do segredo HS256 está pendente;
- as capturas ainda precisam de revisão visual para eliminar tokens,
  credenciais e dados pessoais;
- esta revisão não executou ataques da lista avançada do TP5. Não se afirma
  conclusão de XSS, SQLmap, NoSQL/GraphQL injection, mass assignment, race
  conditions, SSRF, XXE ou Burp Collaborator.

O estado detalhado e as hipóteses de segurança estão em
[Pentest/README.md](../../Pentest/README.md). Resultado negativo só deve ser
reportado para cenário efetivamente executado, com evidência reproduzível.
## 6. Execução e configuração

O projeto oferece Docker Compose para a API e Redis. A aplicação local fica
disponível na porta 8000 e usa variáveis de ambiente para segredos e
configuração. O uso da ferramenta de ticket exige credenciais de uma conta de
teste; a execução do Agents SDK também exige a credencial do provedor
configurado.

O comando `pytest -q` executa a suíte completa. A evidência TP5 focada pode ser
reproduzida por:

```bash
python3 -m pytest -q tests/test_tp5_agent.py tests/test_agent.py \
  tests/test_classifier_api.py tests/test_security.py
```

Para o relatório de execução do agente e os procedimentos para retomar uma
sessão, consulte [Relatório TP5](relatorio_tp5.md) e
[Evidências TP5](../evidencias/tp5/README.md).

## 7. Limitações e próximos passos

1. Validar o classificador com mensagens independentes, ampliadas e
   representativas de atendimento real, mantendo privacidade e rotulagem
   revisada.
2. Auditar os exemplos de reembolso que foram classificados como cobrança ou
   cancelamento e reavaliar o modelo.
3. Definir política de retenção e proteção do SQLiteSession antes de armazenar
   dados reais.
4. Executar demonstrações ao vivo do agente com contas/dados fictícios e
   anexar capturas sanitizadas.
5. Investigar o erro 500 observado na evidência ATK-06.
6. Completar o plano adversarial exclusivamente dentro do escopo autorizado,
   registrando procedimentos, resultados, limitações e estados não aplicáveis
   ou não executados.
7. Conferir configuração de produção, logs, segredos e permissões antes de
   qualquer uso com clientes reais.

## 8. Conclusão

O repositório reúne uma API de atendimento com autenticação, persistência,
classificação textual e agente de IA, além de testes e documentação de
segurança. O TP5 acrescenta memória persistente e uma consulta de ticket
tipada ao fluxo de demonstração, assim como configurações reproduzíveis de
uso de ferramentas.

A avaliação do classificador é muito alta em dados sintéticos, mas cai em um
conjunto independente pequeno, especialmente para reembolsos. A documentação
de segurança também identifica cenários pendentes e evidências que precisam
ser complementadas. Portanto, o projeto demonstra integração funcional e
controles locais, mas não deve ser apresentado como validado para produção ou
como pentest adversarial concluído.
