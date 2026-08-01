import os
from typing import Literal

from langchain_core.messages import BaseMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

from prompts.reasoning_prompts import REASONING_SYSTEM_PROMPT
from state import AgentState


class ReasoningDecision(BaseModel):
    decision: Literal[
        "consultar_orden",
        "revisar_reembolso",
        "pedido_incompleto",
        "reclamo_general",
    ] = Field(
        description="Clasificación principal del reclamo"
    )

    reasoning_summary: str = Field(
        description=(
            "Explicación breve y verificable basada en la solicitud "
            "y las políticas recuperadas"
        )
    )

    next_action: Literal[
        "consultar_orden",
        "consultar_politicas",
        "solicitar_informacion",
        "responder",
    ] = Field(
        description="Acción que debe realizar el sistema"
    )


def create_reasoning_model():
    """Crea el modelo con salida validada por Pydantic."""

    llm = ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o"),
        temperature=0,
    )

    return llm.with_structured_output(ReasoningDecision)


def format_history(
    messages: list[BaseMessage],
    limit: int = 6,
) -> str:
    """Convierte los mensajes recientes en texto para el prompt."""

    if not messages:
        return "No existe historial anterior."

    recent_messages = messages[-limit:]
    formatted_messages: list[str] = []

    for message in recent_messages:
        role = getattr(message, "type", "mensaje")
        content = str(message.content)

        formatted_messages.append(
            f"{role}: {content}"
        )

    return "\n".join(formatted_messages)


def reasoning_node(state: AgentState) -> dict:
    """Razona usando la consulta, el historial y el contexto RAG."""

    model = create_reasoning_model()

    history = format_history(
        state.get("chat_history", [])
    )

    retrieved_context = state.get(
        "retrieved_context",
        "No se recuperaron políticas.",
    )

    human_prompt = f"""
SOLICITUD ACTUAL:
{state["user_input"]}

HISTORIAL RECIENTE:
{history}

POLÍTICAS RECUPERADAS:
{retrieved_context}
"""

    result = model.invoke(
        [
            ("system", REASONING_SYSTEM_PROMPT),
            ("human", human_prompt),
        ]
    )

    iteration = state.get("iteration", 0) + 1

    print(f"[Reason] Decisión: {result.decision}")
    print(f"[Reason] Acción: {result.next_action}")
    print(f"[Reason] Iteración: {iteration}")

    return {
        "decision": result.decision,
        "reasoning_summary": result.reasoning_summary,
        "next_action": result.next_action,
        "iteration": iteration,
    }
