"""Playbook dependency resolver -- chains playbooks and validates execution order."""

from __future__ import annotations

from dataclasses import dataclass, field
from collections import defaultdict
from typing import Optional

from ir_runner.models import Playbook, PlaybookStep


@dataclass
class DependencyEdge:
    from_playbook: str
    to_playbook: str
    dependency_type: str
    required: bool = True


@dataclass
class ExecutionPlan:
    ordered_playbooks: list[str]
    dependency_edges: list[DependencyEdge]
    has_cycle: bool = False
    cycle_path: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class PlaybookChain:
    chain_id: str
    playbooks: list[Playbook]
    total_steps: int = 0
    estimated_duration_minutes: int = 0
    shared_variables: list[str] = field(default_factory=list)


def _build_adjacency(
    playbooks: list[Playbook],
    dependencies: dict[str, list[str]],
) -> dict[str, list[str]]:
    adj: dict[str, list[str]] = defaultdict(list)
    for pb_id, deps in dependencies.items():
        for dep in deps:
            adj[dep].append(pb_id)
    return adj


def _topological_sort(
    playbooks: list[Playbook],
    dependencies: dict[str, list[str]],
) -> tuple[list[str], bool, list[str]]:
    in_degree: dict[str, int] = {pb.id: 0 for pb in playbooks}
    adj: dict[str, list[str]] = defaultdict(list)

    for pb_id, deps in dependencies.items():
        for dep in deps:
            adj[dep].append(pb_id)
            in_degree.setdefault(pb_id, 0)
            in_degree[pb_id] = in_degree.get(pb_id, 0) + 1

    queue = [pb_id for pb_id, deg in in_degree.items() if deg == 0]
    result: list[str] = []

    while queue:
        queue.sort()
        node = queue.pop(0)
        result.append(node)
        for neighbor in adj.get(node, []):
            in_degree[neighbor] -= 1
            if in_degree[neighbor] == 0:
                queue.append(neighbor)

    has_cycle = len(result) != len(in_degree)
    cycle_path = [n for n in in_degree if in_degree[n] > 0] if has_cycle else []

    return result, has_cycle, cycle_path


def resolve_dependencies(
    playbooks: list[Playbook],
    dependencies: dict[str, list[str]],
) -> ExecutionPlan:
    ordered, has_cycle, cycle_path = _topological_sort(playbooks, dependencies)

    edges: list[DependencyEdge] = []
    for pb_id, deps in dependencies.items():
        for dep in deps:
            edges.append(DependencyEdge(
                from_playbook=dep,
                to_playbook=pb_id,
                dependency_type="requires",
            ))

    warnings = []
    playbook_ids = {pb.id for pb in playbooks}
    for pb_id, deps in dependencies.items():
        for dep in deps:
            if dep not in playbook_ids:
                warnings.append(f"{pb_id} depends on unknown playbook '{dep}'")

    if has_cycle:
        warnings.append(f"Circular dependency detected: {' -> '.join(cycle_path)}")

    return ExecutionPlan(
        ordered_playbooks=ordered,
        dependency_edges=edges,
        has_cycle=has_cycle,
        cycle_path=cycle_path,
        warnings=warnings,
    )


def build_chain(
    playbooks: list[Playbook],
    dependencies: dict[str, list[str]],
    chain_id: str = "chain-001",
) -> PlaybookChain:
    plan = resolve_dependencies(playbooks, dependencies)
    pb_map = {pb.id: pb for pb in playbooks}

    ordered_pbs = [pb_map[pid] for pid in plan.ordered_playbooks if pid in pb_map]
    total_steps = sum(len(pb.steps) for pb in ordered_pbs)

    all_vars = set()
    for pb in ordered_pbs:
        all_vars.update(pb.variables.keys())

    shared = []
    for var in all_vars:
        users = [pb.id for pb in ordered_pbs if var in pb.variables]
        if len(users) > 1:
            shared.append(var)

    return PlaybookChain(
        chain_id=chain_id,
        playbooks=ordered_pbs,
        total_steps=total_steps,
        estimated_duration_minutes=total_steps * 2,
        shared_variables=shared,
    )


def print_execution_plan(plan: ExecutionPlan) -> None:
    print("=" * 60)
    print("  PLAYBOOK EXECUTION PLAN")
    print("=" * 60)

    if plan.has_cycle:
        print("  [!] CIRCULAR DEPENDENCY DETECTED")
        print(f"      Cycle: {' -> '.join(plan.cycle_path)}")
        print()

    print("  Execution order:")
    for i, pb_id in enumerate(plan.ordered_playbooks, 1):
        print(f"    {i}. {pb_id}")

    if plan.dependency_edges:
        print(f"\n  Dependencies:")
        for edge in plan.dependency_edges:
            print(f"    {edge.from_playbook} -> {edge.to_playbook} ({edge.dependency_type})")

    for w in plan.warnings:
        print(f"  [!] {w}")

    print("=" * 60)
