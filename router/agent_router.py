
import logging
import os

from agents import Runner
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Session, select

from data.db import get_session
from fintechguard_agents.customer_service_agent import customer_service_agent
from fintechguard_agents.orchestrator import process_message
from fintechguard_agents.platform_assistant import (
    authorized_platform_context,
    resolve_platform_request,
)
from fintechguard_agents.response_generator import generate_response
from fintechguard_agents.schemas import AgentRequest, AgentResponse
from models.model_events import (
    Conversation,
    ConversationMessage,
    Ticket,
)
from utils.auth import verify_token


logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")

templates = Jinja2Templates(directory=TEMPLATES_DIR)

router = APIRouter(
    prefix="/agent",
    tags=["Agent"],
)


# --------------------------------------------------
# PÁGINA DO AGENTE
# --------------------------------------------------

@router.get("", response_class=HTMLResponse)
async def render_agent(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="agent.html",
    )


# --------------------------------------------------
# LISTAR CONVERSAS DO USUÁRIO
# --------------------------------------------------

@router.get("/conversations")
async def list_conversations(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: dict = Depends(verify_token),
    session: Session = Depends(get_session),
):
    user_id = int(current_user["user_id"])

    statement = (
        select(Conversation)
        .where(Conversation.user_id == user_id)
        .order_by(Conversation.id.desc())
        .offset(offset)
        .limit(limit)
    )

    conversations = session.exec(statement).all()

    return [
        {
            "id": conversation.id,
            "ticket_id": conversation.ticket_id,
            "created_at": conversation.created_at,
        }
        for conversation in conversations
    ]


# --------------------------------------------------
# CONSULTAR CONVERSA E MENSAGENS
# --------------------------------------------------

@router.get("/conversations/{conversation_id}")
async def get_conversation(
    conversation_id: int,
    current_user: dict = Depends(verify_token),
    session: Session = Depends(get_session),
):
    user_id = int(current_user["user_id"])

    conversation_statement = select(Conversation).where(
        Conversation.id == conversation_id,
        Conversation.user_id == user_id,
    )

    conversation = session.exec(
        conversation_statement
    ).first()

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversa não encontrada.",
        )

    messages_statement = (
        select(ConversationMessage)
        .where(
            ConversationMessage.conversation_id == conversation.id
        )
        .order_by(
            ConversationMessage.created_at,
            ConversationMessage.id,
        )
    )

    messages = session.exec(messages_statement).all()

    return {
        "id": conversation.id,
        "ticket_id": conversation.ticket_id,
        "messages": [
            {
                "id": message.id,
                "sender_type": message.sender_type,
                "message": message.message,
                "created_at": message.created_at,
            }
            for message in messages
        ],
    }


# --------------------------------------------------
# CHAT COM O AGENTE
# --------------------------------------------------

