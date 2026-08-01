from typing import Any

from state import AgentState


def approval_node(
    state: AgentState,
) -> dict[str, Any]:
    """
    Nodo Human-in-the-Loop.

    Antes de ejecutar un reembolso
    un operador debe aprobarlo.
    """

    tool = state.get(
        "selected_tool",
        ""
    )

    if tool != "procesar_reembolso":

        return {
            "human_approved": True,
        }

    print()
    print("=" * 60)
    print(" HUMAN APPROVAL REQUIRED ")
    print("=" * 60)

    refund = state.get(
        "pending_refund_request",
        {}
    )

    print(
        f"Orden     : {refund.get('order_id')}"
    )

    print(
        f"Cliente   : {refund.get('customer_id')}"
    )

    print(
        f"Importe   : {refund.get('amount')} "
        f"{refund.get('currency')}"
    )

    print(
        f"Motivo    : {refund.get('reason')}"
    )

    print()

    decision = (
        input(
            "approve / reject : "
        )
        .strip()
        .lower()
    )

    if decision == "approve":

        print(
            "[Approval] Operación aprobada."
        )

        return {
            "human_approved": True,
            "approval_message": (
                "Approved by operator."
            ),
        }

    print(
        "[Approval] Operación rechazada."
    )

    return {
        "human_approved": False,
        "approval_message": (
            "Rejected by operator."
        ),
        "final_response": (
            "La operación fue cancelada "
            "por un operador."
        ),
    }