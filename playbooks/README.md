# Incident Response Playbooks

Sample playbooks for common incident types. Each is designed for dry-run testing and can be adapted for live use by configuring the required environment variables.

| Playbook | Scenario | Severity | MITRE ATT&CK |
| --- | --- | --- | --- |
| phishing-response.yml | Reported phishing email | High | T1566.001, T1566.002 |
| malware-containment.yml | Malware infection on a host | Critical | T1059, T1105, T1071.001 |
| brute-force-response.yml | Brute force attack detected | High | T1110.001, T1110.003 |
| data-exfil-response.yml | Suspected data exfiltration | Critical | T1041, T1048, T1567 |

All playbooks use environment variable references for API credentials and webhook URLs. No real credentials or infrastructure details are included.

## Running in dry-run mode

```bash
ir-runner run playbooks/phishing-response.yml --dry-run \
    --var sender_address=attacker@evil.test \
    --var suspicious_url=http://198.51.100.1/phish
```
