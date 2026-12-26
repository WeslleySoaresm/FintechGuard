import re
from dataclasses import dataclass
from typing import Iterable

from models.model_events import Ticket


@dataclass(frozen=True)
class PlatformAssistantResult:
    response: str
    navigation_url: str | None = None
    platform_action: str | None = None
    suggestions: tuple[str, ...] = ()
    create_ticket: bool = False


def _normalize(value: str) -> str:
    return " ".join(value.lower().split())


def _ticket_summary(ticket: Ticket) -> str:
    priority = ticket.ticket_priority or "não definida"
    status = ticket.ticket_status or "não informado"
    return (
        f"Encontrei o ticket #{ticket.id}: status {status}, "
        f"prioridade {priority} e assunto “{ticket.ticket_subject}”."
    )


def authorized_platform_context(tickets: Iterable[Ticket]) -> str:
    """Resumo mínimo e autorizado que pode ser entregue ao modelo."""
    ticket_items = list(tickets)[:10]
    ticket_lines = [
        (
            f"#{ticket.id}|status={ticket.ticket_status}|"
            f"prioridade={ticket.ticket_priority or 'não definida'}|"
            f"assunto={ticket.ticket_subject}"
        )
        for ticket in ticket_items
    ]

    return (
        "CONTEXTO AUTORIZADO DO CLIENTE (dados demonstrativos quando aplicável):\n"
        f"- Saldo demonstrativo: R$ 24.780,50.\n"
        f"- Cartão demonstrativo: final 7721, validade 12/30.\n"
        f"- Atividades demonstrativas: transferência recebida R$ 1.280,00; "
        f"mercado R$ 186,42; assinatura R$ 49,90.\n"
        f"- Tickets próprios: {'; '.join(ticket_lines) if ticket_lines else 'nenhum'}.\n"
        "Rotas: /dashboard, /dashboard/cartoes, /dashboard/atividades, "
        "/dashboard/seguranca e /dashboard/tickets.\n"
        "Não divulgue números completos de cartão, senha, token ou CVV. "
        "Não afirme ter movido dinheiro; transferências, pagamentos e depósitos "
        "estão em modo demonstrativo."
    )


