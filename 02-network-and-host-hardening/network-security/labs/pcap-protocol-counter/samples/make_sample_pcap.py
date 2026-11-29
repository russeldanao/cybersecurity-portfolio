"""Generate a synthetic demo capture using RFC 5737 / RFC 3849 addresses only."""
from pathlib import Path

from scapy.all import IP, UDP, Ether, IPv6, Raw, wrpcap

OUT = Path(__file__).with_name("demo.pcap")


def udp4(src, sport, dport):
    return (Ether(src="02:00:00:00:00:01", dst="02:00:00:00:00:02") / IP(src=src, dst="192.0.2.255")
            / UDP(sport=sport, dport=dport) / Raw(b"demo"))


def udp6(src, sport, dport):
    return (Ether(src="02:00:00:00:00:01", dst="02:00:00:00:00:02") / IPv6(src=src, dst="2001:db8::ff")
            / UDP(sport=sport, dport=dport) / Raw(b"demo"))


packets = (
    [udp4("192.0.2.10", 50000, 137) for _ in range(12)]
    + [udp4("192.0.2.11", 50001, 1900) for _ in range(3)]
    + [udp6("2001:db8::10", 50002, 5355) for _ in range(4)]
    + [udp4("192.0.2.12", 50003, 53)]
)
wrpcap(str(OUT), packets)
print(f"wrote {OUT}")

