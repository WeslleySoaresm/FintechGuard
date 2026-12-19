# Evidências do TP5 — Agente

Este diretório separa as evidências do componente de agente para inclusão no
relatório acadêmico. Cada arquivo identifica o que foi implementado, o que foi
testado sem rede e o que ainda depende de execução com modelo/API configurados.

1. [Evidência 01 — Memória persistente SQLite](01_memoria_sqlite.md)
2. [Evidência 02 — Ferramenta tipada para status de ticket](02_ferramenta_tipada.md)
3. [Evidência 03 — Controle de uso de ferramentas](03_comportamento_tools.md)

## Evidência automatizada consolidada

Com as dependências do projeto instaladas, a suíte focada foi executada:

```text
python3 -m pytest -q tests/test_tp5_agent.py tests/test_agent.py \
  tests/test_classifier_api.py tests/test_security.py
47 passed
```

Uma execução registrou 47 testes aprovados, sem falhas. A suíte testa
a persistência do SQLiteSession, o schema Pydantic, a chamada HTTP simulada
da ferramenta e as configurações dos agentes. Além desses testes, foi incluída
uma integração com FastAPI em processo e JWT real, com Redis simulado; consulte a
[Evidência 02](02_ferramenta_tipada.md). Nenhum desses testes substitui a
demonstração com o provedor de modelo e a API FastAPI ativos.

Na reexecução da mesma suíte em 16/12/2026, após a inclusão dos novos testes,
o resultado foi **51 testes aprovados e 76 avisos**.

## Como coletar a demonstração ao vivo

1. Configure `OPENAI_API_KEY` e, para usar a ferramenta de ticket,
   `FINTECHGUARD_API_EMAIL` e `FINTECHGUARD_API_PASSWORD` em `.env`.
2. Inicie a API local e use uma conta de teste e um ticket pertencente a ela.
3. Execute os comandos documentados nas evidências 01 e 03.
4. Capture as duas execuções, incluindo o mesmo ID de sessão, sem mostrar
   chaves, JWTs, senhas, e-mails ou dados reais de clientes.

A verificação desta entrega não executou chamadas ao provedor externo. Portanto,
as capturas ao vivo devem ser adicionadas somente depois dessa execução
controlada.
