# IR Playbook Runner

[![CI](https://github.com/rumaiiis/ir-playbook-runner/actions/workflows/ci.yml/badge.svg)](https://github.com/rumaiiis/ir-playbook-runner/actions/workflows/ci.yml)

![Python](https://img.shields.io/badge/python-3.9%2B-blue?style=flat-square) ![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)
[![CodeQL](https://github.com/rumaiiis/ir-playbook-runner/actions/workflows/codeql.yml/badge.svg)](https://github.com/rumaiiis/ir-playbook-runner/actions/workflows/codeql.yml)

Define incident response playbooks in YAML. Run them with branching, conditions, and variable resolution. Integrates with VirusTotal, AbuseIPDB, URLhaus for enrichment and Slack/Teams/email for notifications. Safe `--dry-run` mode for testing.

Here's what a playbook looks like:

```yaml
id: pb-phishing-001
name: Phishing Response
severity: high
mitre_techniques: [T1566.001]

variables:
  sender_address: ""
  suspicious_url: ""

steps:
  - id: enrich
    name: Check URL in URLhaus
    action: enrich.urlhaus_lookup
    params:
      url: "{{ suspicious_url }}"

  - id: block
    name: Block sender
    action: ioc.block_ip
    params:
      ip: "{{ alert.source_ip }}"
    condition: "{{ alert.severity }} == critical"

  - id: notify
    name: Notify SOC channel
    action: notify.slack
    params:
      webhook_url: "{{ env.SLACK_WEBHOOK }}"
      message: "Phishing from {{ sender_address }} handled"
```

## Install

```bash
git clone https://github.com/rumaiiis/ir-playbook-runner.git
cd ir-playbook-runner
pip install -e ".[dev]"
```

## Usage

```bash
# dry-run a playbook with variables
ir-runner run playbooks/phishing-response.yml --dry-run \
    --var sender_address=attacker@evil.test \
    --var suspicious_url=http://198.51.100.1/phish

# pass alert context as JSON
ir-runner run playbooks/malware-containment.yml --dry-run \
    --var host_name=ws-pc-042 \
    --alert-json '{"source_ip": "198.51.100.1", "severity": "critical"}'

# validate without running
ir-runner validate playbooks/brute-force-response.yml

# list steps
ir-runner list playbooks/data-exfil-response.yml
```

Generates an HTML run report in `./output/` showing each step's status, timing, and output.


## Docker

```bash
docker build -t rumaiiis/ir-playbook-runner .
docker run --rm rumaiiis/ir-playbook-runner --help
```

## Sample output

```text
$ ir-runner run playbooks/phishing-response.yml --dry-run \
    --var sender_address=attacker@evil.test \
    --var suspicious_url=http://198.51.100.1/phish

[*] Playbook: Phishing Response (pb-phishing-001)
[*] Severity: high | ATT&CK: T1566.001
[*] Mode: dry-run

Step 1/5: Extract email headers                        [DONE]  0.3s
  -> sender: attacker@evil.test | reply-to: spoofed@legit-corp.test
  -> X-Originating-IP: 198.51.100.1

Step 2/5: Check URL in URLhaus                         [DONE]  0.8s
  -> http://198.51.100.1/phish -- MATCH (malware_download, Emotet)
  -> First seen: 2024-11-18, reporter: abuse_ch

Step 3/5: Lookup source IP in AbuseIPDB                [DONE]  0.5s
  -> 198.51.100.1 -- confidence: 87%, reports: 142, ISP: shady-hosting.test

Step 4/5: Block sender                                 [SKIP]
  -> Condition not met: alert.severity != critical

Step 5/5: Notify SOC channel                           [DONE]  0.1s
  -> Slack webhook: dry-run (message composed, not sent)

Result: 3 completed, 1 skipped, 0 failed | Total: 1.7s
HTML report saved to output/pb-phishing-001_run_report.html
```

## Included playbooks

| File | Scenario | ATT&CK |
|------|----------|--------|
| phishing-response.yml | Phishing email triage | T1566.001, T1566.002 |
| malware-containment.yml | Host infection | T1059, T1105, T1071.001 |
| brute-force-response.yml | Brute force attack | T1110.001, T1110.003 |
| data-exfil-response.yml | Data exfiltration | T1041, T1048, T1567 |

## Available actions

**Execution**: `shell`, `http`
**Notify**: `notify.slack`, `notify.teams`, `notify.email`
**Containment**: `ioc.block_ip`, `ioc.lookup_ip`, `ioc.lookup_hash`
**Enrichment**: `enrich.vt_lookup`, `enrich.abuseipdb_lookup`, `enrich.urlhaus_lookup`
**Collection**: `collect.capture_state`, `collect.copy_file`

13 actions across 6 categories. All work in dry-run mode (simulated output, no real API calls).

## Variables and conditions

Templates use `{{ var }}` syntax. Available contexts:

- `{{ var_name }}` -- playbook variables set via `--var`
- `{{ env.VAR }}` -- environment variables
- `{{ alert.field }}` -- fields from `--alert-json`
- `{{ steps.step_id.output }}` -- output from a previous step

Conditions on steps: `==`, `!=`, `contains`, `is set`, `is empty`. Step skipped if condition is false.

Steps support `on_success` / `on_failure` for branching and `continue_on_error` for fault tolerance.

## Limitations

- Dry-run by default. Live mode needs API credentials in env vars.
- Sequential execution only, no parallel steps.
- Simple conditions (no AND/OR/nested).
- No run history or persistence between invocations.
- Shell action runs as current user. Review playbooks before live runs.
- String-based variable resolution, not typed.

## Tests

```bash
pytest -v
```

## See also

- [evtx-triage](https://github.com/rumaiiis/evtx-triage) -- Windows event log triage for DFIR
- [detection-as-code](https://github.com/rumaiiis/detection-as-code) -- CI/CD for Sigma rules
- [soc-metrics-tracker](https://github.com/rumaiiis/soc-metrics-tracker) -- SOC performance metrics

## Author

**Rumais PP** -- Detection Engineer -- [rumaiiis.github.io](https://rumaiiis.github.io) -- [LinkedIn](https://www.linkedin.com/in/rumais-pp)

## License

MIT
