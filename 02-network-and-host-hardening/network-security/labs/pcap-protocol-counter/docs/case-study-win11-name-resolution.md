# Case study: Windows 11 name-resolution hardening, measured with pcap-protocol-counter

Captured November 2026 on an isolated VMware host-only network.

## Summary

- Disabling LLMNR, NetBIOS over TCP/IP, and SSDP/UPnP on a Windows 11 VM removed all NBNS, LLMNR, and SSDP traffic sent by that VM, in two before/after capture runs.
- Run 1 (default settings): LLMNR 40 to 0 packets, NBNS 15 to 0. The VM sent no SSDP under default settings.
- Run 2 (Network Discovery rules enabled): LLMNR 40 to 0, NBNS 27 to 0, SSDP 12 to 0.
- Counts come from [pcap-protocol-counter](../README.md), filtered to the VM's own addresses so that host-side traffic does not distort the result.

## Threat context

LLMNR (UDP/5355) and the NetBIOS name service, NBNS (UDP/137), are name-resolution fallbacks. On a local network an attacker can answer their queries to capture or relay credentials (MITRE ATT&CK T1557.001). SSDP (UDP/1900) is UPnP device discovery; it exposes devices and can be abused for reflection and amplification. Disabling these protocols removes the exposure at the source. This lab measures whether the VM actually stops emitting them.

## Environment

| Item | Value |
|------|-------|
| Hypervisor | VMware Workstation Pro |
| Target | Windows 11 VM (Win11-Lab01) |
| Network | Isolated host-only network (VMnet1) |
| Capture point | Wireshark 4.6.9 on the host's VMnet1 adapter, no capture filter |
| Analysis | pcap-protocol-counter (this repository) |
| Reset point | VM snapshot `pre-hardening`, taken before any change |

## Method

1. Snapshot the VM and confirm the default state with read-only commands.
2. Run 2 only: enable the Network Discovery firewall rule group and start the Function Discovery services, so that Windows emits SSDP.
3. Restart the VM, sign in, and wait 2 minutes. Capture the baseline on a fixed timeline.
4. Apply the three changes and verify each one.
5. Restart, sign in, wait 2 minutes, and capture the after state on the same timeline.
6. Count each capture with the tool, keep only rows whose source is the VM's own IPv4 or link-local IPv6 address, and compare before and after.

Capture timeline (about 5 minutes, identical for baseline and after):

| Time | Action |
|------|--------|
| 0:00 | Start the capture on the VMnet1 adapter |
| 0:00 to 0:30 | No interaction |
| 0:30 | In the VM, open File Explorer and click Network; leave it open |
| 1:00 | In the VM, run the name-lookup loop below |
| 5:00 | Stop the capture |

The loop looks up five names that do not exist, which makes Windows fall back to LLMNR and NetBIOS name queries:

    foreach ($i in 1..5) { "ping $i"; ping -n 1 "labtest$i" | Out-Null; Start-Sleep -Seconds 5 }

## Changes applied

| Protocol | How it was set | Verified by |
|----------|----------------|-------------|
| NetBIOS over TCP/IP | CIM method `SetTcpipNetbios` with option 2 (GUI: adapter, IPv4, Advanced, WINS tab) | `TcpipNetbiosOptions` reads 2 |
| LLMNR | Registry value `EnableMulticast` = 0 under `HKLM\SOFTWARE\Policies\Microsoft\Windows NT\DNSClient` (Group Policy: Computer Configuration > Administrative Templates > Network > DNS Client > Turn off multicast name resolution = Enabled) | Value reads 0 |
| SSDP and UPnP | Services `UPnP Device Host` and `SSDP Discovery` stopped and set to Disabled | Both `Stopped` and `Disabled` |

Run 2 baseline condition: the Network Discovery firewall rule group was enabled and the Function Discovery services (`fdPHost`, `FDResPub`) were Automatic and running. This was set before the baseline capture and left unchanged for the after capture. The adapter's network profile read Public, with the discovery rules enabled for Public as well.

## Results

