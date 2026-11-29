#!/usr/bin/env python3
"""Compare two count_protocols CSV files (before/after) per protocol.

Usage:  python3 compare_counts.py <before.csv> <after.csv>
Output: CSV (protocol,before,after,change) on stdout, totals across all sources.
Exit codes: 0 success, 1 read/parse error, 2 usage error or missing file.
"""
import csv
import sys
from collections import Counter
from pathlib import Path


def load_totals(path):
    totals = Counter()
    with open(path, newline="") as handle:
        for row in csv.DictReader(handle):
            totals[row["protocol"]] += int(row["packet_count"])
    return totals


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 2:
        print("Usage: compare_counts.py <before.csv> <after.csv>", file=sys.stderr)
        return 2
    for arg in args:
        if not Path(arg).is_file():
            print(f"Error: file not found: {arg}", file=sys.stderr)
            return 2
    try:
        before, after = load_totals(args[0]), load_totals(args[1])
    except (KeyError, ValueError, csv.Error, OSError) as exc:
        print(f"Unable to read counts: {exc}", file=sys.stderr)
        return 1
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["protocol", "before", "after", "change"])
    for protocol in sorted(set(before) | set(after)):
        writer.writerow(
            [protocol, before[protocol], after[protocol],
             after[protocol] - before[protocol]]
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
