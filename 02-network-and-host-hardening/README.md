# Network & Host Hardening

Network and endpoint study guides, with lab procedures intended for safe local reruns. Historical results and evidence are not treated as verified.

## Contents

- [Computer Networks](computer-networks/README.md)
- [Name Resolution and Discovery lab study guide](network-security/labs/name-resolution-and-discovery/README.md) Study guide and lab procedures covering NBNS, LLMNR, and SSDP (`name-resolution-and-discovery/`)
- [PCAP Protocol Counter](network-security/labs/pcap-protocol-counter/README.md): Python/Scapy tool that counts NBNS, LLMNR, and SSDP per source IP and compares before/after captures; unit-tested, with CI and a case study
- [Wireless assessment lab](network-security/labs/wireless-assessment/README.md)
- [Cryptography and data integrity lab pathway](network-security/labs/cryptography-and-integrity/README.md)
- [Network security notes](network-security/notes/)
- [Network security study guides](network-security/study-guides/overview.md)
- [Sanitization policy](../docs/sanitization-policy.md)

## Planned Work

- Re-run a **Windows 11 baseline** and document configuration verification (`windows-network-hardening/`).
- Re-run **Wireshark checks** for NBNS, LLMNR, SSDP, and DHCP using sanitized lab data.

## Usage & Scope

Use the lab study template for new or re-run entries, and keep all testing strictly within systems and networks you own or are explicitly authorized to assess.
