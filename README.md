# LANDRY-TORODO-PYTHON-DEVELOPMENT-TASK2-DEVAMALAI-KLPARSE

# Task 2: Data File Parser Package and CLI

`klparse` reads KL-3 leaf-scale export files, checks every bag line against `FORMAT-SPEC.md`, and writes the accepted bags, the rejected lines and a summary. It needs Python 3.9 or newer and no extra packages. On Mac or Linux, type `python3` instead of `py`.

## Command and output

```
py -m klparse exports --growers growers.csv --out out
```

```
{
  "files_read": 32,
  "records_accepted": 1738,
  "kg_accepted": 39541.94,
  "rejected": {
    "malformed": 6,
    "bad_checksum": 12,
    "duplicate_token": 8,
    "unknown_grower": 6,
    "inactive_grower": 4,
    "qty_out_of_range": 5,
    "flc_out_of_range": 5,
    "moisture_out_of_range": 4,
    "cancelled": 11
  },
  "ignored_lines": 15,
  "truncated_files": [
    "C07_2026-11-15_E.kl3"
  ],
  "count_mismatch_files": [
    "C03_2026-11-14_E.kl3"
  ]
}
```

## Tests

```
py -m unittest discover -s tests -v
```

```
test_one_changed_digit_changes_checksum (test_checksum.ChecksumTests.test_one_changed_digit_changes_checksum) ... ok
test_real_line_from_sample (test_checksum.ChecksumTests.test_real_line_from_sample) ... ok
test_spec_worked_example (test_checksum.ChecksumTests.test_spec_worked_example) ... ok
test_byte_order_mark_and_windows_line_endings (test_rules.RuleTests.test_byte_order_mark_and_windows_line_endings) ... ok
test_cancelled_bag (test_rules.RuleTests.test_cancelled_bag) ... ok
test_changed_digit_is_bad_checksum (test_rules.RuleTests.test_changed_digit_is_bad_checksum) ... ok
test_comma_decimals (test_rules.RuleTests.test_comma_decimals) ... ok
test_duplicate_token_keeps_first (test_rules.RuleTests.test_duplicate_token_keeps_first) ... ok
test_file_without_end_line_is_truncated (test_rules.RuleTests.test_file_without_end_line_is_truncated) ... ok
test_flc_limits_depend_on_leaf_type (test_rules.RuleTests.test_flc_limits_depend_on_leaf_type) ... ok
test_inactive_and_unknown_growers (test_rules.RuleTests.test_inactive_and_unknown_growers) ... ok
test_lower_case_grower_code (test_rules.RuleTests.test_lower_case_grower_code) ... ok
test_old_date_format (test_rules.RuleTests.test_old_date_format) ... ok
test_pounds_are_converted_before_range_check (test_rules.RuleTests.test_pounds_are_converted_before_range_check) ... ok
test_accepted_records_match_expected (test_sample.SampleFileTests.test_accepted_records_match_expected) ... ok
test_growers_loaded (test_sample.SampleFileTests.test_growers_loaded) ... ok
test_header (test_sample.SampleFileTests.test_header) ... ok
test_no_warnings_on_clean_file (test_sample.SampleFileTests.test_no_warnings_on_clean_file) ... ok
test_rejects_match_expected (test_sample.SampleFileTests.test_rejects_match_expected) ... ok

----------------------------------------------------------------------
Ran 19 tests in 0.119s

OK
```

## Output check

```
py tools/check_output.py out
```

```
PASS  collections.jsonl exists
PASS  rejects.csv exists
PASS  summary.json exists
PASS  every line of collections.jsonl is valid JSON
PASS  every record has exactly the agreed keys, in order
PASS  dates are YYYY-MM-DD
PASS  shift is M or E
PASS  grower codes are upper case G + 4 digits
PASS  leaf is clonal or seedling
PASS  kg, flc and moisture are JSON numbers, not strings
PASS  all kg values are inside 0.50-120.00
PASS  no two records share centre + date + shift + token
PASS  records are sorted by centre, date, shift (M first), token
PASS  rejects.csv has the agreed header
PASS  every reject has a known reason code
PASS  summary.json has exactly the agreed keys
PASS  summary records_accepted equals lines in collections.jsonl
PASS  summary rejected counts add up to the rows in rejects.csv
PASS  summary kg_accepted equals the sum of kg in collections.jsonl

All shape checks passed.
```

## Missing exports folder

`py -m klparse nofolder --growers growers.csv --out out` prints this and returns exit code 1:

```
Error: exports folder not found: nofolder
```

## Problems I found in the files

| Problem | Example file | Line |
| --- | --- | --- |
| Damaged line (`bad_checksum`) | C02_2026-11-14_E.kl3 | 32 |
| Field in the wrong format or missing (`malformed`) | C01_2026-11-15_M.kl3 | 56 |
| Bag sent twice (`duplicate_token`) | C01_2026-11-14_E.kl3 | 30 |
| Grower not in the register (`unknown_grower`) | C03_2026-11-14_M.kl3 | 33 |
| Grower who has left (`inactive_grower`) | C02_2026-11-15_M.kl3 | 11 |
| Impossible weight (`qty_out_of_range`) | C01_2026-11-15_E.kl3 | 48 |
| Impossible fine leaf count (`flc_out_of_range`) | C01_2026-11-15_E.kl3 | 26 |
| Impossible moisture (`moisture_out_of_range`) | C02_2026-11-14_M.kl3 | 22 |
| Bag cancelled by the operator (`cancelled`) | C01_2026-11-14_E.kl3 | 21 |
| Unknown line type (ignored and counted) | C08_2026-11-14_E.kl3 | 20 |
| File cut off, no `#END` line | C07_2026-11-15_E.kl3 | 57 |
| `#END` count does not match the bag lines | C03_2026-11-14_E.kl3 | 62 |
| Byte order mark at the start | C04_2026-11-14_E.kl3 | 1 |
| Comma used as the decimal point | C05_2026-11-14_E.kl3 | 8 |
| Weights in pounds | C06_2026-11-14_E.kl3 | 5 |
| Lower-case grower code | C03_2026-11-14_E.kl3 | 10 |
| Old date format | C02_2026-11-14_E.kl3 | 3 |

## Large files

The large file is made by this command. It repeats the valid records of the largest export with new bag numbers, and it is not stored in the repository.

```
py tools/make_large.py
```

```
Source: C03_2026-11-14_M.kl3 (2,899 bytes)
Made:   large/large.kl3 (279,651 bytes, 7200 records)
```

Time and memory are measured with `py tools/measure.py` (`time.perf_counter`, `tracemalloc` and `cProfile`).

| | Time (median of 15 runs) | Peak memory |
| --- | --- | --- |
| Before: whole file read at once | 122.7 ms | 6.92 MB |
| After: file read one line at a time | 120.5 ms | 6.94 MB |

**Slowest part:** `check_record`, mostly turning text into numbers (`to_decimal`) and the pattern checks (`fullmatch`).

**What I tried:** reading one line at a time, to use less memory. It made no real difference: the differences above are very small. Most of the memory is the returned records (about 5.2 MB), not the file text.

**Why it is good enough:** a file with 7,200 bags takes about a tenth of a second, so I did not make the code more complicated to save time.

Latest run of `py tools/measure.py`:

```
Records accepted: 7200
Time, median of 15 runs: 117.8 ms
Peak memory: 6.94 MB (of which the returned result: 5.22 MB)
         216198 function calls in 0.249 seconds

   Ordered by: internal time
   List reduced from 69 to 6 due to restriction <6>

   ncalls  tottime  percall  cumtime  percall filename:lineno(function)
     7200    0.078    0.000    0.219    0.000 parser.py:49(check_record)
    21600    0.038    0.000    0.061    0.000 parser.py:42(to_decimal)
    43200    0.033    0.000    0.033    0.000 {method 'fullmatch' of 're.Pattern' objects}
        1    0.024    0.024    0.252    0.252 parser.py:96(parse_file)
     7200    0.018    0.000    0.022    0.000 checksum.py:5(kl3_checksum)
    28800    0.013    0.000    0.073    0.000 parser.py:65(<genexpr>)
```
