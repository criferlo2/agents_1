from typing import Literal

from langgraph.graph import END, START, StateGraph

from state import AgentState

from agents.critic import critic_node
from agents.observation import observation_node
from agents.tool_executor import tool_executor_node
from agents.tool_reasoning import tool_reasoning_node

from audit.logger import audit_node

from security.approval import approval_node
from security.identity import identity_check_node


# ---------------------------------------------------
# Tipos de rutas
# ---------------------------------------------------

ReasonRoute = Literal[
    "critic",
    "observe",
]

CriticRoute = Literal[
    "reason",
    "identity",
    "observe",
]

IdentityRoute = Literal[
    "approval",
    "observe",
]

ApprovalRoute = Literal[
    "tool",
    "observe",
]

ObserveRoute = Literal[
    "reason",
    "finalize",
]


# ---------------------------------------------------
# Router después de Reason
# ---------------------------------------------------

def route_after_reason(
    state: AgentState,
) -> ReasonRoute:
    """
    Decide si el agente debe pasar por el crítico
    o finalizar sin ejecutar una herramienta.
    """

    decision = state.get("decision", "")

    if decision == "usar_herramienta":
        return "critic"

    return "observe"


# ---------------------------------------------------
# Router después del Critic
# ---------------------------------------------------

def route_after_critic(
    state: AgentState,
) -> CriticRoute:
    """
    Si el crítico aprueba, continúa con identidad.

    Si rechaza, permite una reflexión antes de finalizar.
    """

    critic_status = state.get(
        "critic_status",
        "",
    )

    reflection_count = state.get(
        "reflection_count",
        0,
    )

    if critic_status == "aprobado":
        return "identity"

    if critic_status == "rechazado":
        if reflection_count < 1:
            return "reason"

        return "observe"

    return "observe"


# ---------------------------------------------------
# Router después de Identity
# ---------------------------------------------------

def route_after_identity(
    state: AgentState,
) -> IdentityRoute:
    """
    Continúa únicamente si la identidad fue validada
    o la herramienta no requiere validación adicional.
    """

    if state.get("identity_verified", False):
        return "approval"

    return "observe"


# ---------------------------------------------------
# Router después de Approval
# ---------------------------------------------------

def route_after_approval(
    state: AgentState,
) -> ApprovalRoute:
    """
    Ejecuta la herramienta únicamente si existe
    aprobación humana.
    """

    if state.get("human_approved", False):
        return "tool"

    return "observe"


# ---------------------------------------------------
# Router después de Observe
# ---------------------------------------------------

def route_after_observe(
    state: AgentState,
) -> ObserveRoute:
    """
    Vuelve a Reason cuando:

    - se verificó una orden;
    - existe una solicitud de reembolso pendiente;
    - Observation indicó que debe continuar.

    En cualquier otro caso finaliza el subgrafo.
    """

    next_action = state.get(
        "next_action",
        "",
    )

    pending_refund = state.get(
        "pending_refund_request",
        {},
    )

    if (
        next_action == "reason"
        and pending_refund
    ):
        return "reason"

    return "finalize"


# ---------------------------------------------------
# Nodo de finalización
# ---------------------------------------------------

def finalize_financial_node(
    state: AgentState,
) -> dict:
    """
    Marca el subgrafo financiero como completado.

    Este valor permite que el supervisor continúe
    hacia el agente de respuesta y evita ciclos.
    """

    print("[Financial] Flujo financiero completado.")

    return {
        "financial_complete": True,
        "current_agent": "financial",
        "next_action": "",
    }


# ---------------------------------------------------
# Construcción del subgrafo financiero
# ---------------------------------------------------

builder = StateGraph(AgentState)


# ---------------------------------------------------
# Registro de nodos
# ---------------------------------------------------

builder.add_node(
    "reason",
    tool_reasoning_node,
)

builder.add_node(
    "critic",
    critic_node,
)

builder.add_node(
    "identity",
    identity_check_node,
)

builder.add_node(
    "approval",
    approval_node,
)

builder.add_node(
    "tool",
    tool_executor_node,
)

builder.add_node(
    "audit",
    audit_node,
)

builder.add_node(
    "observe",
    observation_node,
)

builder.add_node(
    "finalize",
    finalize_financial_node,
)


# ---------------------------------------------------
# Entrada del subgrafo
# ---------------------------------------------------

builder.add_edge(
    START,
    "reason",
)


# ---------------------------------------------------
# Reason
# ---------------------------------------------------

builder.add_conditional_edges(
    "reason",
    route_after_reason,
    {
        "critic": "critic",
        "observe": "observe",
    },
)


# ---------------------------------------------------
# Critic / Reflection
# ---------------------------------------------------

builder.add_conditional_edges(
    "critic",
    route_after_critic,
    {
        "reason": "reason",
        "identity": "identity",
        "observe": "observe",
    },
)


# ---------------------------------------------------
# Identity-aware validation
# ---------------------------------------------------

builder.add_conditional_edges(
    "identity",
    route_after_identity,
    {
        "approval": "approval",
        "observe": "observe",
    },
)


# ---------------------------------------------------
# Human-in-the-loop
# ---------------------------------------------------

builder.add_conditional_edges(
    "approval",
    route_after_approval,
    {
        "tool": "tool",
        "observe": "observe",
    },
)


# ---------------------------------------------------
# Ejecución, auditoría y observación
# ---------------------------------------------------

builder.add_edge(
    "tool",
    "audit",
)

builder.add_edge(
    "audit",
    "observe",
)


# ---------------------------------------------------
# Continuación o finalización
# ---------------------------------------------------

builder.add_conditional_edges(
    "observe",
    route_after_observe,
    {
        "reason": "reason",
        "finalize": "finalize",
    },
)


# ---------------------------------------------------
# Salida
# ---------------------------------------------------

builder.add_edge(
    "finalize",
    END,
)


# ---------------------------------------------------
# Compilación
# ---------------------------------------------------

financial_graph = builder.compile()