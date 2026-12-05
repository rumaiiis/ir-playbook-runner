"""Command-line interface for the playbook runner."""

from __future__ import annotations

import argparse
import json
import logging
import sys

from ir_runner.dependency_resolver import (
    build_chain,
    print_execution_plan,
    resolve_dependencies,
)
from ir_runner.effectiveness import print_effectiveness, score_effectiveness
from ir_runner.engine import PlaybookEngine
from ir_runner.evidence import EvidenceTracker
from ir_runner.loader import load_playbook
from ir_runner.post_incident import write_pir
from ir_runner.reporter import write_report
from ir_runner.validators import validate_playbook

logger = logging.getLogger("ir_runner")


def main(argv: list[str] | None = None) -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        prog="ir-runner",
        description="Lightweight SOAR for incident response with YAML playbooks",
        epilog=(
            "examples:\n"
            "  ir-runner run playbooks/phishing.yml --dry-run\n"
            "  ir-runner run playbooks/malware.yml --var host_name=ws-pc-042\n"
            "  ir-runner run playbooks/brute-force.yml --alert-json '{\"src\": \"10.0.0.5\"}'\n"
            "  ir-runner run playbooks/data-exfil.yml --dry-run --var ip=198.51.100.1\n"
            "  ir-runner run playbooks/phishing.yml -o ./reports -v\n"
            "  ir-runner validate playbooks/phishing.yml\n"
            "  ir-runner validate playbooks/malware.yml\n"
            "  ir-runner list playbooks/brute-force.yml\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command")

    # --- run ---
    run_parser = sub.add_parser("run", help="Execute a playbook")
    run_parser.add_argument("playbook", help="Path to playbook YAML file")
    run_parser.add_argument("--dry-run", action="store_true", help="Simulate without executing actions")
    run_parser.add_argument("--var", action="append", default=[], help="Set variable (key=value), repeatable")
    run_parser.add_argument("--alert-json", help="JSON string with alert context data")
    run_parser.add_argument("-o", "--output", default="./output", help="Output directory for reports")
    run_parser.add_argument("-v", "--verbose", action="store_true")

    # --- validate ---
    val_parser = sub.add_parser("validate", help="Validate a playbook")
    val_parser.add_argument("playbook", help="Path to playbook YAML file")

    # --- list ---
    list_parser = sub.add_parser("list", help="List steps in a playbook")
    list_parser.add_argument("playbook", help="Path to playbook YAML file")

    # --- deps ---
    deps_parser = sub.add_parser("deps", help="Resolve playbook dependency order")
    deps_parser.add_argument("playbooks", nargs="+", help="Paths to playbook YAML files")
    deps_parser.add_argument("--dep", action="append", default=[],
                             help="Dependency (child=parent), repeatable")

    # --- score ---
    score_parser = sub.add_parser("score", help="Score playbook effectiveness")
    score_parser.add_argument("playbook", help="Path to playbook YAML file")
    score_parser.add_argument("--dry-run", action="store_true", help="Run dry to score with results")
    score_parser.add_argument("--var", action="append", default=[], help="Set variable (key=value)")
    score_parser.add_argument("-v", "--verbose", action="store_true")

    # --- webhook ---
    wh_parser = sub.add_parser("webhook", help="Start webhook receiver for auto-triggering playbooks")
    wh_parser.add_argument("--port", type=int, default=9090, help="Port to listen on (default: 9090)")
    wh_parser.add_argument("--host", default="0.0.0.0", help="Host to bind to (default: 0.0.0.0)")
    wh_parser.add_argument("--playbook-map", required=True, help="YAML file mapping alert types to playbooks")
    wh_parser.add_argument("--playbook-dir", default="playbooks", help="Directory containing playbook files")
    wh_parser.add_argument("--dry-run", action="store_true", help="Log matches without executing playbooks")
    wh_parser.add_argument("-v", "--verbose", action="store_true")

    # --- pir (post-incident review) ---
    pir_parser = sub.add_parser("pir", help="Generate post-incident review from a run report")
    pir_parser.add_argument("playbook", help="Path to playbook YAML file")
    pir_parser.add_argument("--format", "-f", choices=["text", "html"], default="text",
                            help="Output format (default: text)")
    pir_parser.add_argument("-o", "--output", default="./output", help="Output directory")
    pir_parser.add_argument("--var", action="append", default=[], help="Set variable (key=value)")
    pir_parser.add_argument("--dry-run", action="store_true", help="Simulate execution for PIR")
    pir_parser.add_argument("-v", "--verbose", action="store_true")

    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if getattr(args, "verbose", False) else logging.INFO,
        format="%(message)s",
    )

    commands = {
        "run": _cmd_run,
        "validate": _cmd_validate,
        "list": _cmd_list,
        "pir": _cmd_pir,
        "deps": _cmd_deps,
        "score": _cmd_score,
        "webhook": _cmd_webhook,
    }

    handler = commands.get(args.command)
    if handler:
        handler(args)
    else:
        parser.print_help()


