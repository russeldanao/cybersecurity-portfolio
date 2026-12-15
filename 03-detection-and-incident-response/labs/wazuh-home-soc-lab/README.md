# Wazuh Home SOC Lab 
![Wazuh Home SOC Lab](images/banner.png)

A self-built detection lab: Wazuh SIEM monitoring a real endpoint, attacked from an isolated Kali VM, with the detection gaps it exposed closed by a custom correlation rule I wrote and tested myself.

**Skills demonstrated:** SIEM deployment and hardening (Wazuh) · network segmentation (VMware host-only networking) · attack simulation (Hydra, Nmap) · detection engineering (custom Wazuh rules, `wazuh-logtest` validation) · file integrity monitoring · incident handling (a real credential exposure, rotated and documented) · MITRE ATT&CK mapping · evidence handling and sanitization for public release.

> **A note on realism, read this first:** this is a home lab, not a production SOC — one manager, one endpoint, one attacker VM, all on a single host-only network. Every finding below is scoped to that. Where a result would behave differently at real SOC scale (more agents, more noise, tuned thresholds), I've said so rather than overclaiming.

---

## Contents

- [Architecture overview](#architecture-overview)
- [Lab topology](#lab-topology)
- [Deployment and agent onboarding](#deployment-and-agent-onboarding)
- [Alert validation and attack simulation](#alert-validation-and-attack-simulation)
- [Detection engineering: closing the gap](#detection-engineering-closing-the-gap)
- [Lessons learned](#lessons-learned)
- [Repository layout](#repository-layout)
- [A note on sanitization](#a-note-on-sanitization)

---

## Architecture overview

| Component | Choice | Why |
|---|---|---|
| Hypervisor | VMware Workstation Pro | Full control over virtual networking, needed for real isolation |
| SIEM | Wazuh 4.14.11 (manager + indexer + dashboard, single node) | Open-source, agent-based, realistic rule/correlation engine |
| Monitored host | Ubuntu 24.04 LTS, one Wazuh agent | Keeps the attack surface and the evidence small and legible |
| Attacker | Kali Linux, single network adapter, no internet route | Attack traffic is real, but it never leaves the lab |
| Detections exercised | Default Wazuh ruleset, real-time FIM, one custom correlation rule | Covers "what ships by default" vs. "what I had to build" |

Three network segments, each with one job:

| Network | Type | Role |
|---|---|---|
| Lab network | Host-only (VMware `VMnet2`) | Where the attack happens — Kali, the endpoint, and the Wazuh server all live here |
| NAT network | NAT (VMware `VMnet8`) | Package installs only. The attacker VM is never given this adapter |
| Unused segment | Host-only (VMware `VMnet1`) | Pre-existing, not used by this lab |

## Lab topology

```mermaid
flowchart LR
    subgraph NAT["NAT network — updates only"]
        internet(["Internet"])
    end

    subgraph LAB["Lab network — host-only, isolated"]
        kali["Kali<br/>attacker<br/><i>no NAT adapter</i>"]
        server["wazuh-server<br/>manager + indexer + dashboard<br/>static address"]
        endpoint["ubuntu-endpoint<br/>monitored agent 001<br/>DHCP address"]

        kali -- "Nmap scans<br/>Hydra SSH brute force" --> endpoint
        endpoint -- "agent telemetry<br/>:1514 / :1515" --> server
    end

    server -. "package installs only" .-> internet
    endpoint -. "package installs only" .-> internet
```

Real addresses are RFC1918 private ranges on an isolated network. Documentation in this repo uses RFC 5737 documentation ranges instead (`198.51.100.0/24` for the lab network) — see [A note on sanitization](#a-note-on-sanitization) for why the screenshots themselves still show the real private addresses.

## Deployment and agent onboarding

Built bottom-up so every later VM starts from the same known-good state:

1. **Network setup** — isolated host-only network, verified before any VM touched it. → [`docs/phase-notes/01-network-setup.md`](docs/phase-notes/01-network-setup.md)
2. **Base VM** — one patched, snapshotted Ubuntu image cloned for every machine below. → [`docs/phase-notes/02-base-vm.md`](docs/phase-notes/02-base-vm.md)
3. **Wazuh SIEM** — manager built from the base clone, static-addressed, installed, and the installer-generated admin password replaced through a hidden prompt rather than the web UI (which broke and had to be rebuilt once — documented, not hidden). → [`docs/phase-notes/03-wazuh-siem.md`](docs/phase-notes/03-wazuh-siem.md)
4. **Endpoint and agent enrollment** — cloned, enrolled, and *proven* connected: a locally "running" agent service turned out not to be sufficient evidence of real connectivity after a manager reinstall, so connectivity was re-verified from the manager's own authoritative timestamps instead. → [`docs/phase-notes/04-endpoint-enrollment.md`](docs/phase-notes/04-endpoint-enrollment.md)

## Alert validation and attack simulation

**SSH brute force (Hydra → endpoint).** Every failed login was correctly logged by Wazuh (`5760`/`5503`, level 5) — but four failures in two seconds never escalated past that under the default ruleset. That gap, found here, is what the custom rule below exists to close.

**Port scanning (Nmap → both hosts).** Results matched each host's own listening-port list exactly. More importantly: **a full version-detection scan produced zero Wazuh alerts**, confirmed three separate ways with a positive control proving the check itself worked. A SYN scan leaves nothing in host logs at all — it never completes the TCP handshake.

→ Full detail, evidence, and the real incident this phase produced: [`docs/phase-notes/05-ssh-bruteforce.md`](docs/phase-notes/05-ssh-bruteforce.md) · [`docs/incident-report.md`](docs/incident-report.md)

## Detection engineering: closing the gap

Three things, in order: establish the baseline, turn on file integrity monitoring, then write and validate one rule against the exact gap found above.

- **File integrity monitoring:** add/modify/delete on a watched directory each produced the correct syscheck alert within ~1 second, mapped to MITRE T1070.004 / T1485 / T1565.001.
- **Custom rule** ([`detections/100100-ssh-bruteforce.xml`](detections/100100-ssh-bruteforce.xml)): 4+ SSH failures from one source in 60 seconds now escalate to **level 10** instead of staying at level 5. Validated in three stages before being trusted — config check → `wazuh-logtest` simulation → live re-run of the real attack from Kali — not just written and assumed to work.

```xml
<rule id="100100" level="10" frequency="4" timeframe="60">
  <if_matched_sid>5760</if_matched_sid>
  <same_source_ip />
  <description>4+ SSH authentication failures from the same source IP within 60s (possible brute force)</description>
  <mitre><id>T1110</id></mitre>
</rule>
```

**What this rule does *not* do** — stated explicitly, because a detection's blind spots matter as much as its catch: it alerts, it doesn't block; a slower attack under the threshold gets through; it only sees SSH auth failures, so it wouldn't have caught the Nmap scans; it evaluates one source IP at a time, not a distributed attempt.

→ Full detail and evidence: [`docs/phase-notes/06-detection-engineering.md`](docs/phase-notes/06-detection-engineering.md)

For Sysmon-based Windows detection rules (a different host, different telemetry, same engineering discipline), see [`../../sysmon-wazuh-detection/`](../../sysmon-wazuh-detection/).

## Lessons learned

1. **A running agent service isn't proof of a connected agent.** After a manager reinstall, the endpoint's agent stayed "active (running)" locally while its actual enrollment needed re-verifying against the manager's own timestamps — the local state and the manager's view of the world aren't the same claim.
2. **A fast brute force can hide inside "normal" severity.** Four failures in two seconds logged correctly but never escalated under Wazuh's default ruleset — the attack succeeded at the logging layer and failed at the alerting layer, and only writing a rule against the specific gap closed it.
3. **A port scan can be invisible by design, not by misconfiguration.** A SYN scan never completes a TCP handshake, so there's nothing for host-level logs to see — catching it needs a different data source (network-level logging), not a better host rule.
4. **Generated and exposed credentials are compromised the moment they're displayed**, regardless of who saw them. Both the Wazuh installer's printed admin password and a brute-forced SSH password were treated this way: changed immediately, through a method (`read -s`) that never displays the replacement either.
5. **Evidence discipline is a separate skill from the technical work**, and a real one: every claim in this repo traces to a logged, redacted screenshot, and the audit process itself (catching a mis-cropped password box, an unredacted SSH host-key fingerprint, a leftover Windows file path) is documented rather than quietly fixed.

## Repository layout

```
wazuh-home-soc-lab/
├── README.md                     — this file
├── images/                       — all screenshots, flat (unique p0N-xx IDs)
├── docs/
│   ├── evidence-log.md           — one row per screenshot: what it shows, what was redacted
│   ├── incident-report.md        — the credential-exposure incident, full timeline and root cause
│   └── phase-notes/              — one file per build phase (objective → environment → findings → action → verification)
└── detections/
    └── 100100-ssh-bruteforce.xml — the custom Wazuh rule, as a standalone file
```

## A note on sanitization

- **IP addresses in text** (this README, the phase notes, the incident report, the evidence log) use RFC 5737 documentation ranges: `198.51.100.0/24` for the lab network, `203.0.113.0/24` for the NAT network, `192.0.2.0/24` for the unused segment.
- **IP addresses in the 118 screenshots were left as captured** (real RFC1918 private addresses). These are non-routable and, alone, don't identify anything outside this lab. What *does* identify something — MAC addresses, SSH host-key fingerprints, the generated/brute-forced passwords, Windows usernames and file paths — was located by OCR across every image plus a manual visual pass, and redacted with solid boxes. One image (`p05-09`) intentionally shows a password being rejected, to prove rotation worked; the password itself is boxed.
- No raw packet captures, VM disk images, or credential files are in this repository.
- Full redaction-by-image detail is in [`docs/evidence-log.md`](docs/evidence-log.md).
