from state import AgentState


def action_node(state: AgentState) -> dict:
    """Ejecuta una acción simulada a partir de la decisión."""

    action = state["next_action"]
    sources = state.get("retrieved_sources", [])

    print(f"[Act] Ejecutando: {action}")

    if action == "consultar_orden":
        tool_result = {
            "success": True,
            "action": action,
            "message": (
                "Se requiere un número de orden antes de realizar "
                "la consulta."
            ),
            "sources": sources,
        }

    elif action == "consultar_politicas":
        tool_result = {
            "success": bool(sources),
            "action": action,
            "message": (
                "Se recuperaron políticas relacionadas."
                if sources
                else "No se encontraron políticas relacionadas."
            ),
            "sources": sources,
        }

    elif action == "solicitar_informacion":
        tool_result = {
            "success": True,
            "action": action,
            "message": (
                "Se debe solicitar el número de orden y los datos "
                "necesarios para validar el reclamo."
            ),
            "sources": sources,
        }

    else:
        tool_result = {
            "success": True,
            "action": "responder",
            "message": (
                "El reclamo puede responderse con la información "
                "disponible."
            ),
            "sources": sources,
        }

    return {
        "tool_result": tool_result,
    }