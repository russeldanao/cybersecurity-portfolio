# Incident Report: SSH Brute-Force Scenario and Credential Exposure

> Report date 2026-12-13. Status: final draft, incorporated into the repository at the final audit. Cross-references [`phases/05-kali-bruteforce.md`](phases/05-kali-bruteforce.md) and [`phases/06-nmap-fim-custom-rule.md`](phases/06-nmap-fim-custom-rule.md). Items marked TBC still need confirming against original screenshots.

## 1. Summary

During Phase 5, Hydra was run from the Kali VM against the SSH service on ubuntu-endpoint. One run guessed the real password of the `socadmin` account, which was a short, common password. Hydra prints a found password in plain text, and that output was captured in screenshots and shared outside the lab. The same password was exposed a second time in a later run, because changing the Wazuh admin password (Phase 3) had not changed the separate Linux account password. The password was then rotated on all three machines and the old one was confirmed rejected.

Wazuh logged every failed login but raised only level-5 alerts, so the brute-force pattern was never escalated. In Phase 6 a custom rule (100100) was added and tested against a repeat run from Kali, and it fired at level 10.

No real systems or data were affected. The lab network is host-only and isolated. The incident is real as a credential-handling failure and a detection gap, and both were fixed or documented.

| Item | Assessment |
|---|---|
| Impact | Low: isolated lab, no production data |
| Credential exposure | Medium: a live password appeared in screenshots and a chat session |
| Detection | Gap found, partly closed by rule 100100 |
| Status | Remediated, with follow-ups below |

## 2. Scope and affected assets

| Asset | Role | Involvement |
|---|---|---|
| kali (198.51.100.50) | Attacker | Source of all Hydra runs |
| ubuntu-endpoint (198.51.100.130) | SSH target, agent 001 | Target of every run; `socadmin` password compromised |
| wazuh-server (198.51.100.10) | Manager | Detection; `socadmin` password rotated here too; admin password also exposed once (see §3) |

## 3. Timeline

Kali clock is EST (UTC-5); the Wazuh dashboard shows UTC+8 (dashboard time = UTC + 8h).

| Time (UTC) | Event | Evidence |
|---|---|---|
| Dec 4, 04:18 | Kali baseline snapshot taken before any attack run | p05-03 |
| Dec 4, 04:20 | **Attempt 1:** Hydra with a 4-entry wordlist that contained the account password. One valid password found in 6 seconds. The password is printed in the output and the screenshot is shared. | p05-04 |
| Dec 4, 04:58-05:04 | wazuh-server reinstalled after a revert. The installer output shows the new Wazuh admin password in plain text, also shared. | p03-15b |
| Dec 4, 05:01 | Endpoint agent registers with the fresh manager | p04-10b |
| Dec 4, 05:26 | Wazuh admin password changed through a hidden `read -s` prompt | p03-21b, p03-21 |
| Dec 4, 10:39 | Attempt 2: wordlist held only a placeholder, 0 valid. Wazuh logs 4x 5760 and 4x 5503 at level 5. | p05-05, p05-06 |
| Dec 4, 10:46 | Attempt 3: still 0 valid, another burst of level-5 alerts | p05-05b |
| Dec 4, 13:08 | **Attempt 4:** 1 valid password found — the same password as attempt 1, confirming the earlier admin-password change had not touched the Linux account | p05-05c |
| Dec 4, between 13:08 and 23:11 (TBC) | Password rotated on ubuntu-endpoint and wazuh-server (`socadmin`), and on Kali (local `kali` account). Old password confirmed rejected over SSH. | p05-07a, p05-07b, p05-07c, p05-08 |
| Dec 4, 23:11 | Attempt 5: wordlist containing the retired password, 0 valid | p05-09 |
| Dec 8, 18:32 | Custom rule 100100 active on the manager | Phase 6 evidence |
| Dec 13, 03:58 | Repeat run from Kali with dummy passwords: rule 100100 fires at level 10 | Phase 6 evidence |

## 4. Detection analysis

