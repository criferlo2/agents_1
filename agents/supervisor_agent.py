from state import AgentState


FINANCIAL_INTENTS = {
    "consultar_orden",
    "solicitar_reembolso",
}


def supervisor_agent_node(state: AgentState) -> dict:
    """
    Coordina los agentes especializados mediante reglas explícitas.

    Orden:
    1. Triage
    2. RAG cuando sea necesario
    3. Financiero cuando sea necesario
    4. Respuesta
    """

    if not state.get("triage_complete", False):
        route = "triage"

    elif (
        state.get("requires_policy", False)
        and not state.get("rag_complete", False)
    ):
        route = "rag"

    elif (
        (
            state.get("requires_financial_action", False)
            or state.get("intent") in FINANCIAL_INTENTS
        )
        and not state.get("financial_complete", False)
    ):
        route = "financial"

    else:
        route = "response"

    print(f"[Supervisor] Próximo agente: {route}")

    trace = list(state.get("agent_trace", []))
    trace.append(f"supervisor:{route}")

    return {
        "current_agent": "supervisor",
        "supervisor_route": route,
        "agent_trace": trace,
    }