[← back to lab overview](../../README.md)

# SSH Brute-Force Simulation

> A real credential was exposed during this phase. See [`../incident-report.md`](../incident-report.md) for the full incident write-up — this page covers the attack-simulation mechanics.

## Objective

Attack the monitored endpoint's SSH service from an isolated Kali VM, and establish exactly what the default Wazuh ruleset does and does not escalate.

## Environment

- VM `kali`, single adapter on the lab network only (`198.51.100.50/24`), no gateway, no DNS — verified no route to the internet before any attack traffic.
- Hydra v9.7 (THC-Hydra) as the brute-force tool.

## Findings / Baseline

| # | Wordlist | Result | Notes |
|---|---|---|---|
| 1 | Contained the real account password | 1 valid password found in 6s | Password exposure — see incident report |
| 2 | Placeholder text only | 0 valid, 4 real failed-auth events logged | First detection-telemetry sample |
| 3 | Placeholder text only | 0 valid | Second sample |
| 4 | Still contained the real password | 1 valid password found | Second exposure of the same password |
| 5 | Retired (rotated) password | 0 valid, as expected | Confirms rotation worked |

Every failed login produced rule `5760` (sshd authentication failed) and `5503` (PAM user login failed), both **level 5**, correctly attributed to source and target. Four failures in about two seconds, twice, never escalated past level 5 under the default ruleset — the gap closed in the next phase.

## Action / Hardening

1. Verified Kali's isolation (no internet route, reaches only the two lab hosts) before running any attack traffic.
2. Ran the five Hydra attempts above against the endpoint's SSH service.
3. Captured the resulting alerts to establish the default-rule baseline that Phase 6's custom rule is measured against.
4. On discovering the real password had been exposed (attempts 1 and 4), rotated it on every machine it was valid on and confirmed the old value was rejected — detailed in the incident report.

## Verification

| Check | Expected | Result |
|---|---|---|
| No internet route from the attacker VM | Confirmed | Matched |
| Reaches both lab targets | Confirmed | Matched |
| Every failed login logged (rule 5760/5503, level 5) | Confirmed | Matched |
| Exposed password rotated and rejected afterward | Confirmed | Matched |

![Hydra run against the retired password, now failing](../../images/p05-09-hydra-fails-after-rotation.png)

Evidence: `images/p05-00` to `p05-09`, logged in [`../evidence-log.md`](../evidence-log.md).
