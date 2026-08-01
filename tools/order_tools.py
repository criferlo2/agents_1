from typing import Literal

from langchain_core.tools import tool
from pydantic import BaseModel, ConfigDict, Field


# Base de datos simulada para el bootcamp.
FAKE_ORDERS = {
    "ORD-1001": {
        "customer_id": "CLI-001",
        "status": "entregado",
        "delivery_status": "entrega_incompleta",
        "items": [
            {
                "name": "Camiseta azul",
                "quantity": 2,
                "delivered": 0,
            },
            {
                "name": "Pantalón negro",
                "quantity": 1,
                "delivered": 1,
            },
        ],
        "total": 89.90,
        "currency": "USD",
        "refund_eligible": True,
    },
    "ORD-1002": {
        "customer_id": "CLI-002",
        "status": "en_transito",
        "delivery_status": "pendiente",
        "items": [
            {
                "name": "Zapatos deportivos",
                "quantity": 1,
                "delivered": 0,
            }
        ],
        "total": 120.00,
        "currency": "USD",
        "refund_eligible": False,
    },
}


class ConsultarOrdenInput(BaseModel):
    """Argumentos estrictos para consultar una orden."""

    model_config = ConfigDict(extra="forbid")

    order_id: str = Field(
        description=(
            "Identificador exacto de la orden. "
            "Debe tener un formato como ORD-1001."
        ),
        min_length=8,
        max_length=30,
    )

    customer_id: str = Field(
        description=(
            "Identificador del cliente propietario de la orden. "
            "Debe tener un formato como CLI-001."
        ),
        min_length=7,
        max_length=30,
    )


class ProcesarReembolsoInput(BaseModel):
    """Argumentos estrictos para solicitar un reembolso simulado."""

    model_config = ConfigDict(extra="forbid")

    order_id: str = Field(
        description="Identificador exacto de la orden.",
        min_length=8,
        max_length=30,
    )

    customer_id: str = Field(
        description="Identificador del propietario de la orden.",
        min_length=7,
        max_length=30,
    )

    reason: Literal[
        "pedido_incompleto",
        "producto_danado",
        "producto_incorrecto",
        "cancelacion",
    ] = Field(
        description="Motivo normalizado del reembolso."
    )

    amount: float = Field(
        description="Importe solicitado para el reembolso.",
        gt=0,
        le=10000,
    )

    currency: Literal["USD", "EUR"] = Field(
        description="Moneda del reembolso."
    )


@tool(
    "consultar_orden",
    args_schema=ConsultarOrdenInput,
)
def consultar_orden(
    order_id: str,
    customer_id: str,
) -> dict:
    """Consulta una orden simulada después de validar su propietario."""

    normalized_order_id = order_id.strip().upper()
    normalized_customer_id = customer_id.strip().upper()

    order = FAKE_ORDERS.get(normalized_order_id)

    if order is None:
        return {
            "success": False,
            "error": "order_not_found",
            "message": "La orden indicada no existe.",
            "order_id": normalized_order_id,
        }

    if order["customer_id"] != normalized_customer_id:
        return {
            "success": False,
            "error": "identity_mismatch",
            "message": (
                "El identificador del cliente no corresponde "
                "al propietario de la orden."
            ),
            "order_id": normalized_order_id,
        }

    return {
        "success": True,
        "order_id": normalized_order_id,
        "customer_id": normalized_customer_id,
        "status": order["status"],
        "delivery_status": order["delivery_status"],
        "items": order["items"],
        "total": order["total"],
        "currency": order["currency"],
        "refund_eligible": order["refund_eligible"],
    }


@tool(
    "procesar_reembolso",
    args_schema=ProcesarReembolsoInput,
)
def procesar_reembolso(
    order_id: str,
    customer_id: str,
    reason: str,
    amount: float,
    currency: str,
) -> dict:
    """
    Registra una solicitud simulada de reembolso.

    No ejecuta movimientos financieros reales.
    """

    normalized_order_id = order_id.strip().upper()
    normalized_customer_id = customer_id.strip().upper()
    normalized_currency = currency.strip().upper()

    order = FAKE_ORDERS.get(normalized_order_id)

    if order is None:
        return {
            "success": False,
            "error": "order_not_found",
            "message": "No se puede reembolsar una orden inexistente.",
        }

    if order["customer_id"] != normalized_customer_id:
        return {
            "success": False,
            "error": "identity_mismatch",
            "message": (
                "No se pudo validar la identidad asociada a la orden."
            ),
        }

    if not order["refund_eligible"]:
        return {
            "success": False,
            "error": "refund_not_eligible",
            "message": (
                "La orden no está marcada como elegible "
                "para reembolso."
            ),
        }

    if normalized_currency != order["currency"]:
        return {
            "success": False,
            "error": "currency_mismatch",
            "message": (
                "La moneda solicitada no coincide con "
                "la moneda de la orden."
            ),
        }

    if amount > order["total"]:
        return {
            "success": False,
            "error": "amount_exceeds_order_total",
            "message": (
                "El importe solicitado supera el total de la orden."
            ),
            "maximum_amount": order["total"],
        }

    return {
        "success": True,
        "simulation": True,
        "status": "pending_review",
        "refund_request_id": f"REF-{normalized_order_id}",
        "order_id": normalized_order_id,
        "customer_id": normalized_customer_id,
        "reason": reason,
        "amount": round(amount, 2),
        "currency": normalized_currency,
        "message": (
            "La solicitud simulada de reembolso fue registrada "
            "y quedó pendiente de revisión."
        ),
    }


AVAILABLE_TOOLS = [
    consultar_orden,
    procesar_reembolso,
]

TOOLS_BY_NAME = {
    tool_object.name: tool_object
    for tool_object in AVAILABLE_TOOLS
}