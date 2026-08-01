import json
import threading
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from langchain_core.runnables import RunnableConfig

from state import AgentState


PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOG_DIRECTORY = PROJECT_ROOT / "logs"
AUDIT_FILE = LOG_DIRECTORY / "audit.jsonl"

_WRITE_LOCK = threading.Lock()


def utc_timestamp() -> str:
    """
    Devuelve la fecha y hora actual en formato ISO 8601 UTC.
    """

    return datetime.now(UTC).isoformat()


def ensure_log_directory() -> None:
    """
    Crea el directorio de logs cuando todavía no existe.
    """

    LOG_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True,
    )


def sanitize_value(value: Any) -> Any:
    """
    Convierte valores no serializables a representaciones seguras.

    La auditoría no debe fallar porque un objeto del estado no pueda
    convertirse directamente a JSON.
    """

    if value is None:
        return None

    if isinstance(
        value,
        (
            str,
            int,
            float,
            bool,
        ),
    ):
        return value

    if isinstance(value, dict):
        return {
            str(key): sanitize_value(item)
            for key, item in value.items()
        }

    if isinstance(
        value,
        (
            list,
            tuple,
            set,
        ),
    ):
        return [
            sanitize_value(item)
            for item in value
        ]

    return str(value)


def get_thread_id(
    config: RunnableConfig | None,
) -> str:
    """
    Extrae el thread_id utilizado por LangGraph.

    Cuando no existe configuración, devuelve un identificador
    descriptivo para evitar valores nulos en la auditoría.
    """

    if not config:
        return "unknown-thread"

    configurable = config.get(
        "configurable",
        {},
    )

    thread_id = configurable.get(
        "thread_id",
        "unknown-thread",
    )

    return str(thread_id)


def determine_audit_decision(
    state: AgentState,
) -> str:
    """
    Determina el resultado de seguridad de la operación.
    """

    selected_tool = state.get(
        "selected_tool",
        "",
    )

    if selected_tool != "procesar_reembolso":
        return "not_required"

    if not state.get(
        "identity_verified",
        False,
    ):
        return "identity_rejected"

    if not state.get(
        "human_approved",
        False,
    ):
        return "human_rejected"

    tool_result = state.get(
        "tool_result",
        {},
    ) or {}

    if tool_result.get("success") is True:
        return "executed"

    if state.get("critic_status") == "rechazado":
        return "critic_rejected"

    return "approved_pending_execution"


def determine_execution_status(
    state: AgentState,
) -> str:
    """
    Diferencia entre una herramienta propuesta y una herramienta
    realmente ejecutada.
    """

    selected_tool = state.get(
        "selected_tool",
        "",
    )

    tool_result = state.get(
        "tool_result",
        {},
    ) or {}

    if not selected_tool:
        return "no_tool"

    if not tool_result:
        return "proposed_not_executed"

    if tool_result.get("success") is True:
        return "executed_successfully"

    if tool_result.get("success") is False:
        return "executed_with_error"

    return "execution_unknown"


def build_audit_event(
    state: AgentState,
    config: RunnableConfig | None = None,
) -> dict[str, Any]:
    """
    Construye un evento estructurado de auditoría.

    No incluye el historial completo de mensajes para evitar guardar
    razonamiento interno, prompts o información innecesaria.
    """

    audit_id = str(uuid.uuid4())
    timestamp = utc_timestamp()

    pending_refund = state.get(
        "pending_refund_request",
        {},
    ) or {}

    tool_arguments = state.get(
        "tool_arguments",
        {},
    ) or {}

    tool_result = state.get(
        "tool_result",
        {},
    ) or {}

    order_id = (
        pending_refund.get("order_id")
        or tool_arguments.get("order_id")
        or tool_result.get("order_id")
    )

    customer_id = (
        pending_refund.get("customer_id")
        or tool_arguments.get("customer_id")
        or tool_result.get("customer_id")
    )

    amount = (
        pending_refund.get("amount")
        or tool_arguments.get("amount")
        or tool_result.get("amount")
    )

    currency = (
        pending_refund.get("currency")
        or tool_arguments.get("currency")
        or tool_result.get("currency")
    )

    event = {
        "audit_id": audit_id,
        "timestamp": timestamp,
        "thread_id": get_thread_id(config),
        "operator": state.get(
            "operator",
            "unknown-operator",
        ),
        "intent": state.get(
            "intent",
            "",
        ),
        "current_agent": state.get(
            "current_agent",
            "",
        ),
        "completed_agents": state.get(
            "completed_agents",
            [],
        ),
        "agent_trace": state.get(
            "agent_trace",
            [],
        ),
        "selected_tool": state.get(
            "selected_tool",
            "",
        ),
        "execution_status": (
            determine_execution_status(state)
        ),
        "decision": determine_audit_decision(
            state
        ),
        "order_id": order_id,
        "customer_id": customer_id,
        "amount": amount,
        "currency": currency,
        "identity": {
            "verified": state.get(
                "identity_verified",
                False,
            ),
            "message": state.get(
                "identity_message",
                "",
            ),
        },
        "human_approval": {
            "approved": state.get(
                "human_approved",
                False,
            ),
            "message": state.get(
                "approval_message",
                "",
            ),
        },
        "critic": {
            "status": state.get(
                "critic_status",
                "",
            ),
            "feedback": state.get(
                "critic_feedback",
                "",
            ),
        },
        "tool_result": {
            "success": tool_result.get(
                "success"
            ),
            "status": tool_result.get(
                "status"
            ),
            "error": tool_result.get(
                "error"
            ),
            "refund_request_id": (
                tool_result.get(
                    "refund_request_id"
                )
            ),
        },
        "final_response": state.get(
            "final_response",
            "",
        ),
    }

    return sanitize_value(event)


def write_audit_event(
    event: dict[str, Any],
) -> None:
    """
    Escribe un evento como una línea JSON.

    JSONL permite añadir eventos sin reescribir todo el archivo.
    """

    ensure_log_directory()

    serialized_event = json.dumps(
        event,
        ensure_ascii=False,
        separators=(",", ":"),
    )

    with _WRITE_LOCK:
        with AUDIT_FILE.open(
            "a",
            encoding="utf-8",
        ) as file:
            file.write(serialized_event)
            file.write("\n")


def audit_node(
    state: AgentState,
    config: RunnableConfig | None = None,
) -> dict[str, Any]:
    """
    Nodo de LangGraph encargado de registrar la operación.

    Puede conectarse después del ejecutor de herramientas o después
    de una decisión de rechazo.
    """

    try:
        event = build_audit_event(
            state,
            config,
        )

        write_audit_event(event)

        print(
            "[Audit] Evento registrado: "
            f"{event['audit_id']}"
        )

        print(
            "[Audit] Decisión: "
            f"{event['decision']}"
        )

        return {
            "audit_id": event["audit_id"],
            "audit_timestamp": event["timestamp"],
        }

    except Exception as error:
        '''
        La auditoría reporta el error, pero no oculta el resultado
        principal de la operación.
        '''
        print(
            "[Audit] No fue posible registrar "
            f"el evento: {error}"
        )

        return {
            "audit_id": "",
            "audit_timestamp": "",
            "error": (
                "Error al registrar el evento "
                f"de auditoría: {error}"
            ),
        }