**What worked.** Wazuh decoded every failed SSH login from the Hydra runs and attributed it to the right source, target and user. Each failure produced rules 5760 (sshd authentication failed) and 5503 (PAM user login failed), both at level 5.

**What did not.** Four failures in about two seconds, repeated twice, never rose above level 5. The stock brute-force correlation needs more failures than a short wordlist produces, so a fast attack on a small list looked like routine failed logins.

**Gaps in the evidence.** The evidence log has no dashboard capture for attempt 1, and the manager was reverted and reinstalled soon after it. No capture exists of the successful authentication in attempts 1 and 4. This report does not claim Wazuh did or did not flag those successes, because the record does not say.

**Fix and retest.** Rule 100100 raises level 10 when one source IP causes four SSH authentication failures within 60 seconds. It passed the configuration check, fired in simulation on the fourth failure, and fired on live Kali traffic with source 198.51.100.50 (see Phase 6). Two limits matter here: a password guessed in the first three attempts would never trigger it, and a slow attack below four failures a minute stays under it.

## 5. Root cause

1. **Weak credential.** The account used a short, common password that a four-word list could find.
2. **Plain-text output captured.** Hydra prints the found password. Screenshots of that output were shared before redaction.
3. **Separate systems, one assumption.** Changing the Wazuh admin password was treated as covering the Linux account, but they are independent credential stores.
4. **Detection tuning.** Default thresholds did not escalate a fast, small brute-force run.
5. **Installer output.** The Wazuh installer prints the generated admin password to the terminal, which was then screenshotted.

## 6. Response and remediation

| Action | Result |
|---|---|
| Wazuh admin password changed through a hidden `read -s` prompt | Done, evidenced |
| `socadmin` password changed on ubuntu-endpoint and wazuh-server; Kali account changed | Done, evidenced |
| Old password confirmed rejected over SSH, then by Hydra | Done, evidenced |
| Custom rule 100100 added, tested and retested | Done, evidenced |
| Later tests used dummy passwords only (Phase 6) | Done |
| Images showing the exposed passwords redacted for publication | Done, final audit 2026-12-13 |

## 7. Verification

The before/after pair p05-05c and p05-09 shows the same wordlist succeeding before rotation and failing after. The Phase 6 retest shows the detection change: a run that would previously have produced only level-5 alerts now produces a level-10 alert whose `previous_output` field lists the three earlier failures it counted.

## 8. Lessons learned and recommendations

1. Use long passphrases, and move SSH to key-based login with `PasswordAuthentication no`. This removes the attack path instead of only detecting it.
2. Add a second rule that fires when a successful SSH login follows failures from the same source, to cover guesses that land before the fourth attempt.
3. Consider automatic blocking (e.g. fail2ban or a Wazuh active response) for repeated failures.
4. Redact before sharing. Treat any screenshot of password-tool, installer or Hydra output as sensitive until checked.
5. Test with dummy passwords. Phase 6 did this and exposed nothing.
6. Use hidden prompts (`read -s`) for passwords typed at a shell, as was done for the admin password change.
7. Keep attack tools on Kali only. Hydra was installed on wazuh-server for one extra test run; it has since been removed.
8. Record each credential change in the evidence log with a timestamp.

## 9. Evidence references

| Topic | IDs |
|---|---|
| Kali setup and isolation | p05-00, p05-01a, p05-01b, p05-02, p05-02b, p05-03 |
| Hydra runs | p05-04, p05-05, p05-05b, p05-05c, p05-09 |
| Detection | p05-06, Phase 6 evidence (p06-09 to p06-10d) |
| Rotation | p05-07a, p05-07b, p05-07c, p05-08 |
| Wazuh admin password | p03-15b, p03-21b, p03-21 |

## 10. Open items

1. Confirm the exact rotation times from the p05-07 screenshots and complete the timeline.
2. Confirm the retired password was not reused anywhere outside the lab. If it was, change it there too.
3. Capture, or explicitly state the absence of, dashboard alerts for the successful logins in attempts 1 and 4.
4. Check whether SSH agent enrollment (port 1515, Phase 6 finding A5) requires a password; if not, this is a related hardening item worth closing alongside this incident.
