# PCB defect detection on DeepPCB (Phase 10)

Module: `visionqc.pcb`. Configuration: `examples/pcb.json`. Dataset: DeepPCB, cloned locally
into `datasets/DeepPCB` (research use only, not redistributed; see [DATASETS.md](../DATASETS.md)).
Reproduce with `python examples/pcb_demo.py` (test split, ~20 s) and
`python examples/pcb_demo.py --split trainval --sweep` (tuning, ~3 min).

**Scope:** bare boards only. These results say nothing about assembled-board
(component) inspection, and they come from one public dataset. They are not a claim of
production reliability.

## Data as found

- 1,500 template/test pairs, 640x640, **already binarised** (copper black) and **already
  aligned** by the dataset authors (template matching on the 16k x 16k scans). Split files:
  `trainval.txt` 1,000 pairs, 6,873 defects; `test.txt` 500 pairs, 3,140 defects.
- Annotation lines are `x1 y1 x2 y2 class` separated by **spaces** (the README says commas;
  the reader accepts both). Classes: 1 open, 2 short, 3 mousebite, 4 spur, 5 spurious
  copper, 6 pin-hole.
- **Boxes are padded:** the median gap between the defect pixels and the annotated box is
  about 10 px on every side (trainval, matched regions: left 12, right 10, top 10, bottom 9).
  A tight box around a defect has a median IoU well below 0.33 with its annotation (the
  defect fills about 11–19 % of the annotated box area), so detections have to follow the
  same convention to be scored at all.
- "Already aligned" is approximate. Windowed phase correlation finds residual shifts of up to
  ~10 px, and 168 of the 500 test pairs were shifted by the alignment step. Some pairs also
  show local line-width or position changes along conductors that a single translation
  cannot remove.
- The test images contain real defects plus defects added artificially by the dataset
  authors (DeepPCB README).

## Method

| Step | Function | Notes |
|------|----------|-------|
| Read split / labels | `load_split`, `read_annotations` | paths must stay inside the dataset root; box and class ranges validated; files ≤ 1 MB |
| Alignment | `align_translation` | Hanning-windowed `cv2.phaseCorrelate`; the shift is kept only if ≤ `max_shift` (20 px) **and** it lowers the copper XOR; otherwise the pair is used as given |
| Copper masks | `inspect_pair` | gray < 128 |
| Difference | `inspect_pair` | extra = test copper outside the 3x3-dilated template copper; missing = 3x3-eroded template copper absent in the test (±1 px tolerance band) |
| Regions | `inspect_pair` | 3x3 opening; connected regions per polarity that contain a full `min_thickness` square (4x4) and have ≥ `min_area` px (10; **not binding** with a 4x4 square, which is already 16 px) |
| Class | `classify` | paste the region into the template and compare copper (8-conn.) and background (4-conn.) component counts in the region's box + 12 px; parts < 20 px ignored |
| Box | `inspect_pair` | region box grown by `pad` = 10 px (annotation convention), clipped to the image |
| Severity | `SEVERITY` | open, short → critical; mousebite, spur → major; spurious copper, pin-hole → minor. A project rule, not an IPC class |
| Evaluation | `match`, `evaluate` | DeepPCB script rule: for each truth box in file order, take the first unmatched detection with IoU > 0.33; class-aware scores need the class to agree |

Classification rules (polarity from the difference, then the topology change):

| Polarity | Copper components | Background components | Class |
|----------|-------------------|-----------------------|-------|
| missing | increases | — | open |
| missing | same | increases | pin-hole |
| missing | otherwise | | mousebite |
| extra | decreases | — | short |
| extra | increases | — | spurious copper |
| extra | otherwise | | spur |

Every `PcbDefect` carries a `reason` string with the measured changes, e.g.
`missing copper splits a conductor (copper components +1, background components +1)`.

## Tuning (trainval only)

The test split was not used to choose any parameter. One caveat: the box-padding convention
and the residual shifts were first noticed while browsing 200 test pairs during data
exploration. Both were then measured again on trainval, and `pad` was confirmed there (sweep
below).

Development steps on trainval (detection F1 / class-aware F1):

