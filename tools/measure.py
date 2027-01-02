"""Measure time and memory of parse_file() on large/large.kl3, then profile it.

Usage (from the repository folder):  python tools/measure.py
"""
import cProfile
import pstats
import sys
import time
import tracemalloc
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from klparse import load_growers, parse_file  # noqa: E402

growers = load_growers(ROOT / "growers.csv")
large = ROOT / "large" / "large.kl3"

times = []
for _ in range(15):
    start = time.perf_counter()
    result = parse_file(large, growers)
    times.append(time.perf_counter() - start)
del result

tracemalloc.start()
result = parse_file(large, growers)
kept, peak = tracemalloc.get_traced_memory()
tracemalloc.stop()

print(f"Records accepted: {len(result.records)}")
print(f"Time, median of 15 runs: {sorted(times)[7] * 1000:.1f} ms")
print(f"Peak memory: {peak / 1e6:.2f} MB (of which the returned result: {kept / 1e6:.2f} MB)")

profiler = cProfile.Profile()
profiler.runcall(parse_file, large, growers)
pstats.Stats(profiler, stream=sys.stdout).strip_dirs().sort_stats("tottime").print_stats(6)