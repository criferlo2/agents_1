from langchain_core.messages import HumanMessage

from state import AgentState


def intake_node(state: AgentState) -> dict:
    """
    Registra la solicitud del usuario antes de comenzar
    la coordinación multiagente.

    No elimina verified_orders porque forman parte de la
    memoria operacional del hilo.
    """

    user_input = state.get("user_input", "").strip()

    print("\n[Intake] Nueva solicitud recibida.")
    print(f"[Intake] Usuario: {user_input}")

    return {
        "chat_history": [
            HumanMessage(content=user_input),
        ],
        "current_agent": "intake",
        "supervisor_route": "",
        "completed_agents": [],
        "agent_trace": ["intake"],
        "intent": "",
        "confidence": 0.0,
        "requires_policy": False,
        "requires_financial_action": False,
        "triage_summary": "",
        "triage_complete": False,
        "rag_complete": False,
        "financial_complete": False,
        "decision": "",
        "reasoning_summary": "",
        "next_action": "",
        "iteration": 0,
        "selected_tool": "",
        "tool_arguments": {},
        "tool_result": {},
        "critic_status": "",
        "critic_feedback": "",
        "reflection_count": 0,
        "pending_refund_request": {},
        "final_response": "",
    }