# Changelog

## 0.3.0
- HTML run reports with Gantt timeline, step status grid, and action type charts
- Alert context injection via --alert-json for dynamic variable resolution
- Step branching with on_success/on_failure and continue_on_error support

## 0.2.0
- 13 built-in actions across execution, notify, containment, enrichment, and collection
- Jinja-style variable templates with env, alert, and step output contexts
- Conditional step execution with ==, !=, contains, is set, is empty operators
- Playbook validation with structural and reference checks

## 0.1.0
- Initial release
- YAML playbook loader with MITRE ATT&CK technique tagging
- Dry-run mode for safe playbook testing without live API calls
- Four included playbooks: phishing, malware containment, brute-force, data exfiltration
