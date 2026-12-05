# Workspace decisions — application of design v1

**Confirmed by researcher:** 28 November 2026.  
**Purpose:** Record researcher-approved workspace adaptations. The original ZIP is preserved as the v1.0 source baseline; the current nested-schema design is tracked as workspace v1.1 in the changelog.

| Topic | Current workspace decision | Boundary |
|---|---|---|
| Research methodology | Potential future primary thesis methodology, pending adaptation | Manuscript unchanged; reconcile before making thesis claims |
| Input | Manually prepared nested JSON matching `rps_database.json`, with optional metadata fields and document metadata | Preserve source shape and text; no automatic extraction migration |
| Model | Planned fixed `Qwen/Qwen3-8B`; lazy adapter implemented | No weights loaded/downloaded; runtime and inference require explicit approval |
| Current implementation | P0 plus deterministic Layer 1 rules, rubric data, aggregation and tests implemented; model scoring and UI deferred | Layers 2/3 inactive |
| Extraction and component identification | Deferred from new analyzer | Existing pipeline remains separate prior experiment |
| Methods and assessment | Out of scope for current analyzer | Retain source field `metode`, do not analyze |
| Expert assessment/validation | Excluded from current analyzer scope | No expert review, annotations, or human-model evaluation workflows unless separately authorized; no validation claims |
| Real RPS fixture | Researcher requested one derived fixture | `data/fixtures/rps-perancangan-basis-data.json` is a mapped copy of one course from processed data; raw source remains untouched |

## Schema simplification decision — 28 November 2026

Use nested course JSON matching the existing `rps_database.json` style. Add internal IDs and a `dokumen` object (`judul`, `uri`, `tanggal`, `catatan`); optional course metadata stays nullable. Preserve `metode` but exclude it from current analysis. Remove flat `items`/`relations`, availability, mapping provenance, content granularity, and per-item source-reference fields from the minimum schema. Empty lists do not prove source absence or transcription completeness. Original source data remains unchanged; any future migration requires fidelity checks.

## Simplified P0 scope and implementation

P0 comprises: (1) nested JSON validation with readable field-path errors and warnings for unknown fields; (2) SQLite save/read of the unchanged JSON snapshot, with application-generated revision ID; (3) focused direct-run tests: valid fixture, missing required field, duplicate ID, blank CPMK/Sub-CPMK text, and SQLite round-trip.

Implemented in `research/src/rps_analyzer/schema.py`, `storage.py`, and `research/tests/rps_analyzer/test_p0.py`. Uses Python standard library only. Verified with `.venv/Scripts/python.exe tests/rps_analyzer/test_p0.py`; all checks pass. The hash of `data/processed/rps_database.json` remained unchanged. SHA-256 application hashing, deduplication policy, model adapter, run/result contracts, rubric, scoring, UI, data migration, and Qwen inference are deferred.

## Boundaries and next decision

P0 tests now use one mapped course fixture, per researcher request. The fixture was derived from `research/data/processed/rps_database.json`; source and raw data were not modified. Tests establish software behavior only, not transcription completeness or academic validity. Before P1, review whether required-field rules and handling of unknown fields match the researcher's intended data-entry workflow. Expert review and manuscript reconciliation remain separate decisions.

## P1 Layer 1 implementation status

Implemented deterministic ST01–ST05 against represented nested data, rubric data for ST01–ST05/LO01–LO04/LC01–LC02 with equal weights and source IDs, score aggregation, strict model-shaped result/evidence validation, and deterministic task planning. The lazy Qwen adapter and OpenAI-compatible API adapter are implemented. Run-level SQLite persistence stores per-item results, retries once, and derives summaries from validated records. A local Streamlit P1 dashboard now supports JSON import/validation/confirmation, immutable snapshot storage, deterministic structural checks, explicitly authorized Layer 1 runs through the configured adapter, persisted progress/results, history, rubric display, evidence inspection, JSON export, instructor-oriented component profiles and recommendations, and optional LLM narrative based only on stored assessment results. The narrative call sends stored profile aggregates, criterion reasons, and validated evidence only; raw RPS text is excluded. It requires a separate button action and does not reassess results. The app uses a daemon thread, not a restart-resilient worker; cancellation, append-only review, CSV export, and crash recovery remain unimplemented. The dashboard loads simple `KEY=VALUE` entries from `research/.env` with stdlib and process-environment precedence; values are not displayed. The API adapter reads `OPENAI_BASE_URL`, `OPENAI_API_KEY` (optional for local endpoint), and `OPENAI_MODEL`; tests use mocks. This is software behavior only, not academic or model validation.

Next step: review and explicitly authorize the model runtime before any smoke test/inference. The adapter gate test passed without importing Transformers, loading weights, or network access. No retry orchestration or result persistence exists yet; add it only after runtime authorization and approval of a concrete inference plan.
