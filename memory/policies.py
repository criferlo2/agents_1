from langchain_core.documents import Document


FAKE_RETURN_POLICIES = [
    Document(
        page_content=(
            "Política POL-001 — Pedido incompleto. "
            "Cuando un cliente informa que faltan artículos, debe proporcionar "
            "el número de orden y la lista de productos faltantes. "
            "El caso debe registrarse dentro de los 14 días posteriores "
            "a la entrega. No se debe prometer un reembolso automático."
        ),
        metadata={
            "policy_id": "POL-001",
            "category": "pedido_incompleto",
            "version": "1.0",
        },
    ),
    Document(
        page_content=(
            "Política POL-002 — Producto dañado. "
            "El cliente debe proporcionar el número de orden y una descripción "
            "del daño. El agente puede solicitar evidencia adicional. "
            "La solución puede ser reemplazo, crédito o revisión manual, "
            "dependiendo de la evaluación del caso."
        ),
        metadata={
            "policy_id": "POL-002",
            "category": "producto_danado",
            "version": "1.0",
        },
    ),
    Document(
        page_content=(
            "Política POL-003 — Reembolso. "
            "Un reembolso solo puede procesarse después de validar la orden, "
            "la identidad del cliente y la elegibilidad según la política. "
            "El agente no debe confirmar un reembolso antes de completar "
            "las validaciones requeridas."
        ),
        metadata={
            "policy_id": "POL-003",
            "category": "reembolso",
            "version": "1.0",
        },
    ),
    Document(
        page_content=(
            "Política POL-004 — Estado de orden. "
            "Para consultar una orden, el cliente debe proporcionar un número "
            "de orden válido. No se debe inventar el estado, la fecha de entrega "
            "ni la información del transportista."
        ),
        metadata={
            "policy_id": "POL-004",
            "category": "estado_orden",
            "version": "1.0",
        },
    ),
    Document(
        page_content=(
            "Política POL-005 — Plazo general de devoluciones. "
            "Las solicitudes deben presentarse dentro de los 30 días posteriores "
            "a la entrega. Ciertos productos pueden requerir revisión manual. "
            "La recepción de una solicitud no implica su aprobación."
        ),
        metadata={
            "policy_id": "POL-005",
            "category": "devoluciones",
            "version": "1.0",
        },
    ),
]