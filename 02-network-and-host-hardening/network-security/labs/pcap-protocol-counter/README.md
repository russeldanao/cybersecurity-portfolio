# pcap-protocol-counter

[![pcap-protocol-counter tests](https://github.com/russeldanao/cybersecurity-portfolio/actions/workflows/pcap-protocol-counter.yml/badge.svg)](https://github.com/russeldanao/cybersecurity-portfolio/actions/workflows/pcap-protocol-counter.yml)
![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

Python/Scapy CLI that counts NBNS (UDP/137), LLMNR (UDP/5355), and SSDP (UDP/1900)
packets per source IP in `.pcap`, `.pcapng`, and `.cap` files. Ports are matched on
source or destination port for IPv4 and IPv6 packets. Only counts are output; raw
payloads are never printed.

## Why these protocols

- **LLMNR and NBNS** are Windows name-resolution fallbacks. Attackers on the local
  network can answer them to capture or relay credentials (MITRE ATT&CK T1557.001).
  Mitigation: disable LLMNR via Group Policy and NetBIOS over TCP/IP.
- **SSDP** is UPnP discovery. It exposes devices and can be abused for
  reflection/amplification.

## Setup

Windows (PowerShell):

    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -r requirements.txt

macOS/Linux:

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt

## Quick demo (no real data needed)

    python samples/make_sample_pcap.py
    python count_protocols.py samples/demo.pcap

Output (documentation addresses only):

    protocol,source_ip,packet_count
    LLMNR,2001:db8::10,4
    NBNS,192.0.2.10,12
    SSDP,192.0.2.11,3

## Usage

    python count_protocols.py <capture_file>
    python compare_counts.py <before.csv> <after.csv>

`compare_counts.py` totals each protocol across all sources and reports the change,
for before/after hardening comparisons. Keep real captures outside the repo
(for example `~/LabCaptures`); they are excluded by `.gitignore`.

## Exit codes (both tools)

| Code | Meaning                         |
|------|---------------------------------|
| 0    | Success                         |
| 1    | Capture/CSV read or parse error |
| 2    | Usage error or file not found   |

Errors go to stderr.

## Results at a glance

Packets sent by a Windows 11 VM before and after disabling the protocol (two capture runs, about five minutes each):

| Protocol | Run 1 before / after | Run 2 before / after |
|----------|----------------------|----------------------|
| LLMNR | 40 / 0 | 40 / 0 |
| NBNS | 15 / 0 | 27 / 0 |
| SSDP | none sent | 12 / 0 |

Method, validity checks, and limitations are in the case study below.

## Case study

[Windows 11 name-resolution hardening, before/after](docs/case-study-win11-name-resolution.md)

Companion lab: [Name Resolution and Discovery](../name-resolution-and-discovery/README.md), which documents the hardening steps and evidence for the same protocols.

## Limitations

- A packet whose ports match two tracked protocols (for example 137 and 1900) is
  counted once under each, so totals can exceed the packet count.
- Queries and responses are counted together; payloads are not parsed.
- No timestamps, so rates over time are not reported.

## Tests and CI

    python -m unittest discover -v

11 unit tests use synthetic packets with RFC 5737 / RFC 3849 documentation
addresses. CI runs the tests, `ruff`, and a demo-output check on Linux, macOS,
and Windows.

## Responsible use

Analyze only captures you own or are authorized to inspect.

## License

MIT
