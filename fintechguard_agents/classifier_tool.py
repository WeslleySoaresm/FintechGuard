
import logging

import httpx
from agents import function_tool

from fintechguard_agents.api_client import API_URL, get_access_token

logger = logging.getLogger(__name__)

@function_tool
async def classify_customer_message(text: str) -> dict:
    """
    Classifica uma mensagem de atendimento usando
    o endpoint protegido do FintechGuard.
    """

    if not text or not text.strip():
        raise ValueError("A mensagem não pode estar vazia.")

    url = f"{API_URL}/classify/"

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:

            # 1. Autentica na API
            token = await get_access_token(client)

            # 2. Prepara a requisição protegida
            headers = {
                "Authorization": f"Bearer {token}"
            }

            payload = {
                "text": text.strip()
            }

            # 3. Solicita a classificação
            response = await client.post(
                url,
                json=payload,
                headers=headers
            )

            response.raise_for_status()

            data = response.json()

            return {
                "intent": data["intent"],
                "confidence": data["confidence"]
            }

    except httpx.HTTPStatusError as error:
        logger.exception(
            "Erro HTTP ao consultar o classificador."
        )

        raise RuntimeError(
            f"Erro HTTP na API FintechGuard: "
            f"{error.response.status_code}."
        ) from error

    except httpx.RequestError as error:
        logger.exception(
            "Falha de conexão com a API FintechGuard."
        )

        raise RuntimeError(
            "Não foi possível conectar à API FintechGuard."
        ) from error

    except (KeyError, ValueError) as error:
        logger.exception(
            "Resposta inesperada do classificador."
        )

        raise RuntimeError(
            "A API retornou uma resposta em formato inesperado."
        ) from error
