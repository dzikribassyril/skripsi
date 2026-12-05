# 08 — Application services, job lifecycle & export contracts

## 1. Architecture boundaries

This document describes later application services. P0 implements JSON validation and SQLite snapshot save/read only. Hashing, run/result envelopes, cache and UI are deferred.

Web calls Python application services directly. No HTTP API in v1; contracts below are stable internal interfaces, suitable for future REST wrapper. UI may not query model or write database directly. Pure domain functions are independent of Streamlit/SQLAlchemy/Transformers. Pydantic models reject extra fields and invalid enum values. Result DTOs are JSON serializable.

| Service function | Input | Output / exception |
|---|---|---|
| `validate_import(payload)` | dict | validation report + normalized preview; field errors |
| `save_revision(payload, confirmed)` | validated data, curator confirmation | application revision_key, hash; immutable snapshot |
| `list_revisions(filters)` | institution, course name, search | revision summaries |
| `get_revision(key)` | revision_key | canonical nested course snapshot |
| `preview_run(layer, keys)` | layer and snapshot keys | eligible, warnings, expected units/calls upper bound |
| `start_run(layer, keys)` | L1/L2 1 key; L3 2 keys | run_id; conflict if active job |
| `get_run(run_id)` | run_id | status, progress, versions, summary |
| `get_results(run_id, filters)` | run_id, type/status | paginated result records |
| `cancel_run(run_id)` | run_id | cancel requested flag |
| `add_review(result_id, correction)` | label, reviewer, reason | review_id (out of current analyzer scope; not implemented) |
| `export_run(run_id, format)` | json/csv | bytes + filename |

Layer services receive a snapshot and model adapter. Each yields typed unit results as a generator; worker persists each result transactionally. Pure aggregators derive summary from persisted unit results; never trust LLM aggregate. Core config immutable per run.

## 2. Job state machine

```mermaid
stateDiagram-v2
 [*] --> QUEUED
 QUEUED --> RUNNING
 QUEUED --> CANCELLED
 RUNNING --> SUCCEEDED
 RUNNING --> PARTIAL
 RUNNING --> FAILED
 RUNNING --> CANCELLED
```

- `SUCCEEDED`: all planned units terminal with valid results or legitimate NE/NA; no runtime error.
- `PARTIAL`: at least one valid completed unit and at least one technical error. Missing units not scored; show progress and error. `FAILED`: fatal error or no valid completed unit due to runtime. `CANCELLED`: user cancelled; already completed results retained.
- QUEUED/RUNNING state persisted. On restart, stale active jobs marked PARTIAL if completed units exist, else FAILED (reason interrupted). No auto resume v1; retry new run and reuse validated inference cache.
- Worker one background thread/process local, queue bounded one active run. A global lock and database transaction prevent double start. Streamlit polling does not start duplicate runs. Cancel flag checked before each model call and before committing next planned task. Current generation may complete first.
- `expected_units` calculated before starting: L1 ST01–05 plus criterion cells, L2 nested pair/group and Bloom items, L3 pair cells + directional target groups + Bloom items. Deterministic branches still produce a unit record; model calls may be fewer (cache, fast-path). If a type list is empty, create no fake item cells; report no data to assess without inferring source absence. Preview and planner use the same function. Progress denominator is planned terminal records including NE/ERROR, not GPU steps; total stays stable.

## 3. Run and result envelopes

```json
{"run_id":"run-001","layer":"L1","input_revision_keys":["db-demo-a:1"],"status":"SUCCEEDED","config":{"engine_version":"1.0","rubric_version":"rps-rubric-1.0","prompt_version":"l1-1.0","model_id":"Qwen/Qwen3-8B","model_revision":"record_actual_commit_at_runtime","input_hashes":["record_actual_sha256"]},"progress":{"processed":15,"total":15,"errors":0},"summary":{}}
```

Example placeholders are documentation only; implementation must record actual hash/revision. For the current synthetic `sample-rps.json`, L1 plans 5 structural checks + 1 CPMK × 4 LO + 1 Sub-CPMK × 4 LO + 1 materi × 2 LC = 15 cells. Recalculate if the fixture changes.

`result_item`: `result_id`, `run_id`, `unit_key` (stable in run), `kind`, `status`, `payload`, `error_code` nullable. kinds `structural_check`, `rubric_cell`, `alignment_pair`, `alignment_group`, `semantic_pair`, `directional_coverage`, `bloom_item`, `diagnostic`. Status technical `OK`, `NE`, `NA`, `ERROR`; academic status/label/score inside payload. For structural FAIL, technical status OK. Only NE/NA/error excludes score, not FAIL. Status NE carries reason category (academic/technical/dependency). Not-yet-processed is no row, not NE. Do not assign default zero. Partial summaries always show unprocessed count.

## 4. Versioning, review and export

- Each result references source revision, item IDs, evidence, model or ruleset version. Use UTC ISO timestamps, UI local timezone. Review cannot change source snapshot or raw inference. Revision corrections require reimport.
- Export `run_<id>.json` full envelope, input hashes, summary, records, reviews, warnings. Optional include input snapshot by explicit user selection. CSV separate per kind: `run_<id>_rubric_cells.csv`, `_structural.csv`, `_alignment_pairs.csv`, `_alignment_groups.csv`, `_semantic_pairs.csv`, `_coverage.csv`, `_bloom.csv`; only applicable kinds. Multi-value fields JSON-encoded in cell. CSV UTF-8 BOM, escape formula-injection characters (=,+,-,@) on textual columns; do not alter original JSON.
- Current analyzer outputs machine-generated results only. Human review/annotation exports are outside scope and are not implemented. Never present machine results as expert-validated.
- Do not expose credentials/raw prompts containing private content in exports. No external model API by default.

## 5. Test contract examples

1. Same snapshot and config cache hit produces same validated cell payload; different prompt/rubric/model hash misses cache.
2. JSON error with field path prevents save; each imported snapshot receives an application-generated revision key; identical payload hashes may be deduplicated by explicit policy. Revision metadata is not required in source JSON.
3. Worker crash after N results preserves those N; stale status recovery never declares success.
4. Export retains NE/ERROR and all denominators. CSV and JSON count match selected result kinds.
5. Review does not mutate stored machine result or its aggregate.
