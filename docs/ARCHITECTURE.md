# Architecture

## Current architecture (Phase 00)

Only the package skeleton exists: `src/visionqc/__init__.py` exposes `__version__`.
No inspection modules are implemented.

```
VisionQC/
├── src/visionqc/      # importable package (src layout)
├── tests/             # pytest tests
├── docs/              # project documentation
├── .github/           # CI security workflow, Dependabot
└── pyproject.toml     # metadata, dependencies, tool config
```

## Target architecture

The intended end state. Modules are created only when their phase starts, so this will evolve.

```mermaid
flowchart TD
    subgraph Inputs
        IMG[Static image] & DIR[Image folder] & VID[Recorded video] & SIM[Virtual production line] & CAM[Camera - optional]
    end
    Inputs --> ACQ[Acquisition]
    ACQ --> PRE[Preprocessing]
    PRE --> SEG[Segmentation]
    SEG --> DET[Object detection]
    DET --> FEAT[Feature extraction]
    FEAT --> GEO[Geometric analysis]
    GEO --> REF[Reference comparison]
    REF --> CLS[Classical defect detection]
    CLS --> AI[AI anomaly detection]
    AI --> DEC{Decision engine}
    DEC -->|PASS / FAIL / REVIEW| OUT
    subgraph OUT[Outputs]
        GUI[Desktop dashboard] & DB[Inspection history] & REP[Reports] & TCP[TCP/IP]
    end
```

Not every image passes through every stage: the stages run per product are selected by an
**inspection profile** (configuration), not hardcoded.

## Principles

- **Engine independent of GUI.** `visionqc` core modules never import GUI code; the GUI
  (Phase 14) calls the engine and renders its results. This keeps the engine testable and
  reusable from scripts, the production line simulator and TCP/IP integration.
- **Interchangeable inputs.** All sources yield frames through one simple interface so a USB
  camera can be added later without touching algorithms (Phase 01).
- **Functions first.** Algorithms are plain functions taking and returning NumPy arrays / simple
  data; classes only where state is real (e.g. a video source, the production line).
- **Configuration as data.** Thresholds and profiles live in config files, not code.

## Planned details (filled in when introduced)

| Topic | Phase |
|-------|-------|
| Input source interface | 01 |
| Configuration format | 02–03 |
| Structured inspection result | 12 |
| Threading model (producer-consumer) | 13 |
| GUI ↔ engine boundary (signals, worker threads) | 14 |
| Storage schema | 17 |
| Network message format | 18 |

## Error handling strategy

Validate at boundaries (files, configs, network messages) and raise specific exceptions with
clear English messages. Inner algorithm functions assume validated inputs. Errors in one
product's inspection must not crash a running production line (Phase 13).
