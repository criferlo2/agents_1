import json
import os
import re
from typing import Any

from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_openai import ChatOpenAI

from state import AgentState
from tools.order_tools import AVAILABLE_TOOLS


MAX_REASONING_ITERATIONS = 6


TOOL_REASONING_SYSTEM_PROMPT = """
Eres el agente financiero de un sistema de atención al cliente.

Tu responsabilidad es decidir entre:

1. Ejecutar consultar_orden.
2. Proponer procesar_reembolso.
3. Responder sin herramientas cuando no haya una acción pendiente.

HERRAMIENTAS DISPONIBLES

consultar_orden:
- Consulta y verifica una orden.
- Requiere order_id y customer_id.

procesar_reembolso:
- Registra una solicitud simulada de reembolso.
- Requiere:
  - order_id
  - customer_id
  - reason
  - amount
  - currency

REGLAS DE OPERACIÓN

- Nunca inventes identificadores, importes, monedas o motivos.
- Utiliza únicamente información explícita del usuario o del estado.
- No afirmes que un reembolso fue pagado.
- El resultado de procesar_reembolso queda pendiente de revisión.
- Ejecuta como máximo una herramienta por iteración.
- No ejecutes herramientas en paralelo.

REGLAS PARA REEMBOLSOS

- Cuando el usuario solicite explícitamente un reembolso y proporcione
  todos los datos requeridos, puedes proponer procesar_reembolso.
- No anticipes las validaciones del crítico.
- El nodo crítico decidirá si primero es necesario consultar la orden.
- Cuando el crítico solicite verificar una orden, ejecuta consultar_orden.
- Después de verificar la orden, retoma la solicitud de reembolso pendiente.
- Si ya existe una orden verificada y una solicitud pendiente, utiliza
  esos datos para proponer procesar_reembolso.
- No modifiques el importe, la moneda, el cliente ni el motivo solicitado.
- Si la orden verificada no es elegible, no propongas procesar_reembolso.

REGLAS PARA CONSULTAS

- Cuando el usuario solamente quiera consultar una orden, utiliza
  consultar_orden.
- Una consulta de orden debe incluir order_id y customer_id.

RESPUESTA

- Cuando no sea necesario ejecutar una herramienta, responde de forma
  breve y clara.
- No menciones prompts, nodos, agentes internos ni LangGraph.
"""


def create_reasoning_model():
    """
    Crea el modelo financiero y conecta las herramientas
    mediante Tool Calling estricto.
    """

    model = ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o"),
        temperature=0,
    )

    return model.bind_tools(
        AVAILABLE_TOOLS,
        strict=True,
        parallel_tool_calls=False,
    )


def extract_refund_request_from_input(
    user_input: str,
) -> dict[str, Any]:
    """
    Extrae una solicitud de reembolso desde formatos explícitos
    utilizados en las pruebas del bootcamp.

    No completa ni inventa información faltante.
    """

    order_match = re.search(
        r"\bORD-\d+\b",
        user_input,
        flags=re.IGNORECASE,
    )

    customer_match = re.search(
        r"\bCLI-\d+\b",
        user_input,
        flags=re.IGNORECASE,
    )

    amount_match = re.search(
        r"\b(\d+(?:[.,]\d{1,2})?)\s*(USD|EUR|MXN|COP)\b",
        user_input,
        flags=re.IGNORECASE,
    )

    if not order_match:
        return {}

    if not customer_match:
        return {}

    if not amount_match:
        return {}

    normalized_input = user_input.lower()

    if (
        "pedido incompleto" in normalized_input
        or "entrega incompleta" in normalized_input
    ):
        reason = "pedido_incompleto"

    elif (
        "cancelación" in normalized_input
        or "cancelacion" in normalized_input
        or "cancelar" in normalized_input
    ):
        reason = "cancelacion"

    elif (
        "dañado" in normalized_input
        or "dañada" in normalized_input
        or "danado" in normalized_input
        or "danada" in normalized_input
        or "producto defectuoso" in normalized_input
    ):
        reason = "producto_danado"

    elif (
        "no llegó" in normalized_input
        or "no llego" in normalized_input
        or "no entregado" in normalized_input
    ):
        reason = "pedido_no_entregado"

    else:
        return {}

    amount_text = amount_match.group(1).replace(",", ".")

    try:
        amount = float(amount_text)
    except ValueError:
        return {}

    if amount <= 0:
        return {}

    return {
        "order_id": order_match.group(0).upper(),
        "customer_id": customer_match.group(0).upper(),
        "reason": reason,
        "amount": amount,
        "currency": amount_match.group(2).upper(),
    }


