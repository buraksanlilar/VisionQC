# Testing

Rule: only results that were actually executed are reported.

## Commands

```powershell
pytest                       # all tests
pytest tests/test_package.py -v
ruff check .                 # lint
ruff format --check .        # formatting
pre-commit run --all-files   # all hooks incl. Gitleaks (on tracked/staged files)
pip-audit --skip-editable    # dependency vulnerabilities
```

## Strategy

- **Unit tests** — each algorithm function, using small **synthetic images** generated in the
  test (NumPy arrays with known shapes, sizes, noise) so expected results are known exactly.
- **Edge cases** — empty/zero-size images, wrong channel count, wrong dtype, corrupted or
  missing files, extreme parameter values.
- **Integration tests** — a pipeline run from input to decision on synthetic products (from Phase 12).
- **Regression tests** — every fixed bug gets a test that reproduces it.
- **Dataset evaluation** (Phase 10: `examples/pcb_demo.py` on DeepPCB; `tests/test_pcb.py`
  uses synthetic binary boards and needs no dataset) — real-dataset metrics are benchmarks, not unit tests; they live in
  `benchmarks/` and are recorded in [BENCHMARKS.md](BENCHMARKS.md). Unit tests must not require
  downloaded datasets.
- Randomness is seeded.

## Acceptance

A step is done when `pytest`, `ruff check .` and `ruff format --check .` pass locally, and CI
is green once pushed.

## Latest verified results

See [PROGRESS.md](PROGRESS.md#latest-verified-test-results).
