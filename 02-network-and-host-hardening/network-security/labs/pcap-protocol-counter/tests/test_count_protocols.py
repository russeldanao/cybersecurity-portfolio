import csv
import io
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from scapy.all import IP, TCP, UDP, Ether, IPv6, PcapWriter, Raw, wrpcap

from count_protocols import count_packets

SCRIPT = Path(__file__).resolve().parents[1] / "count_protocols.py"


def udp_packet(source, sport, dport, ipv6=False):
    network = IPv6(src=source, dst="2001:db8::2") if ipv6 else IP(src=source, dst="192.0.2.2")
    ethernet = Ether(src="02:00:00:00:00:01", dst="02:00:00:00:00:02")
    return ethernet / network / UDP(sport=sport, dport=dport) / Raw(load=b"synthetic")


class CountPacketsTests(unittest.TestCase):
    def test_counts_ipv4_and_ipv6_source_and_destination_port_matches(self):
        packets = [
            udp_packet("192.0.2.10", 12345, 137),
            udp_packet("2001:db8::10", 5355, 40000, ipv6=True),
            udp_packet("192.0.2.11", 1900, 1900),
        ]

        self.assertEqual(
            count_packets(packets),
            Counter(
                {
                    ("NBNS", "192.0.2.10"): 1,
                    ("LLMNR", "2001:db8::10"): 1,
                    ("SSDP", "192.0.2.11"): 1,
                }
            ),
        )

    def test_ignores_non_udp_and_packets_without_ip_source(self):
        packets = [
            Ether(src="02:00:00:00:00:01", dst="02:00:00:00:00:02")
            / IP(src="192.0.2.10", dst="192.0.2.2")
            / TCP(sport=137, dport=80),
            Ether(src="02:00:00:00:00:01", dst="02:00:00:00:00:02") / UDP(sport=137, dport=80),
        ]

        self.assertEqual(count_packets(packets), Counter())

    def test_one_packet_is_counted_once_for_same_protocol(self):
        packet = udp_packet("192.0.2.10", 137, 137)

        self.assertEqual(count_packets([packet]), Counter({("NBNS", "192.0.2.10"): 1}))

    def test_packet_matching_two_registered_ports_is_in_both_groups(self):
        packet = udp_packet("192.0.2.10", 137, 1900)

        self.assertEqual(
            count_packets([packet]),
            Counter(
                {
                    ("NBNS", "192.0.2.10"): 1,
                    ("SSDP", "192.0.2.10"): 1,
                }
            ),
        )


class CommandLineTests(unittest.TestCase):
    def run_script(self, capture_path):
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(capture_path)],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_emits_sorted_csv_without_packet_payloads(self):
        packets = [
            udp_packet("192.0.2.20", 12345, 5355),
            udp_packet("192.0.2.10", 12345, 137),
            udp_packet("192.0.2.10", 12345, 137),
        ]

        with tempfile.TemporaryDirectory() as directory:
            capture_path = Path(directory) / "synthetic.pcap"
            wrpcap(str(capture_path), packets)
            result = self.run_script(capture_path)

        self.assertEqual(result.returncode, 0, result.stderr)
        rows = list(csv.reader(io.StringIO(result.stdout)))
        self.assertEqual(
            rows,
            [
                ["protocol", "source_ip", "packet_count"],
                ["LLMNR", "192.0.2.20", "1"],
                ["NBNS", "192.0.2.10", "2"],
            ],
        )
        self.assertNotIn("synthetic", result.stdout)

    def test_empty_capture_emits_header_only(self):
        with tempfile.TemporaryDirectory() as directory:
            capture_path = Path(directory) / "empty.pcap"
            with PcapWriter(str(capture_path), linktype=1):
                pass
            result = self.run_script(capture_path)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "protocol,source_ip,packet_count\n")

    def test_missing_capture_returns_argument_error(self):
        with tempfile.TemporaryDirectory() as directory:
            capture_path = Path(directory) / "missing.pcap"
            result = self.run_script(capture_path)

        self.assertEqual(result.returncode, 2)
        self.assertIn("capture file not found", result.stderr)

    def test_invalid_capture_returns_read_error(self):
        with tempfile.TemporaryDirectory() as directory:
            capture_path = Path(directory) / "invalid.pcap"
            capture_path.write_bytes(b"not a packet capture")
            result = self.run_script(capture_path)

        self.assertEqual(result.returncode, 1)
        self.assertIn("Unable to read capture", result.stderr)


if __name__ == "__main__":
    unittest.main()
