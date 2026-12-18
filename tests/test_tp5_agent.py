import asyncio
import sys
from types import SimpleNamespace

import bcrypt
import httpx
import pytest
from pydantic import ValidationError
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel, Session, create_engine

from agents import SQLiteSession
from agents.items import ToolCallItem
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


@pytest.mark.parametrize(
    "mode, agent",
    [
        ("normal", customer_service_agent),
        ("stop-on-first-tool", classification_stop_agent),
        ("force-ticket-status", forced_ticket_status_agent),
    ],
)
def test_behavior_demo_reports_selected_agent_and_tool(
    mode, agent, monkeypatch, capsys
):
    from scripts import run_agent_behavior_demo

    async def fake_run(selected_agent, *, input):
        assert selected_agent is agent
        assert input == "Mensagem fictícia"
        return SimpleNamespace(
            new_items=[
                ToolCallItem(
                    agent=agent,
                    raw_item={"name": "lookup_own_ticket_status"},
                )
            ],
            final_output="Resposta de teste",
        )

    monkeypatch.setattr(run_agent_behavior_demo.Runner, "run", fake_run)
    monkeypatch.setattr(
        sys, "argv",
        ["run_agent_behavior_demo.py", mode, "--message", "Mensagem fictícia"],
    )

    asyncio.run(run_agent_behavior_demo.main())
    output = capsys.readouterr().out
    assert f"Agente: {agent.name}" in output
    assert "- tool_call_item: lookup_own_ticket_status" in output
    assert "Resposta/ferramenta: Resposta de teste" in output


def test_ticket_status_integrates_with_fastapi_and_real_jwt(monkeypatch):
    import fintechguard_agents.api_client as api_client
    import fintechguard_agents.ticket_status_tool as ticket_tool
    import router.auth_router as auth_router
    import utils.auth as auth
    from data.db import get_session
    from main import app
    from models.model_events import Ticket, User

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    password = "senha-ficticia-de-teste"
    with Session(engine) as session:
        owner = User(
            name="Cliente de teste",
            email="cliente@example.com",
            password_hash=bcrypt.hashpw(
                password.encode(), bcrypt.gensalt()
            ).decode(),
        )
        other = User(
            name="Outro cliente",
            email="outro@example.com",
            password_hash="nao-utilizado",
        )
        session.add_all([owner, other])
        session.commit()
        session.refresh(owner)
        session.refresh(other)
        own_ticket = Ticket(
            user_id=owner.id,
            customer_name=owner.name,
            customer_email=owner.email,
            ticket_subject="Cobrança",
            ticket_status="Open",
            ticket_priority="High",
        )
        other_ticket = Ticket(
            user_id=other.id,
            customer_name=other.name,
            customer_email=other.email,
            ticket_subject="Outro ticket",
        )
        session.add_all([own_ticket, other_ticket])
        session.commit()
        session.refresh(own_ticket)
        session.refresh(other_ticket)
        own_id, other_id = own_ticket.id, other_ticket.id

    def test_session():
        with Session(engine) as session:
            yield session

    async def no_rate_limit(*args):
        pass

    monkeypatch.setattr(auth_router, "engine", engine)
    monkeypatch.setattr(auth, "engine", engine)
    monkeypatch.setattr(auth_router, "check_login_attempts", no_rate_limit)
    monkeypatch.setattr(auth_router, "reset_login_attempts", no_rate_limit)
    monkeypatch.setitem(app.dependency_overrides, get_session, test_session)
    monkeypatch.setattr(api_client, "API_URL", "http://testserver")
    monkeypatch.setattr(api_client, "API_EMAIL", "cliente@example.com")
    monkeypatch.setattr(api_client, "API_PASSWORD", password)
    monkeypatch.setattr(ticket_tool, "API_URL", "http://testserver")

    original_async_client = httpx.AsyncClient

    def local_client(*, timeout):
        return original_async_client(
            transport=httpx.ASGITransport(app=app),
            base_url="http://testserver",
            timeout=timeout,
        )

    monkeypatch.setattr(ticket_tool.httpx, "AsyncClient", local_client)

    async def verify():
        result = await fetch_own_ticket_status(own_id)
        assert result.ticket_id == own_id
        assert result.status == "Open"
        assert result.priority == "High"
        with pytest.raises(RuntimeError, match="não pertence"):
            await fetch_own_ticket_status(other_id)

    try:
        asyncio.run(verify())
    finally:
        engine.dispose()