| Change | Det F1 | Cls F1 | Why |
|--------|-------:|-------:|-----|
| No alignment, 3x3 opening, area ≥ 20 | 0.819 | 0.731 | baseline |
| + phase-correlation alignment with XOR check | 0.873 | 0.782 | without the check, phase correlation sometimes locked onto a wrong peak (up to 270k differing pixels in one pair) |
| SIFT homography instead (Phase 08 `align`) | — | — | rejected: 155/1000 pairs had < 10 inliers, some catastrophic warps; ~100 ms vs ~10 ms |
| + ignore < 20 px parts in the topology count | 0.878 | 0.841 | specks along rough bite edges counted as splits (mousebite → open 311 → 12) |
| + region must contain a 4x4 square | 0.915 | 0.878 | edge slivers from local misregistration are thin; precision 0.85 → 0.94 |
| Tried at the area ≥ 20 stage: missing = template − dilated test (symmetric band) | 0.770 | 0.720 | worse (recall 0.94 → 0.76); reverted |

`--sweep` output on trainval with the final code (other parameters from `pcb.json`):

| min_thickness | min_area | align | Det P | Det R | Det F1 | Cls F1 |
|---:|---:|:---:|---:|---:|---:|---:|
| 3 | 20 | yes | 0.818 | 0.937 | 0.873 | 0.833 |
| **4** | **10** | **yes** | **0.935** | **0.895** | **0.915** | **0.878** |
| 4 | 20 | yes | 0.938 | 0.888 | 0.913 | 0.877 |
| 4 | 10 | no | 0.853 | 0.886 | 0.869 | 0.832 |
| 5 | 10 | yes | 0.977 | 0.733 | 0.837 | 0.819 |

`pad` on trainval (det F1): 6 → 0.831, 8 → 0.905, 10 → 0.915, 12 → 0.917, 14 → 0.917.
10 was kept because it matches the measured padding; 12–14 are within 0.002.

## Results on the test split (500 pairs, 3,140 defects)

`python examples/pcb_demo.py`, `examples/pcb.json`, run on 2026-12-14:

| Metric (IoU > 0.33) | Precision | Recall | F1 |
|---|---:|---:|---:|
| Detection (class ignored) | 0.910 | 0.873 | 0.891 |
| Detection + class must agree | 0.862 | 0.826 | 0.844 |

3,012 detections. Class accuracy on matched defects: 0.947.

Recall per class: open 0.789, short 0.908, mousebite 0.778, spur 0.946, spurious copper
0.989, pin-hole 0.881.

Confusion of matched defects (rows truth, columns predicted):

| | open | short | mousebite | spur | copper | pin-hole |
|---|---:|---:|---:|---:|---:|---:|
| open | 435 | 0 | 72 | 0 | 0 | 13 |
| short | 0 | 417 | 0 | 16 | 1 | 0 |
| mousebite | 2 | 0 | 416 | 1 | 0 | 37 |
| spur | 0 | 0 | 0 | 457 | 0 | 0 |
| copper | 0 | 0 | 0 | 0 | 459 | 0 |
| pin-hole | 3 | 0 | 0 | 0 | 0 | 411 |

Severity of detections: critical 890, major 1,162, minor 960. Time per pair ~26–31 ms mean
(see [BENCHMARKS.md](../BENCHMARKS.md)).

**Comparability:** the DeepPCB paper and the learning-based methods built on it report mAP
with confidences. This method has no calibrated confidence and reports precision, recall and
F1 with the same matching rule. The rule is reimplemented in `pcb.match`; the original
script (Python 2) was not run. The numbers are not directly comparable to published mAP
values.

## Failure modes seen

- **open → mousebite (72):** an open whose gap is partly bridged within the tolerance band,
  or a cut that leaves a thin copper strip, does not change the component count.
- **mousebite → pin-hole (37):** deep bites that close around a background pocket.
- **short → spur (16):** a short whose bridge still leaves a gap of ≤ 1 px is not seen as
  joining two conductors.
- **Misses:** defects thinner than the 4x4 square test. The unit test shows a ~3 px deep bite
  in an 8 px trace is not reported. The missing-copper band also erodes thin traces to their
  core, so opens and mousebites on thin conductors lose most of their area.
- **False regions:** remaining local misregistration and line-width changes along long
  conductors, concentrated in a few pairs (e.g. group 20085).
