from typing import Annotated, Any, TypedDict

from langchain_core.messages import BaseMessage
from typing_extensions import NotRequired


def add_messages(
    left: list[BaseMessage],
    right: list[BaseMessage],
) -> list[BaseMessage]:
    """Concatena el historial de mensajes."""

    return left + right


class AgentState(TypedDict):
    """
    Estado global compartido por todos los nodos del
    sistema Multi-Agente.
    """

    # ==========================================================
    # Entrada del usuario
    # ==========================================================

    user_input: str

    # ==========================================================
    # Historial
    # ==========================================================

    chat_history: Annotated[
        list[BaseMessage],
        add_messages,
    ]

    # ==========================================================
    # Respuesta final
    # ==========================================================

    final_response: str

    # ==========================================================
    # Supervisor / Routing
    # ==========================================================

    current_agent: str

    supervisor_route: str

    completed_agents: list[str]

    agent_trace: list[str]

    # ==========================================================
    # Triage
    # ==========================================================

    intent: str

    confidence: float

    triage_summary: str

    triage_complete: bool

    requires_policy: bool

    requires_financial_action: bool

    # ==========================================================
    # RAG
    # ==========================================================

    retrieved_context: str

    retrieved_sources: list[str]

    rag_complete: bool

    # ==========================================================
    # Reasoning
    # ==========================================================

    reasoning_summary: str

    decision: str

    next_action: str

    iteration: int

    # ==========================================================
    # Tool Calling
    # ==========================================================

    selected_tool: str

    tool_arguments: dict[str, Any]

    tool_result: dict[str, Any]

    # ==========================================================
    # Reflection / Critic
    # ==========================================================

    critic_status: str

    critic_feedback: str

    reflection_count: int

    # ==========================================================
    # Estado financiero
    # ==========================================================

    pending_refund_request: dict[str, Any]

    verified_orders: dict[str, dict[str, Any]]

    financial_complete: bool

    # ==========================================================
    # Seguridad (Hora 8)
    # ==========================================================

    identity_verified: bool

    identity_message: str

    human_approved: bool

    approval_message: str

    operator: str

    # ==========================================================
    # Auditoría (Hora 8)
    # ==========================================================

    audit_id: str

    audit_timestamp: str

    # ==========================================================
    # Información opcional
    # ==========================================================

    error: NotRequired[str]