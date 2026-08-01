import json
from typing import Any
from uuid import uuid4

from langchain_core.messages import AIMessage, ToolMessage

from state import AgentState
from tools.order_tools import TOOLS_BY_NAME


def find_matching_tool_call_id(
    state: AgentState,
    expected_tool_name: str,
) -> str:
    """
    Busca el identificador de la llamada más reciente que coincida
    con la herramienta actualmente seleccionada.

    Cuando la acción fue creada de forma determinista y no existe un
    AIMessage asociado, genera un identificador válido.
    """

    for message in reversed(
        state.get("chat_history", [])
    ):
        if not isinstance(message, AIMessage):
            continue

        for tool_call in reversed(message.tool_calls or []):
            if tool_call.get("name") == expected_tool_name:
                tool_call_id = tool_call.get("id")

                if tool_call_id:
                    return str(tool_call_id)

    return f"call_{uuid4().hex}"


def normalize_tool_arguments(
    arguments: Any,
) -> dict[str, Any]:
    """
    Garantiza que los argumentos de la herramienta sean un diccionario.
    """

    if isinstance(arguments, dict):
        return arguments

    if isinstance(arguments, str):
        try:
            parsed = json.loads(arguments)

            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            return {}

    return {}


def tool_executor_node(
    state: AgentState,
) -> dict[str, Any]:
    """
    Ejecuta la herramienta indicada explícitamente en el estado.

    La fuente de verdad es:

    - state["selected_tool"]
    - state["tool_arguments"]

    El historial se utiliza únicamente para recuperar el tool_call_id.
    """

    if state.get("critic_status") != "aprobado":
        result = {
            "success": False,
            "error": "critic_not_approved",
            "message": (
                "La herramienta no fue aprobada por el nodo crítico."
            ),
        }

        print("[Tool] Ejecución bloqueada por el crítico.")

        return {
            "tool_result": result,
            "next_action": "observar",
        }

    tool_name = str(
        state.get("selected_tool", "")
    ).strip()

    tool_arguments = normalize_tool_arguments(
        state.get("tool_arguments", {})
    )

    if not tool_name:
        result = {
            "success": False,
            "error": "missing_selected_tool",
            "message": (
                "No existe una herramienta seleccionada en el estado."
            ),
        }

        print("[Tool] No existe una herramienta seleccionada.")

        return {
            "tool_result": result,
            "next_action": "observar",
        }

    if not tool_arguments:
        result = {
            "success": False,
            "error": "missing_tool_arguments",
            "message": (
                f"No existen argumentos válidos para {tool_name}."
            ),
        }

        print(
            f"[Tool] No existen argumentos válidos para {tool_name}."
        )

        return {
            "tool_result": result,
            "next_action": "observar",
        }

    tool = TOOLS_BY_NAME.get(tool_name)

    if tool is None:
        result = {
            "success": False,
            "error": "unknown_tool",
            "message": (
                f"La herramienta {tool_name} no está permitida."
            ),
        }

    else:
        try:
            result = tool.invoke(tool_arguments)

            if not isinstance(result, dict):
                result = {
                    "success": True,
                    "value": result,
                }

        except Exception as error:
            result = {
                "success": False,
                "error": "tool_execution_error",
                "message": str(error),
            }

    print(f"[Tool] Ejecutada: {tool_name}")
    print(f"[Tool] Resultado: {result}")

    tool_call_id = find_matching_tool_call_id(
        state=state,
        expected_tool_name=tool_name,
    )

    tool_message = ToolMessage(
        content=json.dumps(
            result,
            ensure_ascii=False,
            default=str,
        ),
        tool_call_id=tool_call_id,
        name=tool_name,
    )

    update: dict[str, Any] = {
        "selected_tool": tool_name,
        "tool_arguments": tool_arguments,
        "tool_result": result,
        "next_action": "observar",
        "chat_history": [tool_message],
    }

    # Guardamos una orden solamente cuando la consulta fue exitosa.
    if (
        tool_name == "consultar_orden"
        and result.get("success") is True
    ):
        order_id = str(
            result.get("order_id", "")
        ).strip().upper()

        if order_id:
            existing_verified_orders = state.get(
                "verified_orders",
                {},
            )

            if not isinstance(
                existing_verified_orders,
                dict,
            ):
                existing_verified_orders = {}

            update["verified_orders"] = {
                **existing_verified_orders,
                order_id: result,
            }

        if state.get("pending_refund_request"):
            update["next_action"] = "retomar_reembolso"

            print(
                "[Tool] Orden verificada. "
                "Se retomará el reembolso pendiente."
            )

    # Si la consulta falla por identidad, detenemos el flujo.
    if (
        tool_name == "consultar_orden"
        and result.get("success") is False
        and result.get("error") == "identity_mismatch"
    ):
        update.update(
            {
                "next_action": "observar",
                "pending_refund_request": {},
                "identity_verified": False,
                "human_approved": False,
            }
        )

    # El reembolso terminó; eliminamos la solicitud pendiente.
    if tool_name == "procesar_reembolso":
        update["pending_refund_request"] = {}

    return update