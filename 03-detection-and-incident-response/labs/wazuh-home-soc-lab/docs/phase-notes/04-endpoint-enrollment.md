[← back to lab overview](../../README.md)

# Endpoint and Agent Enrollment

## Objective

Build the monitored endpoint and enroll it as a Wazuh agent, then prove the enrollment is genuine — not just that a local service happens to be running.

## Environment

- VM `ubuntu-endpoint`, cloned from `base-clean-for-cloning`, DHCP-leased address `198.51.100.130/24` on the lab network.
- Wazuh agent 4.14.11, installed with the exact command the dashboard's own "Deploy new agent" wizard generated.

## Findings / Baseline

- Enrollment used the dashboard's generated install command rather than a hand-typed one, so no separate enrollment password was needed and no typo risk.
- A deliberate, benign trigger (`sudo whoami` on the endpoint) was used to prove the pipeline end to end: command on the endpoint → PAM/sudo events → correctly described alert in Threat Hunting, at the correct severity (level 3).
- **After the Phase 3 manager reinstall**, the endpoint's local agent service showed `active (running)` continuously — but a systemd service can stay "running" while silently failing to authenticate against a manager that no longer recognizes it. That alone is not proof of connectivity.
- Resolved by reading the dashboard's own agent-detail page: converting its displayed registration time from the dashboard's UTC+8 display to UTC showed registration landed ten seconds after the reinstalled manager service started — a genuine new enrollment, not a stale cached status.

## Action / Hardening

1. Cloned and reset identity on the endpoint.
2. Deployed the agent via the dashboard-generated command; confirmed it appeared as Active.
3. Generated a real test event and confirmed it reached Threat Hunting correctly described and correctly leveled.
4. Re-verified the agent's connection to the *new* manager after the Phase 3 reinstall, using the manager's own authoritative timestamps rather than trusting the local service state.

## Verification

| Check | Expected | Result |
|---|---|---|
| Agent registered, status Active | ID 001, `ubuntu-endpoint` | Matched |
| Test action reaches the dashboard | Correct rule, level 3 | Matched |
| Genuine connection after reinstall (not just locally running) | Confirmed via dashboard timestamps | Matched |

![Agent active on the Endpoints page](../../images/p04-06-agent-registered.png)

**Takeaway worth keeping:** a locally "running" agent service is not sufficient evidence of connectivity on its own — only the manager's own view of when an agent last authenticated is authoritative, and that requires checking the dashboard's displayed timezone against the host's.

Evidence: `images/p04-01` to `p04-10b`, logged in [`../evidence-log.md`](../evidence-log.md).
