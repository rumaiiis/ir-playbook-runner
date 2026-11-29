# IR Playbook Runner

[![CI](https://github.com/rumaiiis/ir-playbook-runner/actions/workflows/ci.yml/badge.svg)](https://github.com/rumaiiis/ir-playbook-runner/actions/workflows/ci.yml)

A lightweight SOAR alternative for incident response. Define IR playbooks as YAML, execute them with branching logic and conditional steps, integrate with security APIs (VirusTotal, AbuseIPDB, URLhaus), push notifications to Slack/Teams/email, and generate dark-themed HTML run reports -- all with a safe dry-run mode.

## Architecture

```mermaid
graph TD
    A[CLI] --> B[Loader]
    B --> C[Validator]
    C --> D[Engine]
    D --> E[Context / Variable Resolution]
    D --> F[Condition Evaluator]
    D --> G[Action Registry]

    G --> H[shell]
    G --> I[http]
    G --> J[notify.slack / .teams / .email]
    G --> K[ioc.block_ip / .lookup_ip / .lookup_hash]
    G --> L[enrich.vt / .abuseipdb / .urlhaus]
    G --> M[collect.capture_state / .copy_file]

    D --> N[Reporter]
    N --> O[HTML Run Report]

    style A fill:#1e293b,stroke:#3b82f6,color:#f1f5f9
    style D fill:#1e293b,stroke:#3b82f6,color:#f1f5f9
    style G fill:#1e293b,stroke:#22c55e,color:#f1f5f9
    style H fill:#1e293b,stroke:#22c55e,color:#f1f5f9
    style I fill:#1e293b,stroke:#22c55e,color:#f1f5f9
    style J fill:#1e293b,stroke:#22c55e,color:#f1f5f9
    style K fill:#1e293b,stroke:#ef4444,color:#f1f5f9
    style L fill:#1e293b,stroke:#ef4444,color:#f1f5f9
    style M fill:#1e293b,stroke:#a855f7,color:#f1f5f9
    style N fill:#1e293b,stroke:#f59e0b,color:#f1f5f9
    style O fill:#1e293b,stroke:#f59e0b,color:#f1f5f9
```

### Module Layout

```
src/ir_runner/
    __init__.py          -- Package init and version
    __main__.py          -- python -m ir_runner support
    cli.py               -- argparse CLI with run / validate / list
    models.py            -- Dataclasses: Playbook, PlaybookStep, StepResult, RunResult
    loader.py            -- YAML playbook loader and parser
    validators.py        -- Schema and reference validation
    engine.py            -- Step execution with branching and conditions
    context.py           -- Variable resolution ({{ var }}, {{ env.X }}, {{ alert.Y }}, {{ steps.Z.output }})
    conditions.py        -- Condition evaluator (==, !=, contains, is set, is empty)
    reporter.py          -- Dark-themed HTML report generator
    actions/
        __init__.py      -- Action registry
        base.py          -- Abstract Action base class
        shell.py         -- Shell command execution
        http.py          -- HTTP requests (REST API calls)
        notify.py        -- Slack, Teams, and email notifications
        ioc.py           -- IOC operations (block IP, look up IP/hash)
        enrich.py        -- Enrichment (VirusTotal, AbuseIPDB, URLhaus)
        collect.py       -- Artifact collection (capture state, copy file)
```

## Features

- **YAML playbooks** with metadata, variables, MITRE ATT&CK technique mapping, and step-level branching
- **13 built-in actions** across 6 categories: shell, http, notify (Slack/Teams/email), IOC (block/lookup), enrichment (VT/AbuseIPDB/URLhaus), and collection
- **Dry-run mode** simulates every action without side effects -- safe for testing and demonstrations
- **Conditional execution** with `==`, `!=`, `contains`, `is set`, `is empty` operators
- **Branching** via `on_success` and `on_failure` step references for non-linear flows
- **Template variables** with `{{ var }}`, `{{ env.VAR }}`, `{{ alert.field }}`, `{{ steps.id.output }}`
- **Error handling** with `continue_on_error` per step
- **HTML run reports** with dark theme, step-by-step execution log, and auto-redaction of secrets
- **Validation** catches schema errors, unknown actions, and broken step references before execution
- Runs fully offline in dry-run mode with no external API dependencies

## Installation

```bash
git clone https://github.com/rumaiiis/ir-playbook-runner.git
cd ir-playbook-runner
pip install -e ".[dev]"
```

Or install dependencies directly:

```bash
pip install -r requirements.txt
```

## Usage

### Run a playbook (dry-run)

```bash
ir-runner run playbooks/phishing-response.yml --dry-run \
    --var sender_address=attacker@evil.test \
    --var suspicious_url=http://198.51.100.1/phish
```

### Run with alert context

```bash
ir-runner run playbooks/malware-containment.yml --dry-run \
    --var host_name=ws-pc-042 \
    --var host_ip=10.0.0.42 \
    --var malware_hash=abc123def456 \
    --alert-json '{"source_ip": "198.51.100.1", "severity": "critical"}'
```

### Validate a playbook

```bash
ir-runner validate playbooks/brute-force-response.yml
```

### List playbook steps

```bash
ir-runner list playbooks/data-exfil-response.yml
```

### Run as a Python module

```bash
python -m ir_runner run playbooks/phishing-response.yml --dry-run
```

### Options

```
ir-runner run <playbook> [options]

  --dry-run             Simulate actions without executing
  --var KEY=VALUE       Set a variable (repeatable)
  --alert-json JSON     Alert context as JSON string
  -o, --output DIR      Output directory for reports (default: ./output)
  -v, --verbose         Show action output inline

ir-runner validate <playbook>
ir-runner list <playbook>
```

## Playbook Format

```yaml
id: pb-example-001
name: Example Response
description: An example incident response playbook
version: "1.0"
author: Rumais PP
severity: high
mitre_techniques:
  - T1566.001

variables:
  target_host: ""
  source_ip: ""

steps:
  - id: verify
    name: Verify alert
    action: shell
    params:
      command: "echo 'Verifying alert for {{ source_ip }}'"

  - id: enrich
    name: Enrich source IP
    action: enrich.abuseipdb_lookup
    params:
      ip: "{{ source_ip }}"
    continue_on_error: true

  - id: block
    name: Block source
    action: ioc.block_ip
    params:
      ip: "{{ source_ip }}"
      firewall_api: "{{ env.FIREWALL_API }}"
      api_key: "{{ env.FIREWALL_API_KEY }}"
    condition: "{{ alert.severity }} == critical"

  - id: notify
    name: Notify SOC
    action: notify.slack
    params:
      webhook_url: "{{ env.SLACK_WEBHOOK }}"
      message: "Incident response complete for {{ source_ip }}"
```

## Included Playbooks

| Playbook | Scenario | Severity | MITRE ATT&CK |
|----------|----------|----------|---------------|
| phishing-response.yml | Reported phishing email | High | T1566.001, T1566.002 |
| malware-containment.yml | Malware infection on a host | Critical | T1059, T1105, T1071.001 |
| brute-force-response.yml | Brute force attack detected | High | T1110.001, T1110.003 |
| data-exfil-response.yml | Suspected data exfiltration | Critical | T1041, T1048, T1567 |

## Action Reference

| Action | Category | Description |
|--------|----------|-------------|
| `shell` | Execution | Run a shell command |
| `http` | Integration | Make an HTTP request to any REST API |
| `notify.slack` | Notification | Send Slack message via incoming webhook |
| `notify.teams` | Notification | Send Teams message via incoming webhook |
| `notify.email` | Notification | Send email via SMTP |
| `ioc.block_ip` | Containment | Block an IP via firewall API |
| `ioc.lookup_ip` | Intelligence | Look up IP reputation in AbuseIPDB |
| `ioc.lookup_hash` | Intelligence | Look up file hash in VirusTotal |
| `enrich.vt_lookup` | Enrichment | Search VirusTotal for any indicator |
| `enrich.abuseipdb_lookup` | Enrichment | Check IP abuse score |
| `enrich.urlhaus_lookup` | Enrichment | Check URL against URLhaus database |
| `collect.capture_state` | Collection | Run commands to capture system state |
| `collect.copy_file` | Collection | Copy a file for evidence preservation |

## Condition Expressions

Steps can include a `condition` field that is evaluated before execution. If the condition is false, the step is skipped.

| Expression | Example | Meaning |
|-----------|---------|---------|
| `X == Y` | `{{ alert.severity }} == critical` | Equality check |
| `X != Y` | `{{ alert.type }} != test` | Inequality check |
| `X contains Y` | `{{ alert.tags }} contains malware` | Substring check |
| `X is set` | `{{ source_ip }} is set` | Non-empty check |
| `X is empty` | `{{ optional_var }} is empty` | Empty check |

## Running Tests

```bash
pytest -v
```

Or with coverage:

```bash
pytest --cov=ir_runner --cov-report=term-missing
```

## Limitations

- **Dry-run only by default.** Live execution requires configuring API endpoints and credentials via environment variables. The tool does not ship with any real API integrations enabled.
- **Sequential execution.** Steps run one at a time. Parallel step execution is not supported.
- **Simple conditions.** The condition evaluator supports basic operators. Complex boolean logic (AND/OR/nested) is not implemented.
- **No state persistence.** Run results are written as HTML reports but there is no database or run history. Each invocation is independent.
- **Shell action security.** The shell action runs commands as the current user. Playbooks should be reviewed before live execution.
- **No retry logic.** Failed steps either stop the playbook or continue (with `continue_on_error`), but there is no built-in retry mechanism.
- **Template resolution is string-based.** Variables are resolved by string replacement, not typed evaluation. All values are strings at resolution time.

## Roadmap

- [x] YAML playbook loader and validator
- [x] Engine with branching and conditions
- [x] 13 built-in actions across 6 categories
- [x] Dry-run mode
- [x] HTML run report with dark theme
- [x] CLI with run / validate / list
- [x] Template variable resolution
- [x] 4 sample playbooks
- [ ] Parallel step execution
- [ ] Run history with SQLite backend
- [ ] Approval gates (pause and wait for human confirmation)
- [ ] Jinja2 template filters for complex transformations
- [ ] Webhook trigger mode (listen for incoming alerts)
- [ ] STIX 2.1 indicator export from IOC actions

## See Also

- [evtx-triage](https://github.com/rumaiiis/evtx-triage) -- DFIR triage tool for Windows event log analysis
- [sentinel-coverage-dashboard](https://github.com/rumaiiis/sentinel-coverage-dashboard) -- MITRE ATT&CK coverage mapping for Sentinel
- [soc-metrics-tracker](https://github.com/rumaiiis/soc-metrics-tracker) -- SOC performance metrics (MTTD, MTTR, FP rate) with HTML dashboards

## Author

**Rumais PP** -- Cyber Threat Detection Engineer -- [rumaiiis.github.io](https://rumaiiis.github.io) -- [LinkedIn](https://www.linkedin.com/in/rumais-pp)

## License

MIT License. See [LICENSE](LICENSE) for details.