@router.post("", response_model=AgentResponse)
async def chat_with_agent(
    payload: AgentRequest,
    current_user: dict = Depends(verify_token),
    session: Session = Depends(get_session),
):
    user_id = int(current_user["user_id"])

    # 1. VALIDAR TICKET E PROPRIEDADE

    ticket = None

    if payload.ticket_id is not None:
        ticket_statement = select(Ticket).where(
            Ticket.id == payload.ticket_id,
            Ticket.user_id == user_id,
        )

        ticket = session.exec(ticket_statement).first()

        if ticket is None:
            raise HTTPException(
                status_code=404,
                detail="Ticket não encontrado.",
            )

    # 2. VALIDAR OU PREPARAR CONVERSA

    conversation = None

    if payload.conversation_id is not None:
        conversation_statement = select(Conversation).where(
            Conversation.id == payload.conversation_id,
            Conversation.user_id == user_id,
        )

        conversation = session.exec(
            conversation_statement
        ).first()

        if conversation is None:
            raise HTTPException(
                status_code=404,
                detail="Conversa não encontrada.",
            )

        if (
            ticket is not None
            and conversation.ticket_id is not None
            and conversation.ticket_id != ticket.id
        ):
            raise HTTPException(
                status_code=409,
                detail="Esta conversa já está associada a outro ticket.",
            )

        if ticket is not None and conversation.ticket_id is None:
            conversation.ticket_id = ticket.id
            session.add(conversation)

    else:
        conversation = Conversation(
            user_id=user_id,
            ticket_id=ticket.id if ticket else None,
        )

        session.add(conversation)

    # 3. ANALISAR INTENÇÃO E SEGURANÇA

    try:
        analysis = process_message(payload.message)

    except Exception:
        logger.exception(
            "Erro ao analisar a mensagem do usuário."
        )

        session.rollback()

        raise HTTPException(
            status_code=500,
            detail="Não foi possível analisar a mensagem.",
        )

    # 4. RECUPERAR HISTÓRICO ANTERIOR

    conversation_history = []

    # Uma conversa nova ainda não possui ID persistido.
    if conversation.id is not None:
        history_statement = (
            select(ConversationMessage)
            .where(
                ConversationMessage.conversation_id == conversation.id
            )
            .order_by(
                ConversationMessage.created_at,
                ConversationMessage.id,
            )
        )

        previous_messages = session.exec(
            history_statement
        ).all()

        conversation_history = [
            {
                "role": (
                    "assistant"
                    if message.sender_type == "AGENT"
                    else "user"
                ),
                "content": message.message,
            }
            for message in previous_messages
            if message.sender_type in {"CUSTOMER", "AGENT"}
        ]

    # 5. SALVAR A MENSAGEM DO CLIENTE

    customer_message = ConversationMessage(
        conversation=conversation,
        ticket_id=conversation.ticket_id,
        sender_type="CUSTOMER",
        message=payload.message,
    )

    try:
        session.add(customer_message)

        # Persiste a conversa e a mensagem na mesma transação.
        session.commit()

        session.refresh(conversation)
        session.refresh(customer_message)

    except Exception:
        session.rollback()

        logger.exception(
            "Erro ao salvar a mensagem do cliente."
        )

        raise HTTPException(
            status_code=500,
            detail="Não foi possível salvar sua mensagem.",
        )

    # 6. ATUALIZAR HISTÓRICO PARA EXECUÇÃO DO AGENTE

    conversation_history.append(
        {
            "role": "user",
            "content": payload.message,
        }
    )

    # 7. DECIDIR ENTRE MÓDULOS, ESCALONAMENTO E AGENTE AUTOMÁTICO

    own_tickets = session.exec(
        select(Ticket)
        .where(Ticket.user_id == user_id)
        .order_by(Ticket.id.desc())
        .limit(50)
    ).all()
    platform_result = resolve_platform_request(payload.message, own_tickets)
    response_navigation_url = None
    response_platform_action = None
    response_suggestions = []
    created_ticket_id = None

    if platform_result is not None:
        response_text = platform_result.response
        response_navigation_url = platform_result.navigation_url
        response_platform_action = platform_result.platform_action
        response_suggestions = list(platform_result.suggestions)

        if platform_result.create_ticket:
            support_ticket = Ticket(
                user_id=user_id,
                customer_name="Cliente autenticado",
                customer_email=current_user.get(
                    "email",
                    f"cliente-{user_id}@fintechguard.local",
                ),
                ticket_subject=f"Solicitação no atendimento: {payload.message[:120]}",
                ticket_description=payload.message,
                ticket_status="Open",
                ticket_priority=(
                    "High" if analysis["risk_level"] in {"high", "critical"}
                    else "Medium"
                ),
                ticket_channel="AI Assistant",
            )
            session.add(support_ticket)
            session.commit()
            session.refresh(support_ticket)
            created_ticket_id = support_ticket.id

            if conversation.ticket_id is None:
                conversation.ticket_id = support_ticket.id
                session.add(conversation)
                session.commit()

            response_text += f" Ticket #{support_ticket.id} aberto com sucesso."

    elif analysis["requires_human"]:
        response_text = generate_response(
            intent=analysis["intent"],
            risk_level=analysis["risk_level"],
            requires_human=True,
        )

    else:
        try:
            agent_input = [
                {
                    "role": "system",
                    "content": authorized_platform_context(own_tickets),
                },
                *conversation_history,
            ]
            result = await Runner.run(
                customer_service_agent,
                input=agent_input,
            )

            response_text = result.final_output

            if (
                not isinstance(response_text, str)
                or not response_text.strip()
            ):
                raise ValueError(
                    "O agente retornou uma resposta vazia."
                )

        except Exception:
            logger.exception(
                "Falha na execução do Customer Service Agent. "
                "Verifique a configuração da API, as ferramentas "
                "e as credenciais."
            )

            response_text = generate_response(
                intent=analysis["intent"],
                risk_level=analysis["risk_level"],
                requires_human=False,
            )

    # 8. SALVAR RESPOSTA DO AGENTE

    agent_message = ConversationMessage(
        conversation_id=conversation.id,
        ticket_id=conversation.ticket_id,
        sender_type="AGENT",
        message=response_text,
    )

    try:
        session.add(agent_message)
        session.commit()
        session.refresh(agent_message)

    except Exception:
        session.rollback()

        logger.exception(
            "Erro ao salvar a resposta do agente."
        )

        raise HTTPException(
            status_code=500,
            detail="Não foi possível salvar a resposta do atendimento.",
        )

    # 9. RETORNAR RESULTADO

    return AgentResponse(
        conversation_id=conversation.id,
        intent=analysis["intent"],
        risk_level=analysis["risk_level"],
        requires_human=analysis["requires_human"],
        action=analysis["action"],
        priority=analysis["priority"],
        response=response_text,
        navigation_url=response_navigation_url,
        platform_action=response_platform_action,
        suggestions=response_suggestions,
        ticket_id=created_ticket_id,
    )
