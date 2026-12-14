[← back to lab overview](../../README.md)

# Base VM

## Objective

Build one clean, patched, snapshotted Ubuntu VM to clone for every machine in the lab, so each clone starts from an identical, known-good state.

## Environment

- VM `ubuntu-base`: 2 vCPU, 6 GB RAM, two adapters (NAT for updates, VMnet2 for the lab network).
- Ubuntu Server 24.04.5 LTS, kernel 6.8.0-151-generic, OpenSSH server installed at setup.
- Dummy administrative account (`socadmin`) used throughout, not a personal identity.

## Findings / Baseline

- Both adapters addressed correctly: `203.0.113.128` (NAT) and `198.51.100.128` (VMnet2, temporary DHCP lease before later VMs took static or leased addresses).
- SSH active and reachable from the host over the lab network, not just from inside the guest.
- Tailscale installed for remote administration during setup, then explicitly logged out before cloning — a clone should never carry an authenticated Tailscale session.
- Stayed on Ubuntu 24.04 LTS rather than upgrading to 26.04, since 24.04 was the version confirmed on Wazuh's supported OS list at the time.

## Action / Hardening

1. Installed Ubuntu Server with OpenSSH, patched fully (`apt update && apt upgrade`, 0 pending updates confirmed).
2. Verified SSH reachable from the host's own terminal over the VMnet2 address, not only via loopback inside the guest — an SSH test run from inside the VM to its own address proves nothing about host reachability.
3. Installed and authenticated Tailscale, then logged it out and confirmed the logged-out state survived a reboot.
4. Took a `base-clean-for-cloning` snapshot with a description, to branch every later VM from the same point.

**Mistake caught during this phase:** the hostname, SSH host-key, and machine-ID reset commands (intended for a *clone*) were run on this base VM by mistake. Caught before cloning began; fixed by reverting to the pre-mistake snapshot and redoing the clean snapshot from there, rather than cloning a VM with reset identity markers.

## Verification

| Check | Expected | Result |
|---|---|---|
| SSH active and enabled | Yes | Matched |
| Both adapters addressed | NAT + lab network | Matched |
| Host → VM login over the lab network | Succeeds | Matched |
| System patched | 0 pending updates | Matched |
| Tailscale logged out, survives reboot | Yes | Matched |
| Clean snapshot exists with a description | Yes | Matched |

![Snapshot tree](../../images/p02-18-snapshot-description-added.png)

**Limitations:** OpenSSH/Tailscale versions and provisioned disk size weren't recorded. SSH still allows password login at this stage — key-based auth is a later hardening step, not yet done here.

Evidence: `images/p02-01` to `p02-18`, logged in [`../evidence-log.md`](../evidence-log.md).
