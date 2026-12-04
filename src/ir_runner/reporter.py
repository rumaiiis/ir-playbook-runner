"""Generate HTML run reports."""

from __future__ import annotations

import html
from collections import Counter
from pathlib import Path
from typing import Any

from ir_runner.charts import (
    action_type_pie_svg,
    gantt_timeline_svg,
    step_status_grid_svg,
)
from ir_runner.models import RunResult, StepResult


def generate_html_report(result: RunResult) -> str:
    """Generate a dark-themed HTML report for a playbook run."""
    steps_html = "\n".join(_render_step_row(sr) for sr in result.step_results)

    # Build chart data
    gantt_data = [
        (sr.step_name, sr.action, sr.duration_ms, sr.status)
        for sr in result.step_results
    ]
    gantt_svg = gantt_timeline_svg(gantt_data)

    grid_data = [(sr.step_name, sr.status) for sr in result.step_results]
    grid_svg = step_status_grid_svg(grid_data)

    action_counts = Counter(
        sr.action.split(".")[0] if "." in sr.action else sr.action
        for sr in result.step_results
    )
    pie_data = sorted(action_counts.items(), key=lambda x: -x[1])
    pie_svg = action_type_pie_svg(pie_data)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Run Report: {_esc(result.playbook_name)}</title>
<style>
:root {{
    --bg: #0d1117;
    --surface: #161b22;
    --border: #30363d;
    --text: #e6edf3;
    --muted: #8b949e;
    --green: #3fb950;
    --red: #f85149;
    --yellow: #d29922;
    --blue: #58a6ff;
}}
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{ background: var(--bg); color: var(--text); font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; padding: 24px; max-width: 1200px; margin: 0 auto; }}
h1 {{ font-size: 1.5rem; margin-bottom: 8px; }}
h2 {{ font-size: 1.1rem; margin: 24px 0 12px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.05em; }}
.summary {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 12px; margin: 16px 0; }}
.card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 16px; text-align: center; }}
.card .value {{ font-size: 1.8rem; font-weight: 700; }}
.card .label {{ font-size: 0.8rem; color: var(--muted); margin-top: 4px; }}
.status-completed {{ color: var(--green); }}
.status-failed {{ color: var(--red); }}
.status-dry_run {{ color: var(--blue); }}
.status-skipped {{ color: var(--yellow); }}
table {{ width: 100%; border-collapse: collapse; margin: 12px 0; }}
th, td {{ padding: 10px 12px; text-align: left; border-bottom: 1px solid var(--border); }}
th {{ background: var(--surface); color: var(--muted); font-size: 0.8rem; text-transform: uppercase; }}
tr:hover {{ background: var(--surface); }}
.badge {{ display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 0.75rem; font-weight: 600; }}
.badge-success {{ background: #0d2818; color: var(--green); }}
.badge-failed {{ background: #2d1013; color: var(--red); }}
.badge-dry_run {{ background: #0d1f33; color: var(--blue); }}
.badge-skipped {{ background: #2d2200; color: var(--yellow); }}
.output {{ font-family: 'SFMono-Regular', Consolas, monospace; font-size: 0.8rem; white-space: pre-wrap; background: var(--bg); padding: 8px; border-radius: 4px; margin-top: 4px; max-height: 150px; overflow-y: auto; }}
.error {{ color: var(--red); font-size: 0.85rem; }}
.meta {{ color: var(--muted); font-size: 0.85rem; margin-bottom: 16px; }}
</style>
</head>
<body>
<h1>Run Report: {_esc(result.playbook_name)}</h1>
<p class="meta">
    Run ID: {_esc(result.run_id)} |
    Started: {result.started_at.strftime('%Y-%m-%d %H:%M:%S UTC')} |
    Duration: {result.duration_ms}ms |
    Status: <span class="status-{result.status}">{result.status.upper()}</span>
</p>

<div class="summary">
    <div class="card">
        <div class="value">{len(result.step_results)}</div>
        <div class="label">Total Steps</div>
    </div>
    <div class="card">
        <div class="value status-completed">{result.steps_passed}</div>
        <div class="label">Passed</div>
    </div>
    <div class="card">
        <div class="value status-failed">{result.steps_failed}</div>
        <div class="label">Failed</div>
    </div>
    <div class="card">
        <div class="value status-skipped">{result.steps_skipped}</div>
        <div class="label">Skipped</div>
    </div>
    <div class="card">
        <div class="value">{result.duration_ms}ms</div>
        <div class="label">Total Duration</div>
    </div>
</div>

<div style="display:flex;gap:16px;flex-wrap:wrap;margin:20px 0">
    <div style="flex:1;min-width:400px;background:var(--surface);border:1px solid var(--border);border-radius:8px;padding:16px">
        <div style="color:var(--muted);font-size:0.8rem;text-transform:uppercase;margin-bottom:8px">Execution Timeline</div>
        {gantt_svg}
    </div>
    <div style="background:var(--surface);border:1px solid var(--border);border-radius:8px;padding:16px">
        <div style="color:var(--muted);font-size:0.8rem;text-transform:uppercase;margin-bottom:8px">Step Status</div>
        {grid_svg}
        <div style="margin-top:12px">
            <div style="color:var(--muted);font-size:0.8rem;text-transform:uppercase;margin-bottom:8px">Action Types</div>
            {pie_svg}
        </div>
    </div>
</div>

<h2>Execution Log</h2>
<table>
<thead>
<tr><th>#</th><th>Step</th><th>Action</th><th>Status</th><th>Duration</th><th>Details</th></tr>
</thead>
<tbody>
{steps_html}
</tbody>
</table>

<h2>Variables</h2>
<table>
<thead><tr><th>Name</th><th>Value</th></tr></thead>
<tbody>
{"".join(_render_var_row(k, v) for k, v in result.variables.items())}
</tbody>
</table>

<p class="meta" style="margin-top: 32px; text-align: center;">
    Generated by ir-playbook-runner
</p>
</body>
</html>"""


def _render_step_row(sr: StepResult, index: int = 0) -> str:
    """Render a single step as an HTML table row."""
    details = ""
    if sr.output:
        details += f'<div class="output">{_esc(sr.output[:500])}</div>'
    if sr.error:
        details += f'<div class="error">Error: {_esc(sr.error)}</div>'

    return f"""<tr>
<td>{sr.step_id}</td>
<td>{_esc(sr.step_name)}</td>
<td><code>{_esc(sr.action)}</code></td>
<td><span class="badge badge-{sr.status}">{sr.status.upper()}</span></td>
<td>{sr.duration_ms}ms</td>
<td>{details}</td>
</tr>"""


def _render_var_row(name: str, value: Any) -> str:
    """Render a variable row, redacting sensitive values."""
    display_value = str(value)
    lower_name = name.lower()
    if any(s in lower_name for s in ("key", "token", "secret", "password", "credential")):
        display_value = "***REDACTED***"
    return f"<tr><td><code>{_esc(name)}</code></td><td>{_esc(display_value[:200])}</td></tr>"


def _esc(text: str) -> str:
    """HTML-escape a string."""
    return html.escape(str(text))


def write_report(result: RunResult, output_dir: str | Path) -> Path:
    """Write HTML report to disk."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / f"run-{result.run_id}.html"
    report_path.write_text(generate_html_report(result), encoding="utf-8")
    return report_path
