from typing import Any

from state import AgentState


MAX_REFLECTIONS = 3
ALLOWED_TOOLS = {
    "consultar_orden",
    "procesar_reembolso",
}


def reject(
    message: str,
) -> dict[str, Any]:
    """Construye una respuesta de rechazo seguro."""

    print(f"[Critic] Rechazado: {message}")

    return {
        "critic_status": "rechazado",
        "critic_feedback": message,
        "next_action": "responder",
        "selected_tool": "",
        "tool_arguments": {},
        "final_response": message,
    }


def critic_node(state: AgentState) -> dict:
    """
    Revisa la llamada propuesta antes de ejecutarla.

    El crítico no confía automáticamente en la decisión del LLM.
    Aplica validaciones deterministas sobre los argumentos y el
    estado previamente verificado.
    """

    tool_name = state.get("selected_tool", "")
    arguments = state.get("tool_arguments", {})
    reflection_count = state.get("reflection_count", 0)

    print(f"[Critic] Revisando: {tool_name}")

    if tool_name not in ALLOWED_TOOLS:
        return reject(
            "La acción propuesta no pertenece a las herramientas permitidas."
        )

    if reflection_count >= MAX_REFLECTIONS:
        return reject(
            "La operación excedió el límite de autocorrecciones y "
            "requiere revisión manual."
        )

    if tool_name == "consultar_orden":
        order_id = str(arguments.get("order_id", "")).strip().upper()
        customer_id = str(
            arguments.get("customer_id", "")
        ).strip().upper()

        if not order_id or not customer_id:
            return reject(
                "Para consultar la orden se necesitan order_id y customer_id."
            )

        print("[Critic] Consulta de orden aprobada.")

        return {
            "critic_status": "aprobado",
            "critic_feedback": "",
            "next_action": "ejecutar_herramienta",
        }

    # Validaciones para procesar_reembolso
    required_fields = {
        "order_id",
        "customer_id",
        "reason",
        "amount",
        "currency",
    }

    missing_fields = [
        field
        for field in required_fields
        if arguments.get(field) in (None, "")
    ]

    if missing_fields:
        return reject(
            "Faltan datos obligatorios para el reembolso: "
            + ", ".join(sorted(missing_fields))
            + "."
        )

    order_id = str(arguments["order_id"]).strip().upper()
    customer_id = str(arguments["customer_id"]).strip().upper()
    currency = str(arguments["currency"]).strip().upper()

    try:
        amount = float(arguments["amount"])
    except (TypeError, ValueError):
        return reject(
            "El importe del reembolso no tiene un formato válido."
        )

    if amount <= 0:
        return reject(
            "El importe del reembolso debe ser mayor que cero."
        )

    verified_orders = state.get("verified_orders", {})
    verified_order = verified_orders.get(order_id)

    if verified_order is None:
        feedback = (
            f"Antes de procesar el reembolso debes ejecutar "
            f"consultar_orden con order_id={order_id} y "
            f"customer_id={customer_id}. Después retoma la "
            f"solicitud de reembolso."
        )

        print("[Critic] Corrección requerida.")
        print(f"[Critic] Feedback: {feedback}")

        return {
            "critic_status": "corregir",
            "critic_feedback": feedback,
            "reflection_count": reflection_count + 1,
            "pending_refund_request": arguments,
            "next_action": "reflexionar",
            "selected_tool": "",
            "tool_arguments": {},
        }

    verified_customer_id = str(
        verified_order.get("customer_id", "")
    ).strip().upper()

    if verified_customer_id != customer_id:
        return reject(
            "El cliente del reembolso no coincide con el propietario "
            "de la orden verificada."
        )

    if not bool(verified_order.get("refund_eligible", False)):
        return reject(
            "La orden verificada no es elegible para reembolso."
        )

    order_currency = str(
        verified_order.get("currency", "")
    ).strip().upper()

    if currency != order_currency:
        return reject(
            "La moneda solicitada no coincide con la moneda "
            "de la orden verificada."
        )

    try:
        order_total = float(verified_order.get("total", 0))
    except (TypeError, ValueError):
        return reject(
            "El total de la orden verificada no es válido."
        )

    if amount > order_total:
        return reject(
            f"El importe solicitado supera el total de la orden, "
            f"que es {order_total:.2f} {order_currency}."
        )

    print("[Critic] Reembolso aprobado para ejecución simulada.")

    return {
        "critic_status": "aprobado",
        "critic_feedback": "",
        "next_action": "ejecutar_herramienta",
    }