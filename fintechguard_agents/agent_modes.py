from agents import Agent, ModelSettings

from fintechguard_agents.classifier_tool import classify_customer_message
from fintechguard_agents.customer_service_agent import (
    customer_service_agent,
)
from fintechguard_agents.ticket_status_tool import lookup_own_ticket_status


classification_stop_agent = Agent(
    name="FintechGuard Classification Stop Demo",
    instructions=(
        "Classifique a mensagem do cliente usando a ferramenta disponível. "
        "Não gere uma resposta adicional depois da classificação."
    ),
    tools=[classify_customer_message],
    tool_use_behavior="stop_on_first_tool",
)


forced_ticket_status_agent = Agent(
    name="FintechGuard Forced Ticket Status Demo",
    instructions=(
        "Consulte o status do ticket mencionado pelo cliente. "
        "Não estime nem invente o resultado."
    ),
    # Este agente expõe uma única ferramenta; "required" força seu uso.
    tools=[lookup_own_ticket_status],
    model_settings=ModelSettings(tool_choice="required"),
)


__all__ = [
    "classification_stop_agent",
    "customer_service_agent",
    "forced_ticket_status_agent",
]
