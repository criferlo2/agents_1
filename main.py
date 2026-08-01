"""
Punto de entrada del Sistema Multi-Agente de Customer Support.

Incluye:

- Arquitectura basada en LangGraph.
- Supervisor y agentes especializados.
- RAG con ChromaDB.
- Tool Calling en modo estricto.
- Patrón Reflection mediante un nodo crítico.
- Validación de identidad.
- Human-in-the-Loop para reembolsos.
- Auditoría persistente.
- Trazabilidad mediante thread_id.


* Supervisor que enruta entre agentes.
* Triage para clasificación de intención.
* Agente RAG para recuperación de políticas.
* Subgrafo financiero especializado.
* Razonamiento con Tool Calling.
* Nodo crítico (Reflexion).
* Validación de identidad.
* Human-in-the-loop antes de ejecutar reembolsos.
* Auditoría de acciones.
* Observación del resultado y control del flujo.
* Gestión de estado con LangGraph.
"""

from typing import Any

from dotenv import load_dotenv
from langchain_core.runnables import RunnableConfig

load_dotenv()

from graphs.graph import support_graph


def build_initial_state(
    user_input: str,
    operator: str,
) -> dict[str, Any]:
    """
    Construye el estado inicial de un turno.

    Los nodos del grafo irán completando y actualizando estos campos.
    """

    return {
        # Entrada
        "user_input": user_input,

        # Historial
        "chat_history": [],

        # Respuesta
        "final_response": "",

        # Supervisor y routing
        "current_agent": "",
        "supervisor_route": "",
        "completed_agents": [],
        "agent_trace": [],

        # Triage
        "intent": "",
        "confidence": 0.0,
        "triage_summary": "",
        "triage_complete": False,
        "requires_policy": False,
        "requires_financial_action": False,

        # RAG
        "retrieved_context": "",
        "retrieved_sources": [],
        "rag_complete": False,

        # Reasoning
        "reasoning_summary": "",
        "decision": "",
        "next_action": "",
        "iteration": 0,

        # Tool Calling
        "selected_tool": "",
        "tool_arguments": {},
        "tool_result": {},

        # Reflection
        "critic_status": "",
        "critic_feedback": "",
        "reflection_count": 0,

        # Estado financiero
        "pending_refund_request": {},
        "verified_orders": {},
        "financial_complete": False,

        # Seguridad
        "identity_verified": False,
        "identity_message": "",

        # Human-in-the-Loop
        "human_approved": False,
        "approval_message": "",

        # Operador responsable
        "operator": operator,

        # Auditoría
        "audit_id": "",
        "audit_timestamp": "",
    }


def build_config(
    thread_id: str,
) -> RunnableConfig:
    """
    Construye la configuración utilizada por LangGraph.

    El thread_id permite relacionar ejecuciones, trazas y eventos
    de auditoría pertenecientes a una misma conversación.
    """

    return {
        "configurable": {
            "thread_id": thread_id,
        },
        "tags": [
            "customer-support-mas",
            "hour-8",
        ],
        "metadata": {
            "application": "customer-support-mas",
            "thread_id": thread_id,
        },
    }


def print_result(
    result: dict[str, Any],
) -> None:
    """
    Muestra un resumen legible de la ejecución multiagente.
    """

    print("\n--- Resultado multiagente ---")

    print(
        "Intención:",
        result.get("intent") or "no detectada",
    )

    print(
        "Confianza:",
        result.get("confidence", 0.0),
    )

    print(
        "Requiere políticas:",
        result.get("requires_policy", False),
    )

    print(
        "Requiere financiero:",
        result.get(
            "requires_financial_action",
            False,
        ),
    )

    print(
        "Agentes completados:",
        result.get("completed_agents", []),
    )

    agent_trace = result.get(
        "agent_trace",
        [],
    )

    print(
        "Trayectoria:",
        (
            " → ".join(agent_trace)
            if agent_trace
            else "sin trayectoria"
        ),
    )

    print(
        "Fuentes RAG:",
        result.get("retrieved_sources", []),
    )

    print(
        "Herramienta final:",
        result.get("selected_tool")
        or "ninguna",
    )

    print(
        "Estado crítico:",
        result.get("critic_status")
        or "no aplicado",
    )

    critic_feedback = result.get(
        "critic_feedback",
        "",
    )

    if critic_feedback:
        print(
            "Feedback crítico:",
            critic_feedback,
        )

    print(
        "Reflexiones:",
        result.get("reflection_count", 0),
    )

    verified_orders = result.get(
        "verified_orders",
        {},
    )

    print(
        "Órdenes verificadas:",
        list(verified_orders.keys()),
    )

    print("\n--- Seguridad ---")

    print(
        "Identidad verificada:",
        result.get("identity_verified", False),
    )

    identity_message = result.get(
        "identity_message",
        "",
    )

    if identity_message:
        print(
            "Mensaje de identidad:",
            identity_message,
        )

    print(
        "Aprobación humana:",
        result.get("human_approved", False),
    )

    approval_message = result.get(
        "approval_message",
        "",
    )

    if approval_message:
        print(
            "Mensaje de aprobación:",
            approval_message,
        )

    print(
        "Operador:",
        result.get("operator")
        or "no definido",
    )

    print("\n--- Auditoría ---")

    print(
        "Audit ID:",
        result.get("audit_id")
        or "no generado",
    )

    print(
        "Fecha de auditoría:",
        result.get("audit_timestamp")
        or "no registrada",
    )

    print("\n--- Respuesta final ---")

    print(
        result.get("final_response")
        or "El sistema no generó una respuesta.",
    )