def _cmd_run(args: argparse.Namespace) -> None:
    """Execute a playbook."""
    playbook = load_playbook(args.playbook)

    errors = validate_playbook(playbook)
    if errors:
        logger.error("Playbook validation failed:")
        for err in errors:
            logger.error(f"  - {err}")
        sys.exit(1)

    variables = {}
    for var_str in args.var:
        if "=" in var_str:
            key, value = var_str.split("=", 1)
            variables[key.strip()] = value.strip()

    alert = {}
    if args.alert_json:
        try:
            alert = json.loads(args.alert_json)
        except json.JSONDecodeError:
            logger.error("Invalid alert JSON")
            sys.exit(1)

    mode = "DRY RUN" if args.dry_run else "LIVE"
    logger.info(f"Running playbook: {playbook.name} [{mode}]")
    logger.info(f"  Steps: {len(playbook.steps)} | Severity: {playbook.severity}")
    if playbook.mitre_techniques:
        logger.info(f"  MITRE: {', '.join(playbook.mitre_techniques)}")
    logger.info("")

    engine = PlaybookEngine(dry_run=args.dry_run, verbose=args.verbose)
    result = engine.run(playbook, variables=variables, alert=alert)

    logger.info("")
    logger.info(f"Run complete: {result.status.upper()}")
    logger.info(
        f"  Passed: {result.steps_passed} | Failed: {result.steps_failed} | "
        f"Skipped: {result.steps_skipped} | Duration: {result.duration_ms}ms"
    )

    report_path = write_report(result, args.output)
    logger.info(f"  Report: {report_path}")

    tracker = EvidenceTracker()
    for sr in result.step_results:
        if sr.status in ("success", "dry_run") and sr.output:
            tracker.collect(
                source_step=sr.step_id,
                description=f"Output from {sr.step_name}",
                evidence_type="log",
                content=sr.output,
            )

    if tracker.items:
        from pathlib import Path as _P
        evidence_path = _P(args.output) / f"evidence-{result.run_id}.json"
        tracker.export_json(evidence_path)
        logger.info(f"  Evidence: {evidence_path} ({len(tracker.items)} items)")
        logger.info(tracker.summary_text())


def _cmd_validate(args: argparse.Namespace) -> None:
    """Validate a playbook file."""
    try:
        playbook = load_playbook(args.playbook)
    except (FileNotFoundError, ValueError) as exc:
        logger.error(f"Failed to load: {exc}")
        sys.exit(1)

    errors = validate_playbook(playbook)
    if errors:
        logger.info(f"Playbook '{playbook.name}' has {len(errors)} issue(s):")
        for err in errors:
            logger.info(f"  - {err}")
        sys.exit(1)
    else:
        logger.info(f"Playbook '{playbook.name}' is valid ({len(playbook.steps)} steps)")