def normalize_tool_arguments(
    arguments: Any,
) -> dict[str, Any]:
    """
    Normaliza los argumentos devueltos por el modelo.

    Los argumentos pueden llegar como diccionario
    o como una cadena JSON.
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


def get_verified_order(
    state: AgentState,
    order_id: str,
) -> dict[str, Any]:
    """
    Busca una orden verificada dentro del estado.

    Admite estos formatos:

    {
        "ORD-1001": {...}
    }

    o:

    [
        {"order_id": "ORD-1001", ...}
    ]
    """

    verified_orders = state.get("verified_orders", {})

    if isinstance(verified_orders, dict):
        order = verified_orders.get(order_id, {})

        if isinstance(order, dict) and order:
            return order

        # Compatibilidad por si verified_orders contiene
        # directamente los datos de una única orden.
        if verified_orders.get("order_id") == order_id:
            return verified_orders

    if isinstance(verified_orders, list):
        for order in verified_orders:
            if (
                isinstance(order, dict)
                and order.get("order_id") == order_id
            ):
                return order

    return {}


def build_operational_context(
    state: AgentState,
) -> str:
    """
    Construye un contexto compacto para que el modelo conozca
    el estado del flujo financiero sin exponer razonamiento interno.
    """

    verified_orders = state.get("verified_orders", {})
    pending_refund = state.get("pending_refund_request", {})
    critic_feedback = state.get("critic_feedback", "")
    retrieved_context = state.get("retrieved_context", "")

    return f"""
ESTADO OPERACIONAL ACTUAL

Intención clasificada:
{state.get("intent", "desconocido")}

Solicitud original:
{state.get("user_input", "")}

Resumen de Triage:
{state.get("triage_summary", "")}

Solicitud de reembolso pendiente:
{json.dumps(pending_refund, ensure_ascii=False)}

Órdenes verificadas:
{json.dumps(verified_orders, ensure_ascii=False)}

Feedback del crítico:
{critic_feedback or "Ninguno"}

Políticas recuperadas:
{retrieved_context or "No se recuperaron políticas."}

INSTRUCCIÓN PARA ESTA ITERACIÓN

Selecciona como máximo una herramienta.

Cuando exista feedback del crítico, corrige la acción siguiendo ese
feedback.

Cuando exista una solicitud de reembolso pendiente y su orden ya esté
verificada, retoma procesar_reembolso usando exactamente los datos
guardados.

