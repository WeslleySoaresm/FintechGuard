import argparse
import asyncio
import sys
from pathlib import Path

from agents import Runner
from agents.items import ToolCallItem

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from fintechguard_agents.agent_modes import (
    classification_stop_agent,
    customer_service_agent,
    forced_ticket_status_agent,
)


async def main() -> None:
    parser = argparse.ArgumentParser(
        description="Demonstra configurações de uso de ferramentas do TP5."
    )
    parser.add_argument(
        "mode",
        choices=("normal", "stop-on-first-tool", "force-ticket-status"),
    )
    parser.add_argument(
        "--message",
        required=True,
        help="Mensagem de teste sem dados financeiros reais.",
    )
    args = parser.parse_args()

    if args.mode == "normal":
        agent = customer_service_agent
    elif args.mode == "stop-on-first-tool":
        agent = classification_stop_agent
    else:
        agent = forced_ticket_status_agent

    result = await Runner.run(agent, input=args.message)
    print(f"Agente: {agent.name}")
    print(f"Comportamento: {agent.tool_use_behavior}")
    print(f"Escolha de ferramenta: {agent.model_settings.tool_choice or 'auto'}")
    print("Itens da execução:")
    for item in result.new_items:
        if isinstance(item, ToolCallItem) and item.tool_name:
            print(f"- {item.type}: {item.tool_name}")
        else:
            print(f"- {item.type}")
    print(f"Resposta/ferramenta: {result.final_output}")


if __name__ == "__main__":
    asyncio.run(main())
