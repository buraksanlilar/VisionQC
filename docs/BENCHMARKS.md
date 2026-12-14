# Benchmarks

This file only contains measured results, each with the script that produced it. Targets or
estimates, if ever listed, are labeled as such. Per-phase demo timings on synthetic data are
indicative only and stay in the algorithm docs.

## B-001 — PCB defect detection on DeepPCB test split (Phase 10)

- **Hardware / OS:** Intel Core i7-11800H, 16 GB RAM, no GPU; Windows 11 Pro.
- **Software:** Python 3.12.10, OpenCV 5.1.0, NumPy 2.5.5.
- **Dataset:** DeepPCB commit `08e98c4`, `test` split, 500 pairs, 640x640 binarised.
- **Configuration:** `examples/pcb.json` (align on, opening 3, min_thickness 4, min_area 10,
  pad 10, margin 4, window 12), chosen on the `trainval` split only.
- **Methodology:** each pair is loaded first; `inspect_pair` is timed with
  `time.perf_counter` (alignment, difference, regions, classification; image decoding
  excluded); single run, no warm-up, single thread as OpenCV defaults choose.
- **Results:**
  - Detection (class ignored, IoU > 0.33): precision 0.910, recall 0.873, F1 0.891.
  - Class-aware: precision 0.862, recall 0.826, F1 0.844.
  - Time per pair: mean 26.2 ms, median 25.1 ms. A second run gave mean 30.8 ms and median
    28.0 ms, so expect variation of this size between runs.
- **Reproduce:** `python examples/pcb_demo.py`
- **Not comparable** to published DeepPCB mAP figures (no confidences; see
  [algorithms/pcb_inspection.md](algorithms/pcb_inspection.md)).

Each benchmark entry must record:

- Hardware (CPU, RAM, GPU if used) and operating system
- Python and library versions
- Dataset name, version, split and image resolution
- Algorithm configuration
- Methodology (warm-up runs, repetitions, what is timed)
- Results: latency, throughput, accuracy metrics, CPU/memory usage as applicable
- Command to reproduce