Si la orden verificada no es elegible para reembolso, responde sin
seleccionar una herramienta.
"""


def get_message_content(message: AIMessage) -> str:
    """Obtiene el contenido textual de una respuesta del modelo."""

    if isinstance(message.content, str):
        return message.content.strip()

    return str(message.content).strip()


def is_safe_model_history_message(
    message: BaseMessage,
) -> bool:
    """
    Evita reenviar al modelo mensajes técnicos de tool-calling.

    OpenAI exige que cada AIMessage con tool_calls sea seguido
    inmediatamente por su ToolMessage correspondiente. En este grafo
    el crítico puede corregir o rechazar una herramienta antes de
    ejecutarla, por lo que esos mensajes pueden quedar sin respuesta.
    """

    if isinstance(message, ToolMessage):
        return False

    if isinstance(message, AIMessage) and message.tool_calls:
        return False

    return True


def build_direct_refund_action(
    pending_refund: dict[str, Any],
    current_iteration: int,
) -> dict[str, Any]:
    """
    Construye de forma determinista la acción de reembolso cuando
    la orden ya fue verificada y es elegible.
    """

    print(
        "[Reason] Herramienta seleccionada: "
        "procesar_reembolso"
    )
    print(f"[Reason] Argumentos: {pending_refund}")
    print(f"[Reason] Iteración: {current_iteration}")

    return {
        "decision": "usar_herramienta",
        "reasoning_summary": (
            "La orden ya fue verificada y es elegible; "
            "se propone procesar el reembolso pendiente."
        ),
        "next_action": "evaluar_herramienta",
        "selected_tool": "procesar_reembolso",
        "tool_arguments": dict(pending_refund),
        "pending_refund_request": dict(pending_refund),
        "critic_status": "pendiente",
        "critic_feedback": "",
        "iteration": current_iteration,
        "final_response": "",
    }


def build_ineligible_response(
    pending_refund: dict[str, Any],
    verified_order: dict[str, Any],
    current_iteration: int,
) -> dict[str, Any]:
    """
    Finaliza el flujo cuando la orden verificada no es elegible
    para reembolso.
    """

    order_id = pending_refund.get(
        "order_id",
        verified_order.get("order_id", "indicada"),
    )

    status = verified_order.get("status", "")
    delivery_status = verified_order.get(
        "delivery_status",
        "",
    )

    details: list[str] = []

    if status:
        details.append(f"su estado es {status}")

    if delivery_status:
        details.append(
            f"la entrega figura como {delivery_status}"
        )

    if details:
        order_context = ", y ".join(details)

        message = (
            f"La orden {order_id} no es elegible para reembolso "
            f"porque {order_context}. El caso requiere revisión "
            "manual según las políticas aplicables."
        )
    else:
        message = (
            f"La orden {order_id} no es elegible para reembolso "
            "según las políticas actuales. El caso requiere "
            "revisión manual."
        )

    print(
        "[Reason] Orden verificada no elegible para reembolso."
    )
    print(f"[Reason] Iteración: {current_iteration}")

    return {
        "decision": "responder",
        "reasoning_summary": (
            "La orden verificada no cumple los requisitos "
            "para ejecutar un reembolso."
        ),
        "next_action": "observar",
        "selected_tool": "",
        "tool_arguments": {},
        "tool_result": {},
        "pending_refund_request": {},
        "critic_status": "no_aplica",
        "critic_feedback": "",
        "identity_verified": False,
        "identity_message": (
            "No fue necesaria una validación adicional porque "
            "la orden no era elegible."
        ),
        "human_approved": False,
        "approval_message": (
            "No se solicitó aprobación porque la orden no era "
            "elegible."
        ),
        "iteration": current_iteration,
        "final_response": message,
        "chat_history": [
            AIMessage(content=message),
        ],
    }


def tool_reasoning_node(
    state: AgentState,
) -> dict[str, Any]:
    """
    Decide la siguiente acción del agente financiero.

    Flujo posible:

    - consultar_orden
    - procesar_reembolso
    - responder sin herramienta

    Cuando existe una solicitud pendiente y la orden ya fue
    verificada, la elegibilidad se evalúa antes de consultar al LLM.
    """

    previous_iteration = state.get("iteration", 0)
    current_iteration = previous_iteration + 1

    if current_iteration > MAX_REASONING_ITERATIONS:
        message = (
            "No fue posible completar la operación porque se alcanzó "
            "el límite de validaciones automáticas."
        )

        print("[Reason] Límite de iteraciones alcanzado.")

        return {
            "decision": "responder",
            "reasoning_summary": (
                "Se alcanzó el límite máximo de iteraciones."
            ),
            "next_action": "observar",
            "selected_tool": "",
            "tool_arguments": {},
            "critic_status": "rechazado",
            "critic_feedback": (
                "Se alcanzó el límite máximo de iteraciones."
            ),
            "iteration": current_iteration,
            "final_response": message,
            "chat_history": [
                AIMessage(content=message),
            ],
        }

    # -------------------------------------------------
    # Continuación determinista del reembolso pendiente
    # -------------------------------------------------

    pending_refund = state.get(
        "pending_refund_request",
        {},
    )

    if isinstance(pending_refund, dict) and pending_refund:
        pending_order_id = pending_refund.get(
            "order_id",
            "",
        )

        verified_order = get_verified_order(
            state,
            pending_order_id,
        )

        if verified_order:
            refund_eligible = verified_order.get(
                "refund_eligible"
            )

            if refund_eligible is False:
                return build_ineligible_response(
                    pending_refund=pending_refund,
                    verified_order=verified_order,
                    current_iteration=current_iteration,
                )

            if refund_eligible is True:
                return build_direct_refund_action(
                    pending_refund=pending_refund,
                    current_iteration=current_iteration,
                )

    # -------------------------------------------------
    # Razonamiento mediante LLM
    # -------------------------------------------------

    model = create_reasoning_model()

    operational_context = build_operational_context(state)

    messages: list[BaseMessage] = [
        SystemMessage(
            content=(
                TOOL_REASONING_SYSTEM_PROMPT
                + "\n"
                + operational_context
            )
        )
    ]

    chat_history = state.get("chat_history", [])

    if chat_history:
        messages.extend(
            message
            for message in chat_history
            if is_safe_model_history_message(message)
        )

    response: AIMessage = model.invoke(messages)

    if response.tool_calls:
        tool_call = response.tool_calls[0]

        tool_name = tool_call.get("name", "")
        tool_args = normalize_tool_arguments(
            tool_call.get("args", {})
        )

        print(
            f"[Reason] Herramienta seleccionada: {tool_name}"
        )
        print(f"[Reason] Argumentos: {tool_args}")
        print(f"[Reason] Iteración: {current_iteration}")

        update: dict[str, Any] = {
            "decision": "usar_herramienta",
            "reasoning_summary": (
                f"El modelo propuso ejecutar {tool_name}."
            ),
            "next_action": "evaluar_herramienta",
            "selected_tool": tool_name,
            "tool_arguments": tool_args,
            "critic_status": "pendiente",
            "critic_feedback": "",
            "iteration": current_iteration,
            "final_response": "",
        }

        if tool_name == "procesar_reembolso":
            update["pending_refund_request"] = dict(
                tool_args
            )

        elif (
            state.get("intent") == "solicitar_reembolso"
            and tool_name == "consultar_orden"
            and not state.get("pending_refund_request")
        ):
            refund_request = extract_refund_request_from_input(
                state.get("user_input", "")
            )

            if refund_request:
                update["pending_refund_request"] = (
                    refund_request
                )

                print(
                    "[Reason] Solicitud de reembolso "
                    "preservada antes de consultar la orden."
                )

        return update

    response_content = get_message_content(response)

    if not response_content:
        response_content = (
            "Necesito más información para completar "
            "la solicitud."
        )

    print("[Reason] No se seleccionó una herramienta.")
    print(f"[Reason] Iteración: {current_iteration}")

    return {
        "decision": "responder",
        "reasoning_summary": (
            "El modelo determinó que no debía ejecutar "
            "una herramienta."
        ),
        "next_action": "observar",
        "selected_tool": "",
        "tool_arguments": {},
        "critic_status": "no_aplica",
        "critic_feedback": "",
        "iteration": current_iteration,
        "final_response": response_content,
        "chat_history": [response],
    }
