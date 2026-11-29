import csv
import sys
from collections import Counter
from pathlib import Path

from scapy.all import IP, UDP, IPv6, rdpcap

PROTOCOL_PORTS = {
    "NBNS": 137,
    "LLMNR": 5355,
    "SSDP": 1900,
}


def _extract_source_ip(packet):
    if packet.haslayer(IP):
        src = getattr(packet[IP], "src", None)
        if src:
            return str(src)
    if packet.haslayer(IPv6):
        src = getattr(packet[IPv6], "src", None)
        if src:
            return str(src)
    return None


def count_packets(packets):
    counts = Counter()
    for packet in packets:
        if not packet.haslayer(UDP):
            continue
        src_ip = _extract_source_ip(packet)
        if not src_ip:
            continue

        udp_layer = packet[UDP]
        ports = {getattr(udp_layer, "sport", None), getattr(udp_layer, "dport", None)}

        for protocol, target_port in PROTOCOL_PORTS.items():
            if target_port in ports:
                counts[(protocol, src_ip)] += 1
    return counts


def _write_csv(counts, stream=sys.stdout):
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["protocol", "source_ip", "packet_count"])
    for protocol, src_ip in sorted(counts.keys()):
        writer.writerow([protocol, src_ip, counts[(protocol, src_ip)]])


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("Usage: count_protocols.py <capture_file>", file=sys.stderr)
        return 2

    capture_path = Path(args[0])
    if not capture_path.is_file():
        print(f"Error: capture file not found: {capture_path}", file=sys.stderr)
        return 2

    try:
        packets = rdpcap(str(capture_path))
    except Exception as exc:
        print(f"Unable to read capture {capture_path}: {exc}", file=sys.stderr)
        return 1

    counts = count_packets(packets)
    _write_csv(counts, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
