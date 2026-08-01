import os
from typing import Literal

from langchain_openai import ChatOpenAI
from pydantic import BaseModel, ConfigDict, Field

from state import AgentState


class TriageResult(BaseModel):
    """Salida estructurada del agente de Triage."""

    model_config = ConfigDict(extra="forbid")

    intent: Literal[
        "consultar_orden",
        "solicitar_reembolso",
        "consultar_politica",
        "reportar_entrega",
        "informacion_general",
        "desconocido",
    ] = Field(
        description="Categoría principal de la solicitud."
    )

    confidence: float = Field(
        ge=0,
        le=1,
        description="Confianza de clasificación entre 0 y 1.",
    )

    requires_policy: bool = Field(
        description=(
            "Indica si se deben recuperar políticas antes "
            "de preparar la respuesta o acción."
        )
    )

    requires_financial_action: bool = Field(
        description=(
            "Indica si la solicitud requiere consultar una orden "
            "o procesar una acción financiera."
        )
    )

    summary: str = Field(
        min_length=1,
        max_length=300,
        description="Resumen operativo y breve de la solicitud.",
    )


TRIAGE_SYSTEM_PROMPT = """
Eres el Agente de Triage de un sistema de soporte al cliente.

Tu única responsabilidad es clasificar la solicitud.
No debes resolver el caso.
No debes ejecutar herramientas.
No debes inventar información.

CLASIFICACIONES

- consultar_orden:
  El usuario quiere conocer o comprobar una orden específica.

- solicitar_reembolso:
  El usuario solicita devolución, reembolso o compensación.

- consultar_politica:
  El usuario pregunta por condiciones, plazos, devoluciones
  o reglas de la empresa.

- reportar_entrega:
  El usuario reporta un pedido faltante, incompleto, dañado,
  retrasado o no entregado sin solicitar todavía un reembolso.

- informacion_general:
  Pregunta general de atención al cliente.

- desconocido:
  No existe información suficiente para clasificar.

REGLAS

- solicitar_reembolso requiere políticas y acción financiera.
- consultar_orden requiere acción financiera, pero no necesariamente RAG.
- consultar_politica requiere políticas, pero no acción financiera.
- reportar_entrega requiere políticas para orientar el procedimiento.
- Devuelve únicamente la estructura solicitada.
"""


def create_triage_model():
    """Crea el modelo de Triage con salida estructurada."""

    model = ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o"),
        temperature=0,
    )

    return model.with_structured_output(
        TriageResult,
        method="json_schema",
        strict=True,
    )


def triage_agent_node(state: AgentState) -> dict:
    """Clasifica la solicitud y devuelve el control al Supervisor."""

    model = create_triage_model()

    result: TriageResult = model.invoke(
        [
            ("system", TRIAGE_SYSTEM_PROMPT),
            ("human", state.get("user_input", "")),
        ]
    )

    print("[Triage] Clasificación completada.")
    print(f"[Triage] Intención: {result.intent}")
    print(f"[Triage] Confianza: {result.confidence:.2f}")
    print(f"[Triage] Requiere RAG: {result.requires_policy}")
    print(
        "[Triage] Requiere agente financiero:",
        result.requires_financial_action,
    )

    completed = list(state.get("completed_agents", []))
    completed.append("triage")

    trace = list(state.get("agent_trace", []))
    trace.append("triage")

    return {
        "current_agent": "triage",
        "intent": result.intent,
        "confidence": result.confidence,
        "requires_policy": result.requires_policy,
        "requires_financial_action": (
            result.requires_financial_action
        ),
        "triage_summary": result.summary,
        "triage_complete": True,
        "completed_agents": completed,
        "agent_trace": trace,
    }