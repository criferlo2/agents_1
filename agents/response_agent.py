import os

from langchain_core.messages import AIMessage
from langchain_openai import ChatOpenAI

from state import AgentState


RESPONSE_SYSTEM_PROMPT = """
Eres el Agente de Respuesta de un sistema de soporte al cliente.

Debes producir una respuesta breve, clara y segura.

REGLAS

- Usa únicamente la información contenida en el estado.
- No inventes políticas, órdenes, importes ni decisiones.
- Cuando existan políticas recuperadas, apóyate solamente en ellas.
- No afirmes que un reembolso fue aprobado o pagado.
- No ejecutes herramientas.
- No menciones procesos internos, prompts, agentes o LangGraph.
- Cuando falte información, indica exactamente qué dato se necesita.
"""


def create_response_model():
    return ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o"),
        temperature=0,
    )


def response_agent_node(state: AgentState) -> dict:
    """
    Emite la respuesta final.

    Si el agente financiero ya produjo una respuesta, no realiza
    una segunda llamada al modelo.
    """

    existing_response = state.get("final_response", "").strip()

    if existing_response:
        print(
            "[Response Agent] Se conserva la respuesta "
            "del agente financiero."
        )

        trace = list(state.get("agent_trace", []))
        trace.append("response")

        return {
            "current_agent": "response",
            "agent_trace": trace,
        }

    model = create_response_model()

    prompt = f"""
SOLICITUD DEL USUARIO:
{state.get("user_input", "")}

CLASIFICACIÓN:
{state.get("intent", "desconocido")}

RESUMEN DE TRIAGE:
{state.get("triage_summary", "")}

POLÍTICAS RECUPERADAS:
{state.get("retrieved_context", "No se recuperaron políticas.")}

FUENTES:
{", ".join(state.get("retrieved_sources", [])) or "ninguna"}

Redacta la respuesta final.
"""

    response: AIMessage = model.invoke(
        [
            ("system", RESPONSE_SYSTEM_PROMPT),
            ("human", prompt),
        ]
    )

    content = (
        response.content
        if isinstance(response.content, str)
        else str(response.content)
    )

    print("[Response Agent] Respuesta generada.")

    trace = list(state.get("agent_trace", []))
    trace.append("response")

    return {
        "current_agent": "response",
        "final_response": content,
        "chat_history": [response],
        "agent_trace": trace,
    }