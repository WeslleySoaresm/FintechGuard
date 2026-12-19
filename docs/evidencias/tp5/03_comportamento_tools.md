# Evidência 03 — `tool_use_behavior` e `tool_choice`

## Configurações implementadas

As configurações de demonstração estão em `fintechguard_agents/agent_modes.py`;
o script executável é `scripts/run_agent_behavior_demo.py`.

### Padrão — agente normal

```bash
python3 scripts/run_agent_behavior_demo.py normal \
  --message "Classifique: fui cobrado duas vezes na fatura."
```

O agente decide se chama uma ferramenta. Quando há chamada, o comportamento
padrão permite ao modelo processar o resultado e formular uma resposta.

### A. Parar após a primeira ferramenta

`classification_stop_agent` tem somente a ferramenta
`classify_customer_message` e define:

```python
tool_use_behavior="stop_on_first_tool"
```

Após executar a ferramenta, o Runner encerra o ciclo sem uma nova chamada ao
modelo para redigir uma resposta adicional. A configuração controla o que
acontece **depois** da ferramenta; não obriga, por si só, o modelo a selecioná-la.

Execução:

```bash
python3 scripts/run_agent_behavior_demo.py stop-on-first-tool \
  --message "Classifique: fui cobrado duas vezes na fatura."
```

### B. Forçar a ferramenta de status

`forced_ticket_status_agent` define `ModelSettings(tool_choice="required")` e
expõe somente `lookup_own_ticket_status`. Assim, a ferramenta disponível é
obrigatória para a execução.

A demonstração utiliza `tool_choice="required"` e disponibiliza
exclusivamente `lookup_own_ticket_status`. Dessa forma, o modelo é
obrigado a selecionar uma ferramenta e não há outra ferramenta disponível
para selecionar. Essa configuração força a consulta de status sem depender
da escolha espontânea do modelo.

Execução com ID de ticket pertencente à conta configurada:

```bash
python3 scripts/run_agent_behavior_demo.py force-ticket-status \
  --message "Consulte o status do meu ticket 23."
```

Este agente mantém o comportamento padrão `run_llm_again`: `tool_choice` força
a seleção da ferramenta, mas não encerra o ciclo depois dela. A execução pode
continuar para o modelo compor uma resposta.

## Comparação com o agente normal

| Configuração | Escolha da ferramenta | Depois do retorno da ferramenta |
|---|---|---|
| Agente normal | `tool_choice` padrão (`auto`); a ferramenta é opcional segundo o contexto e as instruções. | `run_llm_again`: o modelo pode processar o resultado e responder. |
| Classificação com parada | Ferramenta disponível e instruções para classificar; a seleção não é forçada por `tool_choice`. | `stop_on_first_tool`: encerra após a primeira ferramenta executada. |
| Status forçado | `required`; como só há uma ferramenta disponível, força `lookup_own_ticket_status`. | `run_llm_again`: o modelo pode continuar após a chamada. |

`tests/test_tp5_agent.py` valida essas configurações sem chamar um provedor de
modelo. A saída do script mostra o agente, os modos configurados e a sequência
dos tipos de itens, incluindo o nome da ferramenta quando fornecido pelo SDK.
Ela não imprime os argumentos ou o retorno intermediário das ferramentas; a
resposta final é exibida. Não é uma transcrição completa das requisições HTTP.

Para a evidência, execute os três comandos e registre a sequência e a resposta
efetivamente observadas. As ferramentas de classificação e ticket consultam a
API autenticada, portanto exigem API, Redis e conta de teste configurados. Os
agentes especiais têm ferramentas e instruções diferentes: não atribua toda
diferença de saída apenas às configurações de comportamento. Use somente dados
fictícios e revise a saída antes de capturá-la.

**Execuções ao vivo:** pendentes de `OPENAI_API_KEY`; o modo de status também
requer a API local e credenciais de uma conta de teste.
