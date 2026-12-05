# Workspace mapping and implementation status

**As of 2026-11-28.** The source package is design; this file maps it into the existing research workspace. P0 validator and snapshot storage are implemented; no P1 capability is claimed.

## Current tree roles

| Path | Role | Status |
|---|---|---|
| `research/docs/system-design/v1/` | Preserved v1 design, fixture, working decisions and changelog | Design copied; not implemented |
| `research/data/fixtures/sample-rps.json` | Synthetic schema fixture | Copied byte-identically; test-only |
| `research/src/rps_analyzer/` | P0 validator/storage; deterministic L1 checks, aggregation, result validation, task planning | Implemented; no model/UI |
| `research/tests/rps_analyzer/` | P0 and deterministic L1 checks | Direct-run tests pass |
| `research/notebooks/01_ekstraksi_dokumen_rps.ipynb` and `research/src/extraction/` | Prior PDF extraction/component identification experiments | Preserved; not in current analyzer scope |
| `research/notebooks/02_komparasi_rps_database.ipynb` | Prior embedding comparison experiment | Preserved; not the new Layer 1 |
| `research/notebooks/03_audit_kurikulum_entitas.ipynb`, `04_komparasi_5mk_embedding.ipynb` | Prior entity/model experiments | Preserved; exploratory evidence only |
| `research/data/raw/` | Original PDFs and text references | Immutable; not used as analyzer input in v1 |
| `research/data/processed/` | Existing curated datasets for prior experiments | Preserved; not yet canonical v1 JSON revisions |
| `research/data/extracted/` | Cached extraction output | Preserved; not automatically imported into v1 |
| `research/outputs/` | Prior Kaggle outputs | Preserved; not v1 analyzer results |
| `research/shared/` (workspace-level `shared/`) | Existing manuscript-derived context and decisions | Do not overwrite from this plan without explicit reconciliation |
| `writing/` | Proposal and thesis manuscript | Untouched; methodology alignment deferred |

## Confirmed scope for current system development

- Candidate future thesis methodology, still subject to adaptation and manuscript reconciliation.
- The new system accepts manually prepared structured JSON. No PDF/OCR extraction or automatic component identification in current development.
- Model plan remains `Qwen/Qwen3-8B`. No local/Kaggle smoke run or actual revision recorded yet; do not substitute the legacy `Qwen3-Embedding-0.6B` experiment.
- Expert assessment, verification, annotation, and human-model evaluation are excluded from the current analyzer design. Do not build related workflows or claim expert/scientific validation unless separately authorized.
- Build P0 foundation and Layer 1 (P1) only. Layer 2/P3 remain disabled/planned.
- Methods and assessments excluded from current analysis. No cross-component comparison involving them.
- Do not modify `writing/` or immutable `research/data/raw/` in this work.

## P0/P1 mapping, in order

1. **P0 package:** keep the analyzer isolated under `research/src/rps_analyzer/`.
2. **P0 schema and validator:** validate the nested JSON in `02-data-design.md`; report field paths, warn on unknown fields. Use the existing synthetic fixture plus a few invalid cases. Do not read or modify real RPS data.
3. **P0 persistence:** save and read back the unchanged JSON snapshot in SQLite, with an application revision ID. Defer hash, deduplication, run records, and model adapter.
4. **P0 tests:** cover valid import, required-field errors, duplicate IDs, blank CPMK/Sub-CPMK text, and SQLite round-trip.
5. **P1 later:** rubric, structural checks, model adapter/inference (only after authorization), analysis results, UI, review and exports. Keep Layers 2/3 disabled until separately authorized.

P0 implementation note: standard-library validator in `src/rps_analyzer/schema.py`, SQLite snapshot store in `src/rps_analyzer/storage.py`, direct-run checks in `tests/rps_analyzer/test_p0.py`. SHA-256, migration, adapter, scoring and UI remain deferred.

## Deferred / unresolved

- Whether prior extraction experiments remain in the final thesis scope.
- How existing actual RPS datasets are transcribed into canonical JSON without fabricated relations or content.
- Reconciling this design with current manuscript and workspace `shared/` notes.
- Expert annotation, pilot validity and model-vs-human evaluation.
- Model hardware availability, quantization runtime, version pinning and actual smoke test.
- Layer 2, Layer 3, Bloom classification, methods, assessment and web deployment.
