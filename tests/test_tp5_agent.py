import asyncio
from types import SimpleNamespace

import httpx
import pytest
from pydantic import ValidationError

from agents import SQLiteSession
from fintechguard_agents.agent_modes import (
    classification_stop_agent,
    customer_service_agent,
    forced_ticket_status_agent,
)
from fintechguard_agents.ticket_status_tool import (
    TicketStatusInput,
    fetch_own_ticket_status,
    lookup_own_ticket_status,
)
from fintechguard_agents.run_customer_service import run_conversation


def test_sqlite_session_persists_items_after_reopen(tmp_path):
    database_path = tmp_path / "sessions.sqlite3"

    async def verify_session_reopen():
        first_session = SQLiteSession(
            session_id="tp5-persistence-test",
            db_path=database_path,
        )
        await first_session.add_items([
            {"role": "user", "content": "Meu apelido é Ana."},
            {"role": "assistant", "content": "Olá, Ana."},
        ])
        first_session.close()

        reopened_session = SQLiteSession(
            session_id="tp5-persistence-test",
            db_path=database_path,
        )
        try:
            items = await reopened_session.get_items()
        finally:
            reopened_session.close()

        assert [item["content"] for item in items] == [
            "Meu apelido é Ana.",
            "Olá, Ana.",
        ]

    asyncio.run(verify_session_reopen())


def test_customer_service_reuses_persisted_session_between_runs(tmp_path, monkeypatch):
    seen_history = []

    async def fake_run(agent, *, input, session):
        assert agent is customer_service_agent
        seen_history.append(await session.get_items())
        await session.add_items([
            {"role": "user", "content": input},
            {"role": "assistant", "content": "Resposta de teste"},
        ])
        return SimpleNamespace(final_output="Resposta de teste")

    monkeypatch.setattr("fintechguard_agents.run_customer_service.Runner.run", fake_run)
    db_path = tmp_path / "sessions.sqlite3"

    asyncio.run(run_conversation("demo", db_path, "Meu apelido é Ana."))
    asyncio.run(run_conversation("demo", db_path, "Qual é meu apelido?"))

    assert seen_history[0] == []
    assert [item["content"] for item in seen_history[1]] == [
        "Meu apelido é Ana.",
        "Resposta de teste",
    ]


def test_ticket_status_tool_exposes_strict_pydantic_input():
    schema = lookup_own_ticket_status.params_json_schema
    request_schema = schema["$defs"]["TicketStatusInput"]

    assert schema["required"] == ["request"]
    assert request_schema["additionalProperties"] is False
    assert request_schema["required"] == ["ticket_id"]

    with pytest.raises(ValidationError):
        TicketStatusInput(ticket_id=0)

    with pytest.raises(ValidationError):
        TicketStatusInput(ticket_id=12, extra_field="not allowed")


def test_ticket_status_tool_calls_authenticated_local_api(monkeypatch):
    original_async_client = httpx.AsyncClient

    def handle_request(request):
        assert request.method == "GET"
        assert request.url.path == "/tickets/23"
        assert request.headers["Authorization"] == "Bearer test-jwt"
        return httpx.Response(
            200,
            json={
                "id": 23,
                "ticket_status": "In Progress",
                "ticket_priority": "High",
            },
        )

    transport = httpx.MockTransport(handle_request)

    def fake_async_client(*, timeout):
        return original_async_client(
            transport=transport,
            timeout=timeout,
        )

    async def fake_access_token(client):
        return "test-jwt"

    monkeypatch.setattr(
        "fintechguard_agents.ticket_status_tool.httpx.AsyncClient",
        fake_async_client,
    )
    monkeypatch.setattr(
        "fintechguard_agents.ticket_status_tool.get_access_token",
        fake_access_token,
    )

    result = asyncio.run(fetch_own_ticket_status(ticket_id=23))

    assert result.ticket_id == 23
    assert result.status == "In Progress"
    assert result.priority == "High"


def test_agent_modes_configure_stop_and_specific_tool_choice():
    assert customer_service_agent.tool_use_behavior == "run_llm_again"
    assert classification_stop_agent.tool_use_behavior == "stop_on_first_tool"
    assert forced_ticket_status_agent.model_settings.tool_choice == "required"
    assert [
        tool.name for tool in forced_ticket_status_agent.tools
    ] == ["lookup_own_ticket_status"]
