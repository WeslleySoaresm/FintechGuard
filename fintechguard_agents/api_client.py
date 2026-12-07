import os

import httpx
from dotenv import load_dotenv

load_dotenv()

API_URL = os.getenv(
    "FINTECHGUARD_API_URL",
    "http://127.0.0.1:8000",
).rstrip("/")

API_EMAIL = os.getenv("FINTECHGUARD_API_EMAIL")
API_PASSWORD = os.getenv("FINTECHGUARD_API_PASSWORD")


async def get_access_token(client: httpx.AsyncClient) -> str:
    """Autentica na API local e retorna o JWT para as ferramentas."""
    if not API_EMAIL or not API_PASSWORD:
        raise RuntimeError(
            "Configure FINTECHGUARD_API_EMAIL e "
            "FINTECHGUARD_API_PASSWORD no arquivo .env."
        )

    response = await client.post(
        f"{API_URL}/auth/token",
        json={
            "email": API_EMAIL,
            "password": API_PASSWORD,
        },
    )
    response.raise_for_status()

    token = response.json().get("access_token")
    if not token:
        raise RuntimeError("A API não retornou um access_token válido.")

    return token