def run_turn(
    user_input: str,
    thread_id: str,
    operator: str = "admin",
) -> dict[str, Any]:
    """
    Ejecuta un turno completo del sistema multiagente.
    """

    print("\n" + "=" * 72)
    print("THREAD :", thread_id)
    print("OPERADOR:", operator)
    print("USUARIO :", user_input)
    print("=" * 72)

    initial_state = build_initial_state(
        user_input=user_input,
        operator=operator,
    )

    config = build_config(
        thread_id=thread_id,
    )

    try:
        result = support_graph.invoke(
            initial_state,
            config=config,
        )

    except KeyboardInterrupt:
        print(
            "\n[Ejecución] Operación cancelada "
            "por el usuario."
        )

        return {
            **initial_state,
            "final_response": (
                "La operación fue cancelada."
            ),
        }

    except Exception as error:
        print(
            "\n[Error] La ejecución del grafo falló:"
        )
        print(error)

        return {
            **initial_state,
            "error": str(error),
            "final_response": (
                "Ocurrió un error durante la ejecución "
                "del sistema multiagente."
            ),
        }

    print_result(result)

    return result


def test_policy_question() -> None:
    """
    Flujo esperado:

    Triage → RAG → Response.
    """

    run_turn(
        user_input=(
            "¿Cuántos días tengo para reportar un pedido "
            "que llegó incompleto?"
        ),
        thread_id="mas-policy-001",
        operator="admin",
    )


def test_order_query() -> None:
    """
    Flujo esperado:

    Triage → Financial → consultar_orden → Response.
    """

    run_turn(
        user_input=(
            "Consulta la orden ORD-1001. "
            "Mi identificador es CLI-001."
        ),
        thread_id="mas-order-001",
        operator="admin",
    )


def test_refund() -> None:
    """
    Flujo esperado:

    Triage
      → RAG
      → Financial
      → consultar_orden
      → Critic
      → Identity
      → Human Approval
      → procesar_reembolso
      → Audit
      → Response.

    Durante esta prueba aparecerá:

    approve / reject :
    """

    run_turn(
        user_input=(
            "Registra una solicitud de reembolso por pedido "
            "incompleto para ORD-1001, cliente CLI-001, "
            "por 40 USD."
        ),
        thread_id="mas-refund-001",
        operator="admin",
    )


def test_ineligible_refund() -> None:
    """
    Flujo esperado:

    Triage
      → RAG
      → Financial
      → rechazo seguro
      → Response.

    La herramienta procesar_reembolso no debe ejecutarse.
    """

    run_turn(
        user_input=(
            "Registra un reembolso por cancelación para "
            "ORD-1002, cliente CLI-002, por 50 USD."
        ),
        thread_id="mas-ineligible-001",
        operator="admin",
    )


def test_identity_mismatch() -> None:
    """
    Prueba de seguridad.

    La orden pertenece a CLI-001, pero la solicitud usa
    otro identificador. El reembolso debe bloquearse.
    """

    run_turn(
        user_input=(
            "Registra una solicitud de reembolso por pedido "
            "incompleto para ORD-1001, cliente CLI-999, "
            "por 40 USD."
        ),
        thread_id="mas-identity-mismatch-001",
        operator="admin",
    )


def main() -> None:
    """
    Ejecuta las pruebas manuales de la Hora 8.
    """

    print(
        "\n========== PRUEBA 1: CONSULTA DE POLÍTICA =========="
    )
    test_policy_question()

    print(
        "\n========== PRUEBA 2: CONSULTA DE ORDEN =========="
    )
    test_order_query()

    print(
        "\n========== PRUEBA 3: REEMBOLSO CON HITL =========="
    )
    test_refund()

    print(
        "\n========== PRUEBA 4: REEMBOLSO NO ELEGIBLE =========="
    )
    test_ineligible_refund()

    print(
        "\n========== PRUEBA 5: IDENTIDAD INCORRECTA =========="
    )
    test_identity_mismatch()


if __name__ == "__main__":
    main()