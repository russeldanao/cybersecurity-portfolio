[← back to lab overview](../../README.md)

# Network Setup

## Objective

Build an isolated host-only network so attacker traffic never touches the home network or the internet, before any VM exists on it.

## Environment

- VMware Workstation Pro 26.0.1.25688693, on a Windows 11 host with virtualization enabled.
- Three virtual networks already present: `VMnet1` (host-only, unused by this lab), `VMnet8` (NAT, used only for package installs), and a new `VMnet2` created for the lab.

## Findings / Baseline

| Network | Type | Subnet | DHCP | Host adapter | Role |
|---|---|---|---|---|---|
| VMnet1 | Host-only | 192.0.2.0/24 | Enabled | 192.0.2.1 | Unused |
| **VMnet2** | **Host-only** | **198.51.100.0/24** | **Enabled** | **198.51.100.1** | **Lab network** |
| VMnet8 | NAT | 203.0.113.0/24 | Enabled | 203.0.113.1 | Package installs only |

A host-only network has no route to the internet by itself. Isolation holds only for VMs attached **exclusively** to VMnet2 — a VM with a second NAT adapter can still reach out on that adapter, which is why the attacker VM (Kali) in this lab was built with a single VMnet2 adapter and nothing else.

## Action / Hardening

1. Confirmed virtualization was enabled before installing VMware.
2. Created `VMnet2` as host-only with DHCP enabled, kept "connect a host virtual adapter" ticked.
3. Left the existing NAT network (`VMnet8`) untouched, used only by VMs that need internet access for updates.
4. Verified the host's own adapters with `ipconfig`.

## Verification

| Check | Expected | Result |
|---|---|---|
| VMnet2 type and subnet | Host-only, 198.51.100.0/24 | Matched |
| DHCP enabled on VMnet2 | Yes | Matched |
| Host virtual adapter connected | 198.51.100.1 | Matched |

![VMnet2 settings](../../images/p01-05-vmnet2-settings.png)

**Limitation:** this confirms the network is *configured* correctly, not that any given VM is isolated — that depends on which adapters each VM is actually given, verified per-VM in later phases.

Evidence: `images/p01-01` to `p01-05`, logged in [`../evidence-log.md`](../evidence-log.md).
