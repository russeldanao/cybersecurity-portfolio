[← back to lab overview](../../README.md)

# Detection Engineering: Nmap Baseline, FIM, and a Custom Rule

## Objective

Establish what the lab can and can't see by default: compare an Nmap scan against each host's real listening ports, turn on real-time file integrity monitoring, and close the detection gap found in Phase 5 with one tested, deployed correlation rule.

## Environment

- Scans limited to the two explicit lab targets only — never the gateway or the broader subnet.
- Clock note: Kali shows local time, the Ubuntu VMs show UTC, the Wazuh dashboard shows UTC+8. All comparisons below convert explicitly rather than assuming a shared clock.

## Findings / Baseline

**Nmap vs. ground truth** (each host's own `ss -tulnp`):

| Host | Real listening ports | Nmap full scan found | Match |
|---|---|---|---|
| Endpoint | 22 | 22 (OpenSSH 9.6p1) | Yes |
| Wazuh server | 22, 443, 1514, 1515, 55000 | Same five, exactly | Yes |

A top-1000 SYN scan alone missed three of the server's five real ports (1514/1515/55000 fall outside Nmap's default list) — only the full port scan confirmed them. **Wazuh raised zero alerts for any scan**, including the full version-detection sweep, confirmed three ways (per-host, by source IP, and across all agents with no filter), with a positive control (the Phase 5 Hydra alerts) proving the query logic itself worked. A SYN scan leaves nothing in host logs at all, since it never completes the TCP handshake — detecting it would need network-level logging, not host logs.

**File integrity monitoring** on a test directory: add/modify/delete each produced the correct syscheck alert (554/550/553) within about one second, each mapped to a MITRE technique. The modify alert's diff field proved useful for triage but would leak real file contents on a directory holding secrets — noted as a hardening caveat, not a flaw to fix in this lab.

**Custom rule**, closing the Phase 5 gap: four SSH failures from one source within 60 seconds now escalate to **level 10** (from level 5 under the stock ruleset), tagged to MITRE T1110.

## Action / Hardening

1. Ran host discovery, a SYN scan, and a full version-detection scan from Kali; recorded hashes of the raw scan output for integrity.
2. Enabled real-time FIM on a test directory on the endpoint; verified the real-time watch was active (via the agent's own log) before making any test changes, so no event could have been missed by a scan still in progress.
3. Wrote one custom rule (`if_matched_sid` 5760, `same_source_ip`, `frequency=4`, `timeframe=60`) in `local_rules.xml`.
4. Validated the rule in three stages before trusting it: config syntax check → `wazuh-logtest` simulation → live re-run of the Phase 5 attack from Kali.

```xml
<!-- detections/100100-ssh-bruteforce.xml -->
<rule id="100100" level="10" frequency="4" timeframe="60">
  <if_matched_sid>5760</if_matched_sid>
  <same_source_ip />
  <description>4+ SSH authentication failures from the same source IP within 60s (possible brute force)</description>
  <mitre><id>T1110</id></mitre>
</rule>
```

## Verification

| Check | Expected | Result |
|---|---|---|
| Scan results match `ss` ground truth | Exact match, both hosts | Matched |
| Any alert for the scans, under any filter | None | Confirmed (with positive control) |
| FIM detects add/modify/delete | 554/550/553, ~1s latency | Matched |
| Rule fires in simulation on the 4th failure | Level 10, alert generated | Matched |
| Rule fires on live Kali traffic, correct source | `data.srcip` matches Kali, level 10 | Matched |

![Custom rule firing on live Kali traffic](../../images/p06-10c-alert-100100-expanded.png)

**Explicit limits of rule `100100`** — stated here because knowing a detection's blind spots is as important as the detection itself:
- Detects and alerts; does **not** block.
- A slower attack (under 4 failures/minute from one source) stays under the threshold.
- Depends on SSH auth failures specifically — would not have caught the Nmap scans.
- Evaluates one source IP at a time — a distributed attempt from many addresses wouldn't match.

Evidence: `images/p06-00` to `p06-10d`, logged in [`../evidence-log.md`](../evidence-log.md). Rule file: [`../../detections/100100-ssh-bruteforce.xml`](../../detections/100100-ssh-bruteforce.xml).
