# Evidência 02 — Ferramenta Pydantic para status de ticket

## Objetivo

Permitir ao agente consultar o status de um ticket próprio através da API
FastAPI local, validando a entrada com um modelo Pydantic.

## Implementação

- Ferramenta: `lookup_own_ticket_status`, em
  `fintechguard_agents/ticket_status_tool.py`.
- Entrada: `TicketStatusInput`, com `ticket_id: int`, limite `gt=0` e
  `extra="forbid"`.
- Saída: `TicketStatusOutput`, limitada a ID, status e prioridade.
- Transporte: `httpx.AsyncClient` com timeout de 10 segundos.
- Autenticação: reutiliza o cliente de autenticação compartilhado em
  `fintechguard_agents/api_client.py`.
- Endpoint: `GET /tickets/{ticket_id}`. A própria API restringe a consulta aos
  tickets do usuário autenticado. IDs não encontrados ou pertencentes a outra
  conta resultam em mensagem genérica, sem confirmar a existência do recurso.

O schema produzido pelo SDK para a entrada contém um objeto `request` com
`ticket_id` inteiro positivo e `additionalProperties: false`.

## Testes executados

`tests/test_tp5_agent.py` verifica:

- schema JSON tipado gerado pelo `@function_tool`;
- rejeição de ID zero e campos adicionais pelo Pydantic;
- método, caminho e cabeçalho Bearer da chamada HTTP usando
  `httpx.MockTransport`;
- transformação da resposta da API nos campos permitidos de saída.

**Resultado:** 4 testes TP5 passaram; em execuções anteriores da suíte
combinada com os testes do agente, classificador e segurança, foram
registrados 46 e 47 testes aprovados.

Uma validação posterior adicionou um teste com a aplicação FastAPI em processo,
SQLite de teste, autenticação e JWT reais. A ferramenta consulta um ticket da
própria conta e recebe rejeição ao consultar um ticket de outra conta. O
transporte usa `httpx.ASGITransport`, e a limitação de tentativas do Redis é
simulada: não há servidor HTTP nem Redis reais nesse teste. O teste também não
chama o modelo nem demonstra a seleção da ferramenta pelo agente.

## Configuração para teste local real

```dotenv
FINTECHGUARD_API_URL=http://127.0.0.1:8000
FINTECHGUARD_API_EMAIL=<conta de teste>
FINTECHGUARD_API_PASSWORD=<senha de teste>
```

Inicie a API, autentique com uma conta fictícia e use somente o ID de um ticket
pertencente a essa conta. Não inclua as credenciais ou o token JWT em capturas.

**Captura ao vivo contra FastAPI:** pendente. Os testes automatizados usam
transporte simulado ou a aplicação em processo, sem servidor HTTP real.
