# Final integrated application verification

Date: 24 December 2026.

## Windows repository and regression evidence

Recorded from the developer's terminal screenshot after integration and synchronization of main; these are observed results, not predicted results.

| Check | Observed outcome |
|---|---|
| Branch | main |
| Remote | up to date with origin/main |
| Working tree | clean |
| Non-merge commits reachable from main | 24 (before this documentation update) |
| Full automated regression | 79 passed, 0 failed, 0 skipped |
| Test runtime | 52.98 seconds |

Commands used from the project root:

```powershell
git switch main
git pull origin main
git status
git rev-list --count --no-merges main
.\.venv\Scripts\python.exe -m pytest -q -rs
```

Observed pytest summary: `79 passed in 52.98s`.

A separate integrated development-environment run reported 79 passed in 51.32 seconds with one dependency deprecation warning.

## Local AI evidence

- The Windows interface reported that local Ollama was connected with one installed model: qwen2.5:3b.
- A request to extract all Section A8 classes from a document with repeated section labels returned an explicit semester-disambiguation message. No ambiguous import was accepted.
- The developer reported completing the corrected semester/section request. Exact preview row values, completeness and inference latency were not captured in the shared evidence; do not interpret the 79 automated tests as live-model accuracy. Compare the resulting preview with the source before saving and during the recorded demo.
- The deterministic import, scheduling and repair components work without the optional model. Ollama models and private source documents are not included in the repository ZIP.

## Benchmark and final assessment

The earlier 30-trial Windows benchmark is described in README.md in this directory and retained in the machine-generated runs directory. Do not replace its measured outputs with the regression results. Check the latest GitHub Actions run and prepare the repository ZIP, accessible repository URL, recorded demonstration and individual viva. Actual individual contributions are reported separately in CONTRIBUTING.md.
