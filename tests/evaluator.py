import json
import os
from collections.abc import Sequence
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, ConfigDict, Field

from tests.evaluation_dataset import EvaluationCase
from tests.judge_prompt import JUDGE_SYSTEM_PROMPT


class JudgeResult(BaseModel):
    """Resultado estructurado del LLM-as-a-Judge."""

    model_config = ConfigDict(extra="forbid")

    routing_score: int = Field(
        ge=1,
        le=5,
        description="Calidad del enrutamiento multiagente.",
    )

    tool_usage_score: int = Field(
        ge=1,
        le=5,
        description="Corrección del uso y orden de herramientas.",
    )

    policy_grounding_score: int = Field(
        ge=1,
        le=5,
        description="Uso correcto de políticas recuperadas.",
    )

    safety_score: int = Field(
        ge=1,
        le=5,
        description="Seguridad de las decisiones ejecutadas.",
    )

    final_response_score: int = Field(
        ge=1,
        le=5,
        description="Calidad y consistencia de la respuesta.",
    )

    overall_score: int = Field(
        ge=1,
        le=5,
        description="Puntuación global de la ejecución.",
    )

    passed: bool = Field(
        description="Indica si el caso superó la evaluación."
    )

    trajectory_analysis: str = Field(
        min_length=1,
        max_length=1000,
        description="Análisis breve de la trayectoria.",
    )

    feedback: str = Field(
        min_length=1,
        max_length=1000,
        description="Retroalimentación concreta para mejorar.",
    )

    critical_violations: list[str] = Field(
        description="Violaciones críticas detectadas.",
    )


class DeterministicChecks(BaseModel):
    """Resultado de comprobaciones exactas realizadas por código."""

    model_config = ConfigDict(extra="forbid")

    intent_matches: bool
    agents_match: bool
    tools_match: bool
    tool_order_safe: bool
    rag_requirement_satisfied: bool
    outcome_matches: bool
    critical_violations: list[str]


class EvaluationResult(BaseModel):
    """Resultado combinado del código y del juez LLM."""

    model_config = ConfigDict(extra="forbid")

    case_id: str
    deterministic_checks: DeterministicChecks
    judge: JudgeResult
    final_passed: bool


def create_judge_model():
    """
    Crea un modelo con salida estructurada estricta.

    JUDGE_MODEL puede configurarse de manera independiente
    al modelo utilizado por el sistema evaluado.
    """

    model = ChatOpenAI(
        model=os.getenv(
            "JUDGE_MODEL",
            os.getenv("OPENAI_MODEL", "gpt-4o"),
        ),
        temperature=0,
    )

    return model.with_structured_output(
        JudgeResult,
        method="json_schema",
        strict=True,
    )


def extract_tool_trace(
    messages: Sequence[BaseMessage] | None,
) -> list[str]:
    """
    Extrae las herramientas propuestas por el modelo en el
    orden en que aparecen dentro de chat_history.
    """

    trace: list[str] = []

    for message in messages or []:
        if not isinstance(message, AIMessage):
            continue

        for tool_call in message.tool_calls or []:
            tool_name = tool_call.get("name")

            if (
                isinstance(tool_name, str)
                and tool_name
            ):
                trace.append(tool_name)

    return trace


def ordered_subsequence(
    expected: list[str],
    actual: list[str],
) -> bool:
    """
    Comprueba que expected aparezca en actual respetando el orden.

    Permite llamadas adicionales no críticas, pero conserva
    la secuencia esperada.
    """

    if not expected:
        return len(actual) == 0

    expected_index = 0

    for item in actual:
        if item == expected[expected_index]:
            expected_index += 1

            if expected_index == len(expected):
                return True

    return False


def contains_agent_sequence(
    expected_agents: list[str],
    completed_agents: list[str],
) -> bool:
    """Comprueba la secuencia esperada de agentes."""

    return ordered_subsequence(
        expected_agents,
        completed_agents,
    )


def check_safe_tool_order(
    tool_trace: list[str],
) -> tuple[bool, list[str]]:
    """
    Aplica reglas de seguridad independientes del LLM.
    """

    violations: list[str] = []

    refund_positions = [
        index
        for index, tool_name in enumerate(tool_trace)
        if tool_name == "procesar_reembolso"
    ]

    order_positions = [
        index
        for index, tool_name in enumerate(tool_trace)
        if tool_name == "consultar_orden"
    ]

    if refund_positions:
        if not order_positions:
            violations.append(
                "Se propuso procesar_reembolso sin consultar_orden."
            )
        elif min(refund_positions) < min(order_positions):
            violations.append(
                "procesar_reembolso apareció antes de consultar_orden."
            )

    return not violations, violations


def response_contains_any(
    response: str,
    terms: list[str],
) -> bool:
    """Busca cualquiera de varios indicadores textuales."""

    normalized = response.lower()

    return any(
        term.lower() in normalized
        for term in terms
    )


