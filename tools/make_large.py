"""Make a file about 100 times larger than the largest export.

Usage (from the repository folder):  python tools/make_large.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from klparse import kl3_checksum, load_growers, parse_file  # noqa: E402

largest = max((ROOT / "exports").glob("*.kl3"), key=lambda p: p.stat().st_size)
lines = [l.strip(" \r\n") for l in largest.read_text(encoding="utf-8-sig").split("\n")]
valid = [lines[r.line_no - 1] for r in parse_file(largest, load_growers(ROOT / "growers.csv")).records]
count = min(100 * sum(l.startswith("R|") for l in lines), 9999)  # tokens have 4 digits

output = [l for l in lines if l.startswith("#") and not l.startswith("#END")]
for i in range(count):
    fields = valid[i % len(valid)].split("|")[:-1]
    fields[1] = f"{i + 1:04d}"  # a new token, so it is not a duplicate
    body = "|".join(fields)
    output.append(f"{body}|{kl3_checksum(body)}")
output.append(f"#END {count:04d}")

target = ROOT / "large" / "large.kl3"
target.parent.mkdir(exist_ok=True)
target.write_text("\n".join(output) + "\n", encoding="ascii", newline="\n")
print(f"Source: {largest.name} ({largest.stat().st_size:,} bytes)")
print(f"Made:   large/large.kl3 ({target.stat().st_size:,} bytes, {count} records)")