Packets sent by the VM, counted by pcap-protocol-counter:

Run 1, default settings:

| Protocol | Before | After |
|----------|--------|-------|
| LLMNR | 40 | 0 |
| NBNS | 15 | 0 |
| SSDP | 0 | 0 |

Run 2, Network Discovery rules enabled:

| Protocol | Before | After |
|----------|--------|-------|
| LLMNR | 40 | 0 |
| NBNS | 27 | 0 |
| SSDP | 12 | 0 |

Each LLMNR baseline was 20 IPv4 plus 20 IPv6 packets. The run 2 SSDP baseline was 6 IPv4 plus 6 IPv6 packets. NBNS runs over IPv4 only. The totals are in `results-run1.csv` and `results-run2.csv` in this folder.

Validity checks:

- **The VM had an address throughout:** each of the four captures contains 292 to 417 IPv4 packets sent by the VM, the first within 0 to 20 seconds. The IPv4 zeros after hardening therefore reflect disabled protocols, not a missing address.
- **Equal windows:** the run 2 captures lasted 337 s (baseline, 412 packets) and 412 s (after, 399 packets). Recounting only the first 300 s of all four captures gives identical totals, because all of the VM's tracked traffic happened in the first 300 s.
- **Host traffic is excluded:** the host's own VMnet1 address also sends LLMNR and SSDP, and its volume differs between captures. Filtering to the VM's addresses removes that noise.

## Interpretation

- In both runs the VM stopped sending LLMNR and NBNS once those protocols were disabled, and the counts went to zero.
- Under default settings the VM sent no SSDP in this lab. It appeared only after the Network Discovery rules were enabled (run 2), and it stopped after the SSDP Discovery and UPnP Device Host services were disabled. Because the discovery rules and Function Discovery services were unchanged between the run 2 captures, the drop is consistent with disabling those two services.
- The claim is presence versus absence, not magnitude. NBNS counts differed between runs (15 and 27), so exact packet counts are not reproducible, while the drop to zero was.

## Limitations

- One VM and two runs, with one capture per state. This shows the effect in this lab and is not a statistical result.
- The tool counts queries and responses together and does not parse payloads. It measures traffic emitted, not whether an attack would have succeeded.
- Host-side traffic on VMnet1 is not controlled. Results are filtered to the VM's addresses, which assumes the VM kept the same addresses across captures.
- Timing was manual (a stopwatch), and run 2's capture lengths differed by 75 s. The 300 s recount shows this did not change the results.
- SSDP was only observable with Network Discovery enabled, which is not the default in this lab.

## Detection takeaways

- Wireshark display filter for all three: `nbns || llmnr || ssdp`.
- A host that queries LLMNR or NBNS for names that do not resolve is normal Windows behavior. The attacker signature is a different host answering those queries, which this tool does not yet separate from queries (planned as a future extension).
- Mitigation priority: disable LLMNR and NetBIOS over TCP/IP everywhere through policy, and disable SSDP and UPnP on hosts that do not need discovery.

## Rollback

The VM was reverted to the `pre-hardening` snapshot after testing, and a read-back confirmed the original values: NetBIOS option back to its default, no `EnableMulticast` value, and both services on Manual.

## Reproduce

    python count_protocols.py win11-baseline.pcapng
    python count_protocols.py win11-after.pcapng
    python compare_counts.py baseline-vm.csv after-vm.csv

Before comparing, keep only the rows whose `source_ip` is one of the VM's own addresses (`ipconfig` inside the VM shows them), and save them as `baseline-vm.csv` and `after-vm.csv`. Raw captures stay outside the repository.

## Related

The companion lab [Name Resolution and Discovery](../../name-resolution-and-discovery/README.md) documents the hardening steps and evidence for the same protocols. The two labs used separate captures and count differently, so their absolute numbers are not comparable. This case study counts every NBNS, LLMNR, and SSDP packet the VM sent during a fixed five-minute capture, IPv4 and IPv6 together, queries and responses included. The result they share is that NetBIOS and LLMNR traffic falls to zero once disabled.
