import logging

import httpx
from agents import function_tool
from pydantic import BaseModel, ConfigDict, Field

from fintechguard_agents.api_client import API_URL, get_access_token

logger = logging.getLogger(__name__)


class TicketStatusInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticket_id: int = Field(
        gt=0,
        description="ID do ticket pertencente ao cliente autenticado.",
    )


class TicketStatusOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticket_id: int
    status: str
    priority: str | None


async def fetch_own_ticket_status(ticket_id: int) -> TicketStatusOutput:
    """Busca o status de um ticket usando a identidade da conta configurada."""
    if ticket_id <= 0:
        raise ValueError("O ID do ticket deve ser maior que zero.")

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            token = await get_access_token(client)
            response = await client.get(
                f"{API_URL}/tickets/{ticket_id}",
                headers={"Authorization": f"Bearer {token}"},
            )
            response.raise_for_status()
            ticket = response.json()

            return TicketStatusOutput(
                ticket_id=ticket["id"],
                status=ticket["ticket_status"],
                priority=ticket.get("ticket_priority"),
            )
    except httpx.HTTPStatusError as error:
        logger.exception("Erro HTTP ao consultar o ticket do cliente.")
        if error.response.status_code == 404:
            raise RuntimeError(
                "Ticket não encontrado ou não pertence à conta autenticada."
            ) from error
        raise RuntimeError(
            f"Erro HTTP na API FintechGuard: "
            f"{error.response.status_code}."
        ) from error
    except httpx.RequestError as error:
        logger.exception("Falha de conexão ao consultar o ticket.")
        raise RuntimeError(
            "Não foi possível conectar à API FintechGuard."
        ) from error
    except (KeyError, ValueError) as error:
        logger.exception("Resposta inesperada ao consultar o ticket.")
        raise RuntimeError(
            "A API retornou dados de ticket em formato inesperado."
        ) from error


@function_tool
async def lookup_own_ticket_status(
    request: TicketStatusInput,
) -> TicketStatusOutput:
    """Consulta somente o status do ticket pertencente à conta autenticada."""
    return await fetch_own_ticket_status(request.ticket_id)
