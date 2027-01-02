"""One small .kl3 file per rule. Run: python -m unittest discover -s tests -v"""
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from klparse import kl3_checksum, parse_file

GROWERS = {"G0001": "active", "G0002": "left"}


def bag(token="0001", grower="G0001", qty="10.00", flc="70.0", moisture="3.0", leaf="C"):
    body = f"R|{token}|{grower}|10:00|{qty}|{flc}|{moisture}|{leaf}"
    return f"{body}|{kl3_checksum(body)}"


def parse(lines, unit="KG", date="14-11-2026", end=True, encoding="ascii", newline="\n"):
    text = ["#KL3 2.1", "#CENTRE C01 TEST", f"#DATE {date}", "#SHIFT M", f"#UNIT {unit}", *lines]
    if end:
        text.append(f"#END {sum(line.startswith('R|') for line in lines):04d}")
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "test.kl3"
        path.write_bytes((newline.join(text) + newline).encode(encoding))
        return parse_file(path, GROWERS)


class RuleTests(unittest.TestCase):
    def reasons(self, result):
        return [reject.reason for reject in result.rejects]

    def test_comma_decimals(self):
        record = parse([bag(qty="12,40", flc="70,5", moisture="3,2")]).records[0]
        self.assertEqual((record.kg, record.flc, record.moisture),
                         (Decimal("12.40"), Decimal("70.5"), Decimal("3.2")))

    def test_pounds_are_converted_before_range_check(self):
        result = parse([bag(qty="200.00")], unit="LB")
        self.assertEqual(result.records[0].kg, Decimal("90.72"))

    def test_byte_order_mark_and_windows_line_endings(self):
        result = parse([bag()], encoding="utf-8-sig", newline="\r\n")
        self.assertEqual((result.centre_id, len(result.records), result.truncated), ("C01", 1, False))

    def test_old_date_format(self):
        self.assertEqual(parse([bag()], date="2026/11/14").date, "2026-11-14")

    def test_lower_case_grower_code(self):
        self.assertEqual(parse([bag(grower="g0001")]).records[0].grower_code, "G0001")

    def test_cancelled_bag(self):
        result = parse([bag(), "X|0001|WRONG CODE"])
        self.assertEqual(result.records, [])
        self.assertEqual(self.reasons(result), ["cancelled"])
        self.assertEqual(result.rejects[0].line_no, 6)

    def test_duplicate_token_keeps_first(self):
        result = parse([bag(qty="10.00"), bag(qty="20.00")])
        self.assertEqual([r.kg for r in result.records], [Decimal("10.00")])
        self.assertEqual(self.reasons(result), ["duplicate_token"])

    def test_file_without_end_line_is_truncated(self):
        result = parse([bag()], end=False)
        self.assertTrue(result.truncated)
        self.assertEqual(len(result.records), 1)

    def test_changed_digit_is_bad_checksum(self):
        damaged = bag(flc="70.0").replace("70.0", "71.0")
        self.assertEqual(self.reasons(parse([damaged])), ["bad_checksum"])

    def test_flc_limits_depend_on_leaf_type(self):
        result = parse([bag("0001", flc="95.0"), bag("0002", flc="92.0", leaf="S")])
        self.assertEqual(len(result.records), 1)
        self.assertEqual(self.reasons(result), ["flc_out_of_range"])

    def test_inactive_and_unknown_growers(self):
        result = parse([bag("0001", grower="G0002"), bag("0002", grower="G9999")])
        self.assertEqual(self.reasons(result), ["inactive_grower", "unknown_grower"])


if __name__ == "__main__":
    unittest.main()
