import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from compare_counts import main

HEADER = "protocol,source_ip,packet_count\n"


def run(args):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(args)
    return code, out.getvalue(), err.getvalue()


class CompareCountsTests(unittest.TestCase):
    def test_reports_change_per_protocol(self):
        with tempfile.TemporaryDirectory() as d:
            before, after = Path(d) / "before.csv", Path(d) / "after.csv"
            before.write_text(
                HEADER + "LLMNR,192.0.2.10,8\nNBNS,192.0.2.10,5\nSSDP,192.0.2.11,3\n"
            )
            after.write_text(HEADER + "NBNS,192.0.2.10,5\nSSDP,192.0.2.11,1\n")
            code, out, _ = run([str(before), str(after)])
        self.assertEqual(code, 0)
        self.assertEqual(
            out,
            "protocol,before,after,change\nLLMNR,8,0,-8\nNBNS,5,5,0\nSSDP,3,1,-2\n",
        )

    def test_usage_and_missing_file_return_2(self):
        self.assertEqual(run([])[0], 2)
        with tempfile.TemporaryDirectory() as d:
            code, out, err = run([str(Path(d) / "a.csv"), str(Path(d) / "b.csv")])
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("not found", err)

    def test_bad_header_returns_1(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "bad.csv"
            bad.write_text("a,b\n1,2\n")
            code, out, err = run([str(bad), str(bad)])
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("Unable to read counts", err)


if __name__ == "__main__":
    unittest.main()
