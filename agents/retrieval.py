from memory.vector_store import retrieve_policies
from state import AgentState


def retrieval_node(state: AgentState) -> dict:
    """Recupera políticas relacionadas desde ChromaDB."""

    context, sources = retrieve_policies(
        query=state["user_input"],
        limit=3,
    )

    print(
        "[Retrieve] Políticas recuperadas:",
        ", ".join(sources) if sources else "ninguna",
    )

    return {
        "retrieved_context": context,
        "retrieved_sources": sources,
        "next_action": "seleccionar_herramienta",
    }