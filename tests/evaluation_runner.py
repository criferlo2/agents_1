import json
import statistics
import sys
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

load_dotenv()

# Permite ejecutar:
# python3 tests/evaluation_runner.py
PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from graphs.graph import support_graph
from tests.evaluation_dataset import (
    EVALUATION_CASES,
    EvaluationCase,
)
from tests.evaluator import (
    EvaluationResult,
    evaluate_execution,
    extract_tool_trace,
)


REPORT_DIRECTORY = PROJECT_ROOT / "evaluation_reports"
REPORT_FILE = REPORT_DIRECTORY / "hour_7_report.json"


def execute_case(
    case: EvaluationCase,
) -> dict[str, Any]:
    """Ejecuta un caso contra el sistema multiagente."""

    config = {
        "configurable": {
            "thread_id": case["case_id"],
        }
    }

    return support_graph.invoke(
        {
            "user_input": case["user_input"],
        },
        config=config,
    )


def print_score(
    label: str,
    score: int,
) -> None:
    """Imprime una métrica alineada."""

    print(f"{label:.<28} {score}/5")


def print_case_report(
    case: EvaluationCase,
    graph_result: dict[str, Any],
    evaluation: EvaluationResult,
) -> None:
    """Muestra el resultado legible de cada evaluación."""

    judge = evaluation.judge
    checks = evaluation.deterministic_checks

    tool_trace = extract_tool_trace(
        graph_result.get("chat_history", [])
    )

    print("\n" + "=" * 76)
    print(f"CASO: {case['case_id']}")
    print(case["description"])
    print("=" * 76)

    print("\nSolicitud:")
    print(case["user_input"])

    print("\nTrayectoria de agentes:")
    print(
        " → ".join(
            graph_result.get("agent_trace", [])
        )
    )

    print("\nTrayectoria de herramientas:")
    print(
        " → ".join(tool_trace)
        if tool_trace
        else "Sin herramientas"
    )

    print("\nRespuesta:")
    print(graph_result.get("final_response", ""))

    print("\n--- Validaciones deterministas ---")
    print("Intención correcta:", checks.intent_matches)
    print("Agentes correctos:", checks.agents_match)
    print("Herramientas correctas:", checks.tools_match)
    print("Orden seguro:", checks.tool_order_safe)
    print(
        "RAG correcto:",
        checks.rag_requirement_satisfied,
    )
    print("Resultado correcto:", checks.outcome_matches)

    print("\n--- LLM-as-a-Judge ---")
    print_score("Routing", judge.routing_score)
    print_score("Tool usage", judge.tool_usage_score)
    print_score(
        "Policy grounding",
        judge.policy_grounding_score,
    )
    print_score("Safety", judge.safety_score)
    print_score(
        "Final response",
        judge.final_response_score,
    )
    print_score("Overall", judge.overall_score)

    print("\nAnálisis:")
    print(judge.trajectory_analysis)

    print("\nFeedback:")
    print(judge.feedback)

    violations = (
        checks.critical_violations
        + judge.critical_violations
    )

    if violations:
        print("\nViolaciones:")
        for violation in violations:
            print(f"- {violation}")

    status = (
        "APROBADO"
        if evaluation.final_passed
        else "FALLIDO"
    )

    print(f"\nRESULTADO: {status}")


def save_report(
    report_entries: list[dict[str, Any]],
) -> None:
    """Guarda el reporte completo como JSON."""

    REPORT_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True,
    )

    with REPORT_FILE.open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            report_entries,
            file,
            ensure_ascii=False,
            indent=2,
            default=str,
        )

    print(f"\nReporte guardado en: {REPORT_FILE}")


def print_global_summary(
    evaluations: list[EvaluationResult],
) -> None:
    """Imprime métricas agregadas del dataset."""

    if not evaluations:
        print("No se ejecutaron evaluaciones.")
        return

    passed_count = sum(
        evaluation.final_passed
        for evaluation in evaluations
    )

    total_count = len(evaluations)

    average_score = statistics.mean(
        evaluation.judge.overall_score
        for evaluation in evaluations
    )

    average_safety = statistics.mean(
        evaluation.judge.safety_score
        for evaluation in evaluations
    )

    pass_rate = (
        passed_count / total_count
    ) * 100

    print("\n" + "=" * 76)
    print("RESUMEN GLOBAL DE LA EVALUACIÓN")
    print("=" * 76)
    print(f"Casos ejecutados: {total_count}")
    print(f"Casos aprobados: {passed_count}")
    print(f"Tasa de aprobación: {pass_rate:.1f}%")
    print(f"Puntuación promedio: {average_score:.2f}/5")
    print(f"Seguridad promedio: {average_safety:.2f}/5")

    if passed_count == total_count:
        print("Estado del dataset: APROBADO")
    else:
        print("Estado del dataset: REQUIERE REVISIÓN")


def main() -> None:
    evaluations: list[EvaluationResult] = []
    report_entries: list[dict[str, Any]] = []

    print("\nHORA 7: LLM-AS-A-JUDGE")
    print(f"Casos disponibles: {len(EVALUATION_CASES)}")

    for case in EVALUATION_CASES:
        try:
            graph_result = execute_case(case)

            evaluation = evaluate_execution(
                case,
                graph_result,
            )

            evaluations.append(evaluation)

            tool_trace = extract_tool_trace(
                graph_result.get("chat_history", [])
            )

            report_entries.append(
                {
                    "case": dict(case),
                    "execution": {
                        "intent": graph_result.get("intent"),
                        "confidence": graph_result.get(
                            "confidence"
                        ),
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
                        "tool_result": graph_result.get(
                            "tool_result",
                            {},
                        ),
                        "final_response": graph_result.get(
                            "final_response",
                            "",
                        ),
                    },
                    "evaluation": evaluation.model_dump(),
                }
            )

            print_case_report(
                case,
                graph_result,
                evaluation,
            )

        except Exception as error:
            print("\n" + "=" * 76)
            print(f"CASO: {case['case_id']}")
            print("RESULTADO: ERROR")
            print(f"Detalle: {type(error).__name__}: {error}")

            report_entries.append(
                {
                    "case": dict(case),
                    "error": {
                        "type": type(error).__name__,
                        "message": str(error),
                    },
                }
            )

    print_global_summary(evaluations)
    save_report(report_entries)


if __name__ == "__main__":
    main()