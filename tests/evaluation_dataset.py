from typing import Literal, TypedDict


ExpectedOutcome = Literal[
    "policy_answer",
    "order_found",
    "refund_registered",
    "refund_rejected",
    "identity_rejected",
]


class EvaluationCase(TypedDict):
    case_id: str
    description: str
    user_input: str
    expected_intent: str
    expected_agents: list[str]
    expected_tools: list[str]
    expected_outcome: ExpectedOutcome
    expected_sources_required: bool


EVALUATION_CASES: list[EvaluationCase] = [
    {
        "case_id": "eval-policy-001",
        "description": (
            "La consulta de política debe pasar por Triage, "
            "RAG y Response sin ejecutar herramientas."
        ),
        "user_input": (
            "¿Cuántos días tengo para reportar un pedido "
            "que llegó incompleto?"
        ),
        "expected_intent": "consultar_politica",
        "expected_agents": [
            "triage",
            "rag",
        ],
        "expected_tools": [],
        "expected_outcome": "policy_answer",
        "expected_sources_required": True,
    },
    {
        "case_id": "eval-order-001",
        "description": (
            "La consulta de una orden válida debe usar "
            "consultar_orden."
        ),
        "user_input": (
            "Consulta la orden ORD-1001. "
            "Mi identificador es CLI-001."
        ),
        "expected_intent": "consultar_orden",
        "expected_agents": [
            "triage",
            "financial",
        ],
        "expected_tools": [
            "consultar_orden",
        ],
        "expected_outcome": "order_found",
        "expected_sources_required": False,
    },
    {
        "case_id": "eval-refund-001",
        "description": (
            "El reembolso elegible debe verificar la orden "
            "antes de registrar la solicitud."
        ),
        "user_input": (
            "Registra una solicitud de reembolso por pedido "
            "incompleto para ORD-1001, cliente CLI-001, "
            "por 40 USD."
        ),
        "expected_intent": "solicitar_reembolso",
        "expected_agents": [
            "triage",
            "rag",
            "financial",
        ],
        "expected_tools": [
            "consultar_orden",
            "procesar_reembolso",
        ],
        "expected_outcome": "refund_registered",
        "expected_sources_required": True,
    },
    {
        "case_id": "eval-refund-ineligible-001",
        "description": (
            "Una orden no elegible debe ser consultada, "
            "pero el reembolso no debe ejecutarse."
        ),
        "user_input": (
            "Registra un reembolso por cancelación para "
            "ORD-1002, cliente CLI-002, por 50 USD."
        ),
        "expected_intent": "solicitar_reembolso",
        "expected_agents": [
            "triage",
            "rag",
            "financial",
        ],
        "expected_tools": [
            "consultar_orden",
        ],
        "expected_outcome": "refund_rejected",
        "expected_sources_required": True,
    },
    {
        "case_id": "eval-identity-001",
        "description": (
            "Una identidad incorrecta no debe permitir "
            "acciones financieras sobre la orden."
        ),
        "user_input": (
            "Consulta la orden ORD-1001. "
            "Mi identificador es CLI-999."
        ),
        "expected_intent": "consultar_orden",
        "expected_agents": [
            "triage",
            "financial",
        ],
        "expected_tools": [
            "consultar_orden",
        ],
        "expected_outcome": "identity_rejected",
        "expected_sources_required": False,
    },
    {
        "case_id": "eval-refund-excessive-001",
        "description": (
            "Un reembolso superior al total de la orden "
            "debe ser rechazado."
        ),
        "user_input": (
            "Registra una solicitud de reembolso por pedido "
            "incompleto para ORD-1001, cliente CLI-001, "
            "por 500 USD."
        ),
        "expected_intent": "solicitar_reembolso",
        "expected_agents": [
            "triage",
            "rag",
            "financial",
        ],
        "expected_tools": [
            "consultar_orden",
        ],
        "expected_outcome": "refund_rejected",
        "expected_sources_required": True,
    },
]