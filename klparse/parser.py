"""Parser for KOLUNTHULOG KL-3 export files. The rules come from FORMAT-SPEC.md."""
from __future__ import annotations

import csv
import re
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from .checksum import kl3_checksum, split_body_and_checksum
from .models import FileResult, Record, Reject

NUMBER = re.compile(r"[0-9]+([.,][0-9]+)?")
TOKEN = re.compile(r"[0-9]{4}")
GROWER = re.compile(r"[Gg][0-9]{4}")
TIME = re.compile(r"([01][0-9]|2[0-3]):[0-5][0-9]")
LEAF_NAMES = {"C": "clonal", "S": "seedling"}

CENT = Decimal("0.01")
KG_PER_POUND = Decimal("0.4536")
KG_RANGE = (Decimal("0.50"), Decimal("120.00"))
FLC_RANGES = {"C": (Decimal("40.0"), Decimal("95.0")), "S": (Decimal("30.0"), Decimal("90.0"))}
MOISTURE_RANGE = (Decimal("0.5"), Decimal("20.0"))


def load_growers(path: str | Path) -> dict[str, str]:
    """Read growers.csv and return {grower_code: status}."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        return {row["grower_code"].strip().upper(): row["status"].strip() for row in csv.DictReader(f)}


def parse_date(text: str) -> str:
    """Turn '14-11-2026' or '2026/11/14' into '2026-11-14'. Raise ValueError otherwise."""
    for pattern in ("%d-%m-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(text, pattern).date().isoformat()
        except ValueError:
            pass
    raise ValueError(f"unknown date format: {text!r}")


def to_decimal(text: str) -> Decimal:
    """Turn '12.40' or '12,40' into Decimal('12.40'). Raise ValueError for anything else."""
    if not NUMBER.fullmatch(text):
        raise ValueError(f"not a number: {text!r}")
    return Decimal(text.replace(",", "."))


def check_record(line: str, result: FileResult, line_no: int,
                 growers: dict[str, str], seen_tokens: set[str]) -> tuple[str | None, Record | None]:
    """Apply the rules of spec section 7 in order. Return (reason, None) or (None, record)."""
    fields = line.split("|")
    if len(fields) != 9:
        return "malformed", None

    body, checksum = split_body_and_checksum(line)
    if checksum.upper() != kl3_checksum(body):
        return "bad_checksum", None

    _, token, grower, time, quantity, flc_text, moisture_text, leaf, _ = fields
    if not (TOKEN.fullmatch(token) and GROWER.fullmatch(grower)
            and TIME.fullmatch(time) and leaf in LEAF_NAMES):
        return "malformed", None
    try:
        kg, flc, moisture = (to_decimal(t) for t in (quantity, flc_text, moisture_text))
    except ValueError:
        return "malformed", None

    if token in seen_tokens:
        return "duplicate_token", None
    seen_tokens.add(token)

    grower = grower.upper()
    if grower not in growers:
        return "unknown_grower", None
    if growers[grower] == "left":
        return "inactive_grower", None

    if result.unit == "LB":
        kg = (kg * KG_PER_POUND).quantize(CENT, rounding=ROUND_HALF_UP)
    if not KG_RANGE[0] <= kg <= KG_RANGE[1]:
        return "qty_out_of_range", None
    low, high = FLC_RANGES[leaf]
    if not low <= flc <= high:
        return "flc_out_of_range", None
    if not MOISTURE_RANGE[0] <= moisture <= MOISTURE_RANGE[1]:
        return "moisture_out_of_range", None

    return None, Record(
        centre_id=result.centre_id, date=result.date, shift=result.shift, token=token,
        grower_code=grower, time=time, kg=kg.quantize(CENT, rounding=ROUND_HALF_UP),
        flc=flc, moisture=moisture, leaf=LEAF_NAMES[leaf],
        source_file=result.source_file, line_no=line_no)


def parse_file(path: str | Path, growers: dict[str, str]) -> FileResult:
    """Parse one .kl3 file and validate every record against the spec."""
    path = Path(path)
    result = FileResult(source_file=path.name)
    accepted: dict[str, tuple[Record, str]] = {}  # token -> (record, original line)
    seen_tokens: set[str] = set()
    record_lines = 0
    end_count = None

    # Read one line at a time, so a large file is never held in memory as a whole.
    # utf-8-sig drops a byte order mark if there is one.
    with open(path, encoding="utf-8-sig", errors="replace", newline="\n") as f:
        for line_no, raw in enumerate(f, start=1):
            line = raw.strip(" \r\n")
            if not line:
                continue

            if line.startswith("#"):
                key, *values = line.split()
                if key == "#CENTRE" and values:
                    result.centre_id = values[0]
                elif key == "#DATE" and values:
                    result.date = parse_date(values[0])
                elif key == "#SHIFT" and values:
                    result.shift = values[0]
                elif key == "#UNIT" and values:
                    result.unit = values[0]
                elif key == "#END":
                    end_count = values[0] if values else ""
                continue

            kind = line.split("|", 1)[0]
            if kind == "R":
                record_lines += 1
                reason, record = check_record(line, result, line_no, growers, seen_tokens)
                if reason:
                    result.rejects.append(Reject(path.name, line_no, reason, line))
                else:
                    accepted[record.token] = (record, line)
            elif kind == "X":
                fields = line.split("|")
                token = fields[1] if len(fields) > 1 else ""
                if token in accepted:
                    record, original = accepted.pop(token)
                    result.rejects.append(Reject(path.name, record.line_no, "cancelled", original))
            elif "|" in line:
                result.ignored_lines += 1

    result.records = [record for record, _ in accepted.values()]
    result.rejects.sort(key=lambda reject: reject.line_no)
    result.truncated = end_count is None
    result.count_mismatch = end_count is not None and end_count != f"{record_lines:04d}"
    return result
