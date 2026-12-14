[← back to lab overview](../../README.md)

# Wazuh SIEM: Build and Credential Hardening

## Objective

Build the Wazuh manager from the base VM, give it a static lab address, size its disk for the full SIEM stack, install Wazuh 4.14.11, and replace the installer-generated admin credential with one that was never displayed on screen.

## Environment

- VM `wazuh-server`, cloned from `base-clean-for-cloning`, raised to 4 vCPU / 8 GB RAM / 60 GB disk.
- Static address `198.51.100.10/24` on the lab network (`ens34`); NAT adapter (`ens33`) kept for package installs only.
- Wazuh 4.14.11 (manager, indexer, dashboard, filebeat).

## Findings / Baseline

- Root filesystem grown online from 19 GiB to 58 GiB usable (`growpart`, `pvresize`, `lvextend -r`) rather than rebuilt, to fit the full stack.
- First `wazuh-install.sh -a` run completed cleanly in ~10 minutes; all five services started. The installer **printed its generated admin password to the terminal**, which is treated as compromised the moment it's displayed, regardless of who saw it.
- The dashboard became unrecoverable after a password change attempted through the web UI (root cause not established). Reverted to a pre-install snapshot and reinstalled from scratch rather than debug a half-broken security index.
- Second install's generated password was replaced using the CLI password tool with a hidden `read -s` prompt, so the replacement value was never echoed to the terminal or shell history — a stronger fix than just changing a password that's already been shown once.

## Action / Hardening

1. Cloned, reset identity (hostname, SSH host keys, account password), grew the disk online, set a static lab address.
2. Verified reachability from the host, not just from inside the guest.
3. Snapshotted before touching the SIEM stack.
4. Ran `wazuh-install.sh -a`; confirmed all three core services and the login page.
5. After the revert and reinstall, changed the admin password via `wazuh-passwords-tool.sh` using a hidden prompt rather than the web UI.

## Verification

| Check | Expected | Result |
|---|---|---|
| Manager / indexer / dashboard services | All `active (running)` | Matched |
| Login page reachable from the host | Yes | Matched |
| Admin password changed without being displayed | Yes, via `read -s` | Matched |

![Wazuh install completing](../../images/p03-15b-install-complete-reinstall.png)

**Limitations:** the web-UI password-change failure was never root-caused, only worked around by reverting. `client.keys` showing one entry on the manager doesn't by itself prove an agent is actively connected after a reinstall — resolved properly in the next phase.

Evidence: `images/p03-01` to `p03-22`, logged in [`../evidence-log.md`](../evidence-log.md).
