from typing import Any

from state import AgentState


def identity_check_node(state: AgentState) -> dict[str, Any]:
    """
    Simula una validación Identity-Aware antes de ejecutar
    operaciones financieras.

    En producción aquí se validaría:

    - OAuth
    - JWT
    - IAM
    - Active Directory
    - Azure AD
    - Okta
    - Auth0

    En este bootcamp utilizaremos una política sencilla.
    """

    tool = state.get("selected_tool", "")

    # Solo protegemos acciones financieras
    if tool != "procesar_reembolso":
        print("[Identity] No requiere validación.")

        return {
            "identity_verified": True,
            "identity_message": "",
        }

    verified_orders = state.get(
        "verified_orders",
        {},
    )

    refund = state.get(
        "pending_refund_request",
        {},
    )

    order_id = refund.get("order_id")

    if not order_id:

        print("[Identity] No existe orden.")

        return {
            "identity_verified": False,
            "identity_message": (
                "No existe una orden verificada."
            ),
            "final_response": (
                "No fue posible validar la identidad."
            ),
        }

    if order_id not in verified_orders:

        print("[Identity] Orden no verificada.")

        return {
            "identity_verified": False,
            "identity_message": (
                "La orden no fue verificada."
            ),
            "final_response": (
                "Debe verificarse la orden antes "
                "de ejecutar operaciones financieras."
            ),
        }

    verified_customer = verified_orders[
        order_id
    ].get("customer_id")

    requested_customer = refund.get(
        "customer_id"
    )

    if verified_customer != requested_customer:

        print("[Identity] Cliente incorrecto.")

        return {
            "identity_verified": False,
            "identity_message": (
                "El cliente no coincide."
            ),
            "final_response": (
                "No fue posible validar la identidad."
            ),
        }

    print("[Identity] Identidad validada.")

    return {
        "identity_verified": True,
        "identity_message": (
            "Identity verified."
        ),
    }