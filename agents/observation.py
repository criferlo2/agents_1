from langchain_core.messages import AIMessage

from state import AgentState


def observation_node(state: AgentState) -> dict:
    """
    Convierte el resultado en una respuesta para el usuario.

    Si únicamente se verificó la orden y existe una solicitud
    de reembolso pendiente, el flujo continúa automáticamente
    para ejecutar el reembolso.
    """

    selected_tool = state.get("selected_tool", "")
    result = state.get("tool_result", {})

    # -------------------------------------------------
    # Caso: el crítico rechazó la acción
    # -------------------------------------------------

    if state.get("critic_status") == "rechazado":

        final_response = (
            state.get("final_response")
            or state.get("critic_feedback")
            or "La operación fue rechazada por las validaciones."
        )

        print(f"[Observe] Acción rechazada: {final_response}")

        return {
            "final_response": final_response,
            "chat_history": [
                AIMessage(content=final_response),
            ],
        }

    # -------------------------------------------------
    # Caso: no hubo herramienta
    # -------------------------------------------------

    if not selected_tool:

        final_response = state.get(
            "final_response",
            "",
        ).strip()

        if not final_response:
            final_response = (
                "Necesito más información para continuar."
            )

        print("[Observe] Respuesta sin herramienta.")

        return {
            "final_response": final_response,
            "chat_history": [
                AIMessage(content=final_response),
            ],
        }

    success = bool(result.get("success", False))
    error = result.get("error", "")

    # -------------------------------------------------
    # CONSULTAR ORDEN
    # -------------------------------------------------

    if (
        selected_tool == "consultar_orden"
        and success
    ):

        pending_refund = state.get(
            "pending_refund_request",
            {},
        )

        if pending_refund:

            print(
                "[Observe] Orden verificada. "
                "Se continuará con el reembolso."
            )

            return {
                "decision": "usar_herramienta",
                "selected_tool": "",
                "tool_arguments": {},
                "tool_result": {},
                "critic_status": "",
                "critic_feedback": "",
                "next_action": "reason",
            }

        final_response = (
            f"La orden {result.get('order_id')} fue verificada. "
            f"Su estado es {result.get('status')} "
            f"y la entrega figura como "
            f"{result.get('delivery_status')}."
        )

    # -------------------------------------------------
    # REEMBOLSO
    # -------------------------------------------------

    elif (
        selected_tool == "procesar_reembolso"
        and success
    ):

        final_response = (
            "La solicitud simulada de reembolso fue registrada "
            "correctamente y quedó pendiente de revisión.\n\n"
            f"Referencia: {result.get('refund_request_id')}."
        )

        return {
            "pending_refund_request": {},
            "final_response": final_response,
            "chat_history": [
                AIMessage(content=final_response),
            ],
        }

    # -------------------------------------------------
    # Errores
    # -------------------------------------------------

    elif error == "identity_mismatch":

        return {
            "identity_verified": False,
            "human_approved": False,
            "final_response": (
                "No pude validar que el cliente sea el propietario "
                "de la orden."
            ),
            "chat_history": [
                AIMessage(
                    content=(
                        "No pude validar que el cliente sea "
                        "el propietario de la orden."
                    )
                )
            ],
        }

    elif error == "order_not_found":

        final_response = (
            "No encontré la orden indicada."
        )

    elif error == "refund_not_eligible":

        final_response = (
            "La orden no es elegible para reembolso."
        )

    elif error == "currency_mismatch":

        final_response = (
            "La moneda solicitada no coincide con la de la orden."
        )

    elif error == "amount_exceeds_order_total":

        final_response = (
            "El importe solicitado supera el total de la orden."
        )

    elif error == "critic_not_approved":

        final_response = (
            "La acción fue bloqueada por el crítico."
        )

    else:

        final_response = (
            "No fue posible completar la operación."
        )

    print(f"[Observe] Respuesta: {final_response}")

    return {
        "final_response": final_response,
        "chat_history": [
            AIMessage(content=final_response),
        ],
    }