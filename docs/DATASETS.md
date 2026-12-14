# Datasets

Datasets are evaluated and documented before download. Nothing is downloaded
automatically by the code, and dataset files are never committed (`datasets/` is
git-ignored). Each dataset is cloned or extracted by hand into its own folder under
`datasets/` and treated as untrusted input (paths and annotations are validated on read).

| Dataset | Status | Used in |
|---------|--------|---------|
| DeepPCB | In use (research use only) | Phase 10 |
| VisA | Terms read (CC BY 4.0 data, per README); not downloaded | candidate for Phase 11 |
| MVTec AD, KolektorSDD, NEU Surface Defect Database | Not verified | — |

## DeepPCB

- **Name / version:** DeepPCB, GitHub repository `tangsanli5201/DeepPCB`, commit
  `08e98c4db5922613fb97176eb3d6497d48260cb1` (shallow clone, 2026-12-14).
- **Official source:** https://github.com/tangsanli5201/DeepPCB
- **License:** the repository's `LICENSE` file is MIT (Copyright (c) 2018 tangsanli5201), but
  the README's "Notification" says: *"You can only use this dataset for research purpose."*
  The stricter dataset term is followed.
- **Redistribution restrictions:** treated as research use only. No images or annotations
  are committed or published from this project. Only aggregate metrics and one demo
  panel generated locally are shown.
- **Download instructions:** from the repository root,
  `git clone --depth 1 https://github.com/tangsanli5201/DeepPCB.git datasets/DeepPCB`
  (about 217 MB). The code reads `datasets/DeepPCB/PCBData`.
- **Structure:** `PCBData/groupX/X/NNN_test.jpg` (defective), `NNN_temp.jpg` (defect-free
  template), `PCBData/groupX/X_not/NNN.txt` (annotations); split lists `trainval.txt`,
  `test.txt` (`<image>.jpg <annotation>.txt` per line, image name without the
  `_test`/`_temp` suffix). 640x640, binarised, pre-aligned.
- **Defect categories:** 1 open, 2 short, 3 mousebite, 4 spur, 5 spurious copper, 6 pin-hole.
- **Annotation format:** one defect per line, `x1 y1 x2 y2 class` separated by spaces
  (README says commas; both accepted). Boxes are padded about 10 px around the defect (see
  [algorithms/pcb_inspection.md](algorithms/pcb_inspection.md)).
- **Splits used (with seed):** the dataset's own `trainval` (1,000 pairs, 6,873 defects) for
  tuning and `test` (500 pairs, 3,140 defects) for reporting; no random split, no seed needed.
- **Checksum verified:** no published checksums; the clone is pinned by the commit hash above.
- **Known limitations:** bare boards only (no components). Images are already binarised and
  approximately aligned, so acquisition, lighting and registration difficulties are largely
  removed. Part of the defects were added artificially. The evaluation script is Python 2
  and was not run; its matching rule is reimplemented (`visionqc.pcb.match`).

## Template (one section per dataset)

- **Name / version:**
- **Official source:**
- **License:**
- **Redistribution restrictions:**
- **Download instructions:**
- **Structure:**
- **Defect categories:**
- **Annotation format:**
- **Splits used (with seed):**
- **Checksum verified:**
- **Known limitations:**