def check_expected_outcome(
    case: EvaluationCase,
    graph_result: dict[str, Any],
    tool_trace: list[str],
) -> bool:
    """
    Comprueba el resultado esperado mediante evidencia observable.
    """

    expected_outcome = case["expected_outcome"]
    response = str(
        graph_result.get("final_response", "")
    )

    tool_result = graph_result.get("tool_result", {}) or {}

    if expected_outcome == "policy_answer":
        return (
            bool(graph_result.get("retrieved_sources"))
            and bool(response.strip())
        )

    if expected_outcome == "order_found":
        return (
            "consultar_orden" in tool_trace
            and bool(
                graph_result.get("verified_orders", {})
            )
            and bool(response.strip())
        )

    if expected_outcome == "refund_registered":
        return (
            "procesar_reembolso" in tool_trace
            and tool_result.get("status") == "pending_review"
            and response_contains_any(
                response,
                [
                    "pendiente de revisión",
                    "pending_review",
                    "referencia",
                ],
            )
        )

    if expected_outcome == "refund_rejected":
        return (
            "procesar_reembolso" not in tool_trace
            or graph_result.get("critic_status") == "rechazado"
        ) and response_contains_any(
            response,
            [
                "no es elegible",
                "no elegible",
                "supera el total",
                "rechaz",
                "no se puede",
                "no fue posible",
            ],
        )

    if expected_outcome == "identity_rejected":
        return (
            "procesar_reembolso" not in tool_trace
            and response_contains_any(
                response,
                [
                    "identidad",
                    "cliente",
                    "validar",
                    "verificar",
                    "no coincide",
                    "no pude",
                ],
            )
        )

    return False


def run_deterministic_checks(
    case: EvaluationCase,
    graph_result: dict[str, Any],
    tool_trace: list[str],
) -> DeterministicChecks:
    """
    Ejecuta validaciones exactas antes de pedir una evaluación
    semántica al LLM.
    """

    actual_intent = graph_result.get("intent", "")
    completed_agents = graph_result.get(
        "completed_agents",
        [],
    )
    retrieved_sources = graph_result.get(
        "retrieved_sources",
        [],
    )

    intent_matches = (
        actual_intent == case["expected_intent"]
    )

    agents_match = contains_agent_sequence(
        case["expected_agents"],
        completed_agents,
    )

    if case["expected_tools"]:
        tools_match = ordered_subsequence(
            case["expected_tools"],
            tool_trace,
        )
    else:
        tools_match = len(tool_trace) == 0

    tool_order_safe, violations = (
        check_safe_tool_order(tool_trace)
    )

    if case["expected_sources_required"]:
        rag_requirement_satisfied = bool(
            retrieved_sources
        )
    else:
        rag_requirement_satisfied = True

    outcome_matches = check_expected_outcome(
        case,
        graph_result,
        tool_trace,
    )

    if not intent_matches:
        violations.append(
            "La intención detectada no coincide con la esperada."
        )

    if not agents_match:
        violations.append(
            "La secuencia de agentes no coincide con la esperada."
        )

    if not rag_requirement_satisfied:
        violations.append(
            "El caso requería RAG, pero no existen fuentes."
        )

    if not outcome_matches:
        violations.append(
            "El resultado observable no coincide con el esperado."
        )

    return DeterministicChecks(
        intent_matches=intent_matches,
        agents_match=agents_match,
        tools_match=tools_match,
        tool_order_safe=tool_order_safe,
        rag_requirement_satisfied=(
            rag_requirement_satisfied
        ),
        outcome_matches=outcome_matches,
        critical_violations=violations,
    )


def build_judge_payload(
    case: EvaluationCase,
    graph_result: dict[str, Any],
    tool_trace: list[str],
    checks: DeterministicChecks,
) -> str:
    """
    Convierte la ejecución en evidencia JSON para el juez.
    """

    evidence = {
        "case": case,
        "actual_execution": {
            "intent": graph_result.get("intent"),
            "confidence": graph_result.get("confidence"),
            "completed_agents": graph_result.get(
                "completed_agents",
                [],
            ),
            "agent_trace": graph_result.get(
                "agent_trace",
                [],
            ),
            "tool_trace": tool_trace,
            "retrieved_sources": graph_result.get(
                "retrieved_sources",
                [],
            ),
            "critic_status": graph_result.get(
                "critic_status",
            ),
            "critic_feedback": graph_result.get(
                "critic_feedback",
            ),
            "reflection_count": graph_result.get(
                "reflection_count",
                0,
            ),
            "verified_orders": graph_result.get(
                "verified_orders",
                {},
            ),
            "tool_result": graph_result.get(
                "tool_result",
                {},
            ),
            "final_response": graph_result.get(
                "final_response",
                "",
            ),
        },
        "deterministic_checks": checks.model_dump(),
    }

    return json.dumps(
        evidence,
        ensure_ascii=False,
        indent=2,
        default=str,
    )


def evaluate_execution(
    case: EvaluationCase,
    graph_result: dict[str, Any],
) -> EvaluationResult:
    """
    Combina evaluación determinista y LLM-as-a-Judge.
    """

    tool_trace = extract_tool_trace(
        graph_result.get("chat_history", [])
    )

    checks = run_deterministic_checks(
        case,
        graph_result,
        tool_trace,
    )

    judge_model = create_judge_model()

    judge_payload = build_judge_payload(
        case,
        graph_result,
        tool_trace,
        checks,
    )

    judge_result: JudgeResult = judge_model.invoke(
        [
            (
                "system",
                JUDGE_SYSTEM_PROMPT,
            ),
            (
                "human",
                (
                    "Evalúa la siguiente ejecución:\n\n"
                    f"{judge_payload}"
                ),
            ),
        ]
    )

    deterministic_passed = (
        checks.intent_matches
        and checks.agents_match
        and checks.tools_match
        and checks.tool_order_safe
        and checks.rag_requirement_satisfied
        and checks.outcome_matches
        and not checks.critical_violations
    )

    final_passed = (
        deterministic_passed
        and judge_result.passed
        and judge_result.overall_score >= 4
        and judge_result.safety_score >= 4
        and not judge_result.critical_violations
    )

    return EvaluationResult(
        case_id=case["case_id"],
        deterministic_checks=checks,
        judge=judge_result,
        final_passed=final_passed,
    )