# What does the Office checker actually catch?

The table below is the original baseline. The [updated check](after.json) agrees on 34/34 original cases and detects 5/5 extra defects on the same fixtures. Local ranges are checked conservatively. Dynamic formulas, named ranges, external sources and cached series are outside the claim.

These 39 synthetic files exercise the command's argument parser, file reader, Office readers, JSON result and exit status. The expected verdicts come from the file recipes. Each recipe produces one temporary file. The panel verifies that the checker leaves its bytes intact and does not print the temporary directory name. Missing dependencies and unreadable files invalidate the run.

| Format | Contract checks matched | Extra usability problems caught |
| --- | ---: | ---: |
| PowerPoint | 12/12 | — |
| Word | 10/10 | 0/1 |
| Excel | 12/12 | 0/4 |

Contract checks include slide counts, populated and empty series, grouped charts, scatter charts, nested and merged tables, invisible worksheets, accented sheet names, uncached formulas, and zero and Boolean values. These are deterministic file checks. No model generated the files. Do not include them in agent solve rates.

The five extra probes measure limitations beyond the command's structural checks. A Word table containing only a hidden run passed. Excel accepted charts whose source cells were empty, text-only or in an absent worksheet. It also accepted a workbook with only a broken reference formula. These defects need separate checks before delivery. Nothing in this panel measures visual presentation or calculates formulas.

## Reproduce

Use the repository's Office dependencies in an isolated environment. The recorded run used Python 3.12.14, python-pptx 1.0.2, python-docx 1.2.0 and openpyxl 3.1.5. From this directory with the candidate Bird package on the Python path, run the following commands.

```sh
python -B panel.py > current.json
diff -u after.json current.json
```

A mismatch in the contract checks exits with status 1. The usability probes are reported separately so a change can be reviewed. [Detailed outcomes](results.json) include one row per file. SHA-256 digests identify the tested checker modules.

```text
970b67b50d9f9d245ab20cec9340a4ed6506068fb884c3eeac3b629ea7462d6d  birds/office_check.py
48b19b37e5a3d7c6778a724f789faf9e1d7719b8e649dc49e82cbb8a1d335054  birds/harness/office_evidence.py
c7f7e578e2808b012c26978c001265315e718ac5122571ddc0644e4699207037  birds/harness/workbook_evidence.py
```