def resolve_platform_request(
    message: str,
    own_tickets: list[Ticket],
) -> PlatformAssistantResult | None:
    normalized = _normalize(message)

    ticket_match = re.search(r"ticket\s*#?\s*(\d+)", normalized)
    ticket_requested = (
        "ticket" in normalized
        and any(
            re.search(rf"\b{re.escape(word)}\b", normalized)
            for word in ("status", "situação", "situacao", "consultar", "ver")
        )
    )

    if ticket_match:
        ticket_id = int(ticket_match.group(1))
        ticket = next(
            (item for item in own_tickets if item.id == ticket_id),
            None,
        )
        if ticket is None:
            return PlatformAssistantResult(
                "Não encontrei esse ticket entre os atendimentos vinculados à sua conta. "
                "Você pode revisar todos os seus tickets na página de atendimento.",
                navigation_url="/dashboard/tickets",
                suggestions=("Ver meus tickets", "Abrir novo ticket"),
            )
        return PlatformAssistantResult(
            _ticket_summary(ticket),
            navigation_url="/dashboard/tickets",
            suggestions=("Abrir meus tickets", "Falar sobre este ticket"),
        )

    if ticket_requested:
        if own_tickets:
            ticket_list = "\n".join(
                f"• #{ticket.id} — {ticket.ticket_status} — {ticket.ticket_subject}"
                for ticket in own_tickets[:5]
            )
            response = (
                "Seus atendimentos mais recentes são:\n"
                f"{ticket_list}\n\n"
                "Posso detalhar qualquer um deles; basta informar o número."
            )
        else:
            response = (
                "Você ainda não possui tickets vinculados à sua conta. "
                "Posso preparar a abertura de um novo atendimento."
            )
        return PlatformAssistantResult(
            response,
            navigation_url="/dashboard/tickets",
            suggestions=("Ver tickets", "Abrir novo ticket"),
        )

    if (
        "abrir" in normalized or "criar" in normalized or "preciso" in normalized
    ) and "ticket" in normalized:
        return PlatformAssistantResult(
            "Vou abrir um ticket de atendimento com o resumo desta solicitação. "
            "Você poderá acompanhar o andamento na página de tickets.",
            navigation_url="/dashboard/tickets",
            create_ticket=True,
            suggestions=("Acompanhar ticket", "Adicionar detalhes"),
        )

    card_terms = ("cartão", "cartao", "card")
    mentions_card = any(term in normalized for term in card_terms)
    if mentions_card and any(word in normalized for word in ("bloquear", "bloqueie", "bloqueia")):
        return PlatformAssistantResult(
            "Bloqueei o cartão demonstrativo final 7721 nesta sessão. "
            "Esse bloqueio é somente visual e não afeta um cartão bancário real.",
            navigation_url="/dashboard/cartoes",
            platform_action="block_card",
            suggestions=("Desbloquear cartão", "Revisar segurança"),
        )

    if mentions_card and "desbloquear" in normalized:
        return PlatformAssistantResult(
            "Desbloqueei o cartão demonstrativo final 7721. "
            "O estado também foi atualizado nas preferências locais.",
            navigation_url="/dashboard/cartoes",
            platform_action="unblock_card",
            suggestions=("Personalizar cartão", "Abrir cartões"),
        )

    color_actions = {
        "azul": "set_card_color_blue",
        "roxo": "set_card_color_purple",
        "roxa": "set_card_color_purple",
        "laranja": "set_card_color_orange",
        "preto": "set_card_color_black",
        "preta": "set_card_color_black",
        "verde": "set_card_color_green",
    }
    if mentions_card and any(color in normalized for color in color_actions):
        color = next(color for color in color_actions if color in normalized)
        return PlatformAssistantResult(
            f"Personalizei o cartão demonstrativo com a cor {color}. "
            "A preferência foi salva localmente.",
            navigation_url="/dashboard/cartoes",
            platform_action=color_actions[color],
            suggestions=("Bloquear cartão", "Ver cartão"),
        )

    if mentions_card or "personalizar cartão" in normalized or "personalizar cartao" in normalized:
        return PlatformAssistantResult(
            "Posso ajudar com o cartão demonstrativo final 7721. "
            "Você pode alterar a cor, o nome exibido ou bloquear e desbloquear. "
            "Qual ação deseja?",
            navigation_url="/dashboard/cartoes",
            suggestions=("Bloquear cartão", "Cartão azul", "Ver cartões"),
        )

    if any(word in normalized for word in ("saldo", "quanto tenho", "balanço", "balanco")):
        return PlatformAssistantResult(
            "O saldo demonstrativo disponível é de R$ 24.780,50, "
            "com variação positiva de 12,8% no período.",
            navigation_url="/dashboard",
            platform_action="show_overview",
            suggestions=("Ver atividades", "Esconder saldo"),
        )

    if any(word in normalized for word in ("atividade", "extrato", "movimentações", "movimentacoes")):
        return PlatformAssistantResult(
            "As atividades demonstrativas incluem: transferência recebida de "
            "R$ 1.280,00, compra no Mercado Central de R$ 186,42 e assinatura "
            "de R$ 49,90. Você pode filtrar entradas e saídas na página.",
            navigation_url="/dashboard/atividades",
            platform_action="show_activities",
            suggestions=("Ver entradas", "Ver saídas", "Exportar extrato"),
        )

    if any(word in normalized for word in ("fraude", "não reconheço", "nao reconheco", "comprometida")):
        return PlatformAssistantResult(
            "Entendi que há uma operação suspeita. Não compartilhe senha, CVV "
            "ou códigos. Abra um ticket para atendimento humano e revise os "
            "controles de segurança. Posso levar você ao centro de segurança.",
            navigation_url="/dashboard/seguranca",
            platform_action="security_review",
            suggestions=("Abrir ticket de fraude", "Revisar segurança"),
        )

    if any(
        phrase in normalized
        for phrase in (
            "cobrado duas vezes",
            "cobrada duas vezes",
            "cobrança duplicada",
            "cobranca duplicada",
            "duplicidade",
        )
    ):
        return PlatformAssistantResult(
            "Identifiquei uma possível cobrança duplicada. Compare o valor, a "
            "data e o estabelecimento. Não é necessário compartilhar o "
            "número do cartão; para análise e eventual tratativa, abra um ticket "
            "e informe os dois lançamentos.",
            navigation_url="/dashboard/atividades",
            platform_action="show_activities",
            suggestions=("Abrir ticket de cobrança duplicada", "Ver atividades"),
        )

    if any(word in normalized for word in ("segurança", "seguranca", "protecao", "proteção")):
        return PlatformAssistantResult(
            "A conta demonstrativa está com autenticação, alertas e conexão "
            "protegida. Você pode revisar cada controle na Central de Segurança.",
            navigation_url="/dashboard/seguranca",
            platform_action="security_review",
            suggestions=("Revisar segurança", "Abrir ticket"),
        )

    if any(word in normalized for word in ("transferir", "transferência", "transferencia", "pagamento", "pagar", "adicionar saldo", "depositar")):
        action_name = (
            "transferência" if "transfer" in normalized
            else "pagamento" if "paga" in normalized
            else "depósito"
        )
        return PlatformAssistantResult(
            f"A {action_name} é uma ação demonstrativa nesta versão. "
            "Nenhum dinheiro foi movimentado. Para uma operação real, a "
            "plataforma precisará validar saldo, limites e autorização forte.",
            navigation_url="/dashboard",
            platform_action="demo_financial_action",
            suggestions=("Ver saldo", "Ver atividades", "Abrir ticket"),
        )

    route_requests = (
        ("painel", "/dashboard", "Abrindo a visão geral financeira."),
        ("início", "/dashboard", "Abrindo a visão geral financeira."),
        ("inicio", "/dashboard", "Abrindo a visão geral financeira."),
    )
    for phrase, url, response in route_requests:
        if phrase in normalized and any(
            verb in normalized for verb in ("abrir", "navegar", "ir", "mostrar", "levar")
        ):
            return PlatformAssistantResult(
                response,
                navigation_url=url,
                platform_action="show_overview",
            )

    return None
