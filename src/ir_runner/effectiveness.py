"""Playbook effectiveness scoring -- measures response quality and coverage."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from ir_runner.models import Playbook, RunResult, StepResult


@dataclass
class EffectivenessScore:
    playbook_name: str
    overall_score: float
    grade: str
    completion_rate: float
    avg_step_duration_ms: float
    coverage_score: float
    response_quality: float
    details: dict[str, float] = field(default_factory=dict)
    recommendations: list[str] = field(default_factory=list)


COVERAGE_CATEGORIES = {
    "containment": ["isolate", "block", "disable", "quarantine", "revoke"],
    "eradication": ["remove", "clean", "delete", "purge", "uninstall"],
    "evidence": ["collect", "capture", "snapshot", "export", "preserve"],
    "notification": ["notify", "alert", "escalate", "page", "email"],
    "recovery": ["restore", "enable", "resume", "redeploy", "verify"],
}


def _coverage_score(playbook: Playbook) -> tuple[float, dict[str, bool]]:
    step_actions = " ".join(
        f"{s.name} {s.action} {str(s.params)}" for s in playbook.steps
    ).lower()

    covered = {}
    for category, keywords in COVERAGE_CATEGORIES.items():
        covered[category] = any(kw in step_actions for kw in keywords)

    score = sum(1 for v in covered.values() if v) / max(len(covered), 1)
    return score, covered


def _completion_rate(result: RunResult) -> float:
    if not result.step_results:
        return 0.0
    successful = sum(1 for s in result.step_results if s.status == "success")
    return successful / len(result.step_results)


def _avg_duration(result: RunResult) -> float:
    if not result.step_results:
        return 0.0
    return sum(s.duration_ms for s in result.step_results) / len(result.step_results)


def _grade(score: float) -> str:
    if score >= 0.9:
        return "A"
    elif score >= 0.8:
        return "B"
    elif score >= 0.7:
        return "C"
    elif score >= 0.6:
        return "D"
    return "F"


def score_effectiveness(
    playbook: Playbook,
    result: Optional[RunResult] = None,
) -> EffectivenessScore:
    coverage, covered_map = _coverage_score(playbook)
    completion = _completion_rate(result) if result else 0.0
    avg_dur = _avg_duration(result) if result else 0.0

    has_conditions = any(s.condition for s in playbook.steps)
    has_error_handling = any(s.on_failure or s.continue_on_error for s in playbook.steps)
    has_mitre = len(playbook.mitre_techniques) > 0

    quality_points = 0.0
    quality_max = 3.0
    if has_conditions:
        quality_points += 1.0
    if has_error_handling:
        quality_points += 1.0
    if has_mitre:
        quality_points += 1.0
    response_quality = quality_points / quality_max

    if result:
        overall = (coverage * 0.3 + completion * 0.4 + response_quality * 0.3)
    else:
        overall = (coverage * 0.5 + response_quality * 0.5)

    recommendations = []
    for category, is_covered in covered_map.items():
        if not is_covered:
            recommendations.append(f"Add {category} steps to improve response coverage")
    if not has_error_handling:
        recommendations.append("Add on_failure handlers or continue_on_error for resilience")
    if not has_mitre:
        recommendations.append("Map playbook to MITRE ATT&CK techniques")
    if result and completion < 0.8:
        recommendations.append(f"Completion rate is {completion:.0%} -- investigate failing steps")

    return EffectivenessScore(
        playbook_name=playbook.name,
        overall_score=overall,
        grade=_grade(overall),
        completion_rate=completion,
        avg_step_duration_ms=avg_dur,
        coverage_score=coverage,
        response_quality=response_quality,
        details={
            "containment": float(covered_map.get("containment", False)),
            "eradication": float(covered_map.get("eradication", False)),
            "evidence": float(covered_map.get("evidence", False)),
            "notification": float(covered_map.get("notification", False)),
            "recovery": float(covered_map.get("recovery", False)),
        },
        recommendations=recommendations,
    )


def print_effectiveness(score: EffectivenessScore) -> None:
    print("=" * 60)
    print(f"  PLAYBOOK EFFECTIVENESS: {score.playbook_name}")
    print("=" * 60)
    print(f"  Overall: {score.overall_score:.0%} (Grade: {score.grade})")
    print(f"  Coverage: {score.coverage_score:.0%}")
    print(f"  Response quality: {score.response_quality:.0%}")
    if score.completion_rate > 0:
        print(f"  Completion rate: {score.completion_rate:.0%}")
        print(f"  Avg step duration: {score.avg_step_duration_ms:.0f}ms")

    print(f"\n  Coverage breakdown:")
    for category, covered in score.details.items():
        status = "[x]" if covered else "[ ]"
        print(f"    {status} {category}")

    if score.recommendations:
        print(f"\n  Recommendations:")
        for rec in score.recommendations:
            print(f"    - {rec}")

    print("=" * 60)