def _cmd_list(args: argparse.Namespace) -> None:
    """List playbook steps."""
    playbook = load_playbook(args.playbook)
    logger.info(f"Playbook: {playbook.name} (v{playbook.version})")
    logger.info(f"Description: {playbook.description}")
    logger.info(f"Severity: {playbook.severity}")
    logger.info(f"Steps ({len(playbook.steps)}):")
    for i, step in enumerate(playbook.steps, 1):
        flags = []
        if step.condition:
            flags.append("conditional")
        if step.continue_on_error:
            flags.append("continue-on-error")
        flag_str = f" [{', '.join(flags)}]" if flags else ""
        logger.info(f"  {i}. [{step.id}] {step.name} -> {step.action}{flag_str}")


def _cmd_pir(args: argparse.Namespace) -> None:
    """Generate a post-incident review template."""
    from pathlib import Path as _P

    playbook = load_playbook(args.playbook)
    errors = validate_playbook(playbook)
    if errors:
        logger.error("Playbook validation failed:")
        for err in errors:
            logger.error(f"  - {err}")
        sys.exit(1)

    variables = {}
    for var_str in args.var:
        if "=" in var_str:
            key, value = var_str.split("=", 1)
            variables[key.strip()] = value.strip()

    engine = PlaybookEngine(dry_run=args.dry_run, verbose=args.verbose)
    result = engine.run(playbook, variables=variables)

    ext = ".html" if args.format == "html" else ".txt"
    output_path = _P(args.output) / f"pir-{result.run_id}{ext}"
    write_pir(result, output_path, fmt=args.format)
    logger.info(f"Post-incident review: {output_path}")


def _cmd_deps(args: argparse.Namespace) -> None:
    """Resolve playbook execution order."""
    playbooks = [load_playbook(p) for p in args.playbooks]

    deps: dict[str, list[str]] = {}
    for dep_str in args.dep:
        if "=" in dep_str:
            child, parent = dep_str.split("=", 1)
            deps.setdefault(child.strip(), []).append(parent.strip())

    plan = resolve_dependencies(playbooks, deps)
    print_execution_plan(plan)


def _cmd_score(args: argparse.Namespace) -> None:
    """Score playbook effectiveness."""
    playbook = load_playbook(args.playbook)

    errors = validate_playbook(playbook)
    if errors:
        logger.error("Playbook validation failed:")
        for err in errors:
            logger.error(f"  - {err}")
        sys.exit(1)

    result = None
    if args.dry_run:
        variables = {}
        for var_str in args.var:
            if "=" in var_str:
                key, value = var_str.split("=", 1)
                variables[key.strip()] = value.strip()

        engine = PlaybookEngine(dry_run=True, verbose=args.verbose)
        result = engine.run(playbook, variables=variables)

    score = score_effectiveness(playbook, result)
    print_effectiveness(score)


def _cmd_webhook(args: argparse.Namespace) -> None:
    """Start the webhook receiver."""
    from ir_runner.webhook import load_webhook_map, create_webhook_app

    mappings = load_webhook_map(args.playbook_map)
    logger.info(f"Loaded {len(mappings)} webhook mappings from {args.playbook_map}")
    for m in mappings:
        status = "enabled" if m.enabled else "disabled"
        logger.info(f"  {m.alert_type} -> {m.playbook} [{status}]")

    app = create_webhook_app(
        mappings=mappings,
        playbook_dir=args.playbook_dir,
        dry_run=args.dry_run,
    )

    mode = "DRY RUN" if args.dry_run else "LIVE"
    logger.info(f"\nWebhook receiver starting [{mode}]")
    logger.info(f"  POST http://{args.host}:{args.port}/webhook")
    logger.info(f"  GET  http://{args.host}:{args.port}/health")
    logger.info(f"  GET  http://{args.host}:{args.port}/mappings")
    logger.info(f"  GET  http://{args.host}:{args.port}/events")

    app.run(host=args.host, port=args.port, debug=False)


if __name__ == "__main__":
    main()
