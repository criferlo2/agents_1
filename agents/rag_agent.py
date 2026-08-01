from memory.vector_store import retrieve_policies
from state import AgentState


def build_rag_query(state: AgentState) -> str:
    """
    Construye una consulta enriquecida utilizando la entrada
    y la clasificación de Triage.
    """

    user_input = state.get("user_input", "")
    intent = state.get("intent", "")
    summary = state.get("triage_summary", "")

    return (
        f"Intención: {intent}\n"
        f"Resumen: {summary}\n"
        f"Solicitud: {user_input}"
    )


def rag_agent_node(state: AgentState) -> dict:
    """
    Recupera políticas relevantes y devuelve el control
    al Supervisor.
    """

    query = build_rag_query(state)

    context, sources = retrieve_policies(
        query=query,
        limit=3,
    )

    print("[RAG Agent] Recuperación completada.")
    print(
        "[RAG Agent] Fuentes:",
        ", ".join(sources) if sources else "ninguna",
    )

    completed = list(state.get("completed_agents", []))
    completed.append("rag")

    trace = list(state.get("agent_trace", []))
    trace.append("rag")

    return {
        "current_agent": "rag",
        "retrieved_context": context,
        "retrieved_sources": sources,
        "rag_complete": True,
        "completed_agents": completed,
        "agent_trace": trace,
    }