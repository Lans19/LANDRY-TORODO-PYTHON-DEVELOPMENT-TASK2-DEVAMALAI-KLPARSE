"""Command-line entry point:  python -m klparse EXPORTS_DIR --growers growers.csv --out out"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path

from .models import REJECT_REASONS
from .parser import load_growers, parse_file


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="klparse", description="Parse KL-3 analyser export files.")
    p.add_argument("exports_dir", type=Path, help="folder that contains the .kl3 files")
    p.add_argument("--growers", type=Path, required=True, help="path to growers.csv")
    p.add_argument("--out", type=Path, default=Path("out"), help="output folder (created if missing)")
    return p


def run(exports_dir: Path, growers_path: Path, out_dir: Path) -> int:
    """Parse every .kl3 file in exports_dir and write the three output files.

    Return 0 on success. Return 1, with a one-line message, if an input is
    missing or cannot be read.
    """
    if not exports_dir.is_dir():
        print(f"Error: exports folder not found: {exports_dir}", file=sys.stderr)
        return 1
    if not growers_path.is_file():
        print(f"Error: growers file not found: {growers_path}", file=sys.stderr)
        return 1

    try:
        growers = load_growers(growers_path)
        results = [parse_file(path, growers) for path in sorted(exports_dir.glob("*.kl3"))]

        records = sorted((rec for res in results for rec in res.records),
                         key=lambda r: (r.centre_id, r.date, r.shift != "M", r.token))
        rejects = sorted((rej for res in results for rej in res.rejects),
                         key=lambda r: (r.source_file, r.line_no))
        counts = Counter(rej.reason for rej in rejects)
        summary = {
            "files_read": len(results),
            "records_accepted": len(records),
            "kg_accepted": float(round(sum((r.kg for r in records), Decimal("0")), 2)),
            "rejected": {reason: counts[reason] for reason in REJECT_REASONS},
            "ignored_lines": sum(res.ignored_lines for res in results),
            "truncated_files": [res.source_file for res in results if res.truncated],
            "count_mismatch_files": [res.source_file for res in results if res.count_mismatch],
        }

        out_dir.mkdir(parents=True, exist_ok=True)
        with open(out_dir / "collections.jsonl", "w", encoding="utf-8", newline="\n") as f:
            for record in records:
                f.write(json.dumps(record.to_json_dict()) + "\n")
        with open(out_dir / "rejects.csv", "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["source_file", "line_no", "reason", "raw_line"])
            writer.writerows(rej.to_row() for rej in rejects)
        (out_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, KeyError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(json.dumps(summary, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    return run(args.exports_dir, args.growers, args.out)


if __name__ == "__main__":
    sys.exit(main())
