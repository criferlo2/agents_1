from typing import Any, Literal

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

from agents.intake import intake_node
from agents.rag_agent import rag_agent_node
from agents.response_agent import response_agent_node
from agents.supervisor_agent import supervisor_agent_node
from agents.triage import triage_agent_node
from graphs.financial_graph import financial_graph
from state import AgentState


def route_supervisor(
    state: AgentState,
) -> Literal["triage", "rag", "financial", "response"]:

    route = state.get("supervisor_route", "response")

    if route == "triage":
        return "triage"

    if route == "rag":
        return "rag"

    if route == "financial":
        return "financial"

    return "response"


def financial_agent_node(
    state: AgentState,
) -> dict[str, Any]:
    """
    Wrapper del subgrafo financiero.
    """

    financial_state = dict(state)

    financial_state["iteration"] = 0
    financial_state["reflection_count"] = 0

    result = financial_graph.invoke(financial_state)

    completed = list(
        result.get(
            "completed_agents",
            state.get("completed_agents", []),
        )
    )

    if "financial" not in completed:
        completed.append("financial")

    trace = list(
        result.get(
            "agent_trace",
            state.get("agent_trace", []),
        )
    )

    trace.append("financial")

    return {
        **result,
        "financial_complete": True,
        "completed_agents": completed,
        "agent_trace": trace,
        "current_agent": "financial",
    }


builder = StateGraph(AgentState)

builder.add_node("intake", intake_node)
builder.add_node("supervisor", supervisor_agent_node)

builder.add_node("triage", triage_agent_node)
builder.add_node("rag", rag_agent_node)

builder.add_node(
    "financial",
    financial_agent_node,
)

builder.add_node("response", response_agent_node)

builder.add_edge(START, "intake")
builder.add_edge("intake", "supervisor")

builder.add_conditional_edges(
    "supervisor",
    route_supervisor,
    {
        "triage": "triage",
        "rag": "rag",
        "financial": "financial",
        "response": "response",
    },
)

builder.add_edge("triage", "supervisor")
builder.add_edge("rag", "supervisor")
builder.add_edge("financial", "supervisor")

builder.add_edge("response", END)

checkpointer = InMemorySaver()

support_graph = builder.compile(
    checkpointer=checkpointer,
)