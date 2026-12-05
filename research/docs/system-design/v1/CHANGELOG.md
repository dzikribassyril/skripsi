# Changelog — RPS Quality Analyzer design

## v1.4 optional Layer 1 component suggestions — 2026-12-04

Researcher authorized optional model-generated component suggestions alongside the existing deterministic templates. Each request requires separate provider-specific consent; NE remains uncertainty, ERROR is excluded, and optional examples are provisional. Suggestions never modify scores or snapshots and are session-only, keyed by run and component with requested model and provider. Model output can still contain unsupported claims and requires human checking. No live inference or scientific validation is implied; manuscript reconciliation remains pending.

## v1.3 hierarchical Layer 3 authorization and partial implementation — 2026-12-04

Researcher authorized hierarchical LLM-only comparisons. Assess every CPMK pair; descend into children for SETARA, BERKAITAN, or conservatively NE. BERBEDA and ERROR leave children not examined; ERROR retries once. No coverage or source absence is inferred. The pair-only executor is an isolated software slice, not connected to the dashboard or persistence; override, progress UI and provider-specific consent remain pending. Existing runs and Gemini remain separate. No live inference or academic validation was performed. This candidate methodology is not yet reconciled with the manuscript.

## L1 reproducibility and dashboard operations — 2026-12-01

Added immutable v1 Layer 1 prompt file; L1 run rows now record nullable seed and model revision plus prompt version, with unknown values left NULL. L1 result gate retries once then persists ERROR for known generic placeholders or reasons missing Indonesian indicator words; no language detector claim. Added History and Rubrik navigation, CSV run-history export, cooperative cancellation between task calls, and explicit stale marking guarded by age/status/progress. Existing L2/L3 pages remain unchanged and are not enabled by this entry. Stub software checks only; no live model or academic validation.

## v1.2 experimental document input design — 2026-11-29

Researcher approved optional experimental PDF/DOCX extraction and rule/model hybrid identification. The README addendum supersedes earlier extraction deferrals: explicit processing consent, separate model/inference consent, source preservation, unknown relationships, user review and confirmation before validated snapshot creation, and no OCR. This records a design decision only; implementation, model execution, accuracy and scientific validation are not asserted. Existing artifacts and historical decisions remain intact.

## Layer 2 hierarchy-per-CPMK contract — 2026-11-29

Researcher approved replacing separate pair calls and group-sufficiency calls with one structured hierarchy request per CPMK. Payload contains CPMK, each nested Sub-CPMK, and its materials; response contains a summary plus per-Sub-CPMK and per-material labels/reasons. Summary label is validated deterministically: all ALIGNED → ALIGNED; all NOT_ALIGNED → NOT_ALIGNED; no paths/all NE → NE; otherwise PARTIAL. Retry remains once per hierarchy. Dashboard groups results by CPMK and displays source texts. Software tests use stubs only; this decision does not authorize model/API inference. Original v1.0 design files remain unchanged as historical baseline.

## Layer 3 implementation authorization and workspace slice — 2026-11-28

Researcher authorized implementation and API testing, selected the existing Unpad `Sistem Database I` mapped snapshot as comparison target, and explicitly rejected the separate course-comparability checkbox. Added Layer 3 planner, pair/coverage validators and store, OpenAI-compatible tasks, dashboard preview/results/export, and fake-adapter software tests. Current pair plan is 562 units; worst-case maximum including per-unit retry is 1,282 endpoint requests. No Layer 3 endpoint request has been made; seek confirmation for this specific estimate before any live run. Results remain machine-generated and unvalidated.

## Layer 3 implementation plan — 2026-11-28

Researcher authorized Layer 3 implementation and API testing, confirmed directional coverage, Layer 2 retry policy with pre-run call estimate, separate L3 tables, and categorical labels without scores; declined a separate comparability checkbox. Plan updated. Current fixture inventory is not an eligible real inter-university pair, so live testing remains blocked until a second eligible RPS is supplied. No Layer 3 implementation or request has started.

## Layer 2 contract and SQLite connection fixes — 2026-11-28

A live test against the configured local endpoint rejected all 36 unit responses: pair citations were missing or invalid, and group target evidence did not match the strict contract. Tightened task-specific prompt instructions and response type checks; corrected SQLite connection context managers to close connections (including shared snapshot/run stores), preventing temporary database locks during cleanup. Live attempt used an isolated temporary copy of the fixture and did not modify the workspace database. Do not retry the paid/live endpoint without fresh explicit approval.

## Layer 2 label-only implementation authorization — 2026-11-28

Researcher authorized proceeding with Layer 2 implementation and confirmed relation labels only, without numeric scores. This authorizes software implementation, not sending RPS text to an external endpoint or running model inference. Existing v1 Layer 2 design includes pair classification, group sufficiency and Bloom profiles; conflicts with label-only scope or inactive Bloom work must be resolved without silently changing baseline.

## Current analyzer scope decision — 2026-11-28

Researcher explicitly excluded expert assessment/validation, annotation, and human-model evaluation workflows from the current analyzer design and implementation. Removed these as active P1/P2/P3 software gates and UI requirements. The separate research-validation protocol remains only as future reference; no expert validation claims are permitted. Applies across current design docs; original supplied v1.0 package remains preserved as historical source baseline.

## v1.0 baseline — 2026-11-28

Copied from the user-provided `RPS_System_Design_v1.zip`. Original design documents and synthetic fixture are preserved. No design rules were silently rewritten.

## Workspace schema v1.1 — 2026-11-28

Researcher-approved simplification: replaced the proposed flat `items`/`relations` contract with nested JSON matching the existing `rps_database.json` shape. Added minimal document metadata. Removed required availability/provenance/granularity fields from the minimum input contract. Empty lists do not establish source absence. Original data is not migrated or modified.

## P0 scope reduction — 2026-11-28

Reduced P0 to nested JSON validation, minimal SQLite snapshot save/read with application revision ID, and focused tests. Deferred SHA-256, model adapter/run contracts, rubric, scoring, UI, migration and real model inference.

## P0 implementation — 2026-11-28

Added standard-library nested JSON validator, minimal SQLite snapshot save/read with application-generated revision IDs, and direct-run tests. `.venv/Scripts/python.exe tests/rps_analyzer/test_p0.py` passes. Legacy `rps_database.json` hash unchanged. No Pydantic/SQLAlchemy dependency added. P0 excludes hash, model adapter, scoring, UI, migration and inference.

## RPS-backed test fixture — 2026-11-28

Added `research/data/fixtures/rps-perancangan-basis-data.json`, mapped from the processed Perancangan Basis Data course. Internal IDs are position-based. Missing metadata remains null; source JSON and raw files were not modified. P0 and Layer 1 tests now exercise this fixture.

## Instructor-facing dashboard revision — 2026-11-28

Navigation removes the overview page and presents only latest snapshot per course. Assessment opens the latest successful/partial run for the selected latest snapshot; failed or running runs do not replace the last usable result. Technical identifiers are removed from student-facing labels except source-native component IDs retained where needed to distinguish individual outcomes. Repository editing is implemented with Streamlit editable tables and dynamic row addition for CPMK, Sub-CPMK, and materials; save creates an immutable new revision. Structural criteria are expanded in plain language. Overall RPS score remains omitted per methodology decision; component profiles remain separate.

## Instructor-facing result interpretation — 2026-11-28

Dashboard run view now explains component-level scores, scored-cell counts, coverage, NE and technical errors; separates attention, positive, NE, and error findings; shows model reasons, source quotes, and cautious deterministic suggestions. An explicit narrative button can call the configured endpoint with stored aggregates/reasons/evidence only, excluding raw RPS text; returned JSON is size/ID checked and structured findings remain the fallback. No run is made automatically.

## Layer 1 run display and rubric payload fix — 2026-11-28

Fixed duplicate run rendering on the Layer 1 page, which registered the same evidence selector key twice. Added configured rubric descriptors to each model task so the endpoint receives the score definitions; adapter validates this contract. Added assertions for descriptor transmission and a successful scored-cell run. Existing stored runs remain immutable and are not rewritten.

## Dashboard local environment configuration — 2026-11-28

Dashboard now loads simple `KEY=VALUE` entries from `research/.env` using the standard library, without logging values or overriding variables already present in the process environment. A self-check covers parsing, precedence, and malformed-line errors.

## Streamlit P1 dashboard draft — 2026-11-28

Implemented a local dashboard draft for JSON import, validation/confirmation, immutable revisions, Layer 1 structural checks and explicitly authorized analysis, persisted run progress/results, history, rubric display, evidence inspection, and JSON export. Run executes in a daemon thread; no restart-resilient worker, review, CSV export, or cancellation. Plotly omitted because P1 tables suffice. Streamlit AppTest passes overview, repository empty state, and navigation. Browser click-through and responsive visual verification remain pending.

## Layer 1 run persistence — 2026-11-28

Added SQLite run/item result records, one retry per failed task, terminal run statuses, and summaries derived from validated item results. Tests cover success after retry and persistent item failure. No UI, worker, or live API call added.

## OpenAI-compatible API adapter — 2026-11-28

Added standard-library HTTP chat-completions adapter configured by environment variables. Authorization is required before network calls; API key is never logged. Mock transport test passes without network access. No real endpoint tested.

## Qwen adapter implementation — 2026-11-28

Added lazy `Qwen/Qwen3-8B` adapter with explicit authorization guard, JSON-only response parsing, and fixed non-thinking/greedy generation settings. No model load, download, inference, or smoke test performed; runtime approval required.

## Deterministic Layer 1 foundation — 2026-11-28

Added rubric JSON preserving ST01–ST05, LO01–LO04, LC01–LC02 descriptors, equal weights, and source IDs; implemented deterministic structural checks, aggregation, strict model-shaped result/evidence validation, and a task planner. No model inference or expert validation. Added direct-run checks.

## Earlier workspace alignment decisions — 2026-11-28

Confirmed by the researcher for current development:

- The package may become the thesis's primary methodology, but methodology and manuscript adaptation remain pending.
- PDF/document extraction and component identification are deferred for the new analyzer; existing experiments stay intact.
- Expert verification, annotation, and human-model evaluation are excluded from current analyzer scope; no validation claims may be made. Actual model inference is also not authorized yet; stub-only software tests are allowed, while model execution waits for explicit authorization.
- Planned fixed model: `Qwen/Qwen3-8B`. Runtime smoke test and actual revision/config recording remain pending. Existing `Qwen3-Embedding-0.6B` experiments are legacy/exploratory and must not be presented as this model's results.
- Implement foundation and Layer 1 first. Layer 2 and Layer 3 remain planned, inactive phases.
- Learning methods and assessment are outside current scope; no cross-component comparisons to methods.

These decisions are workspace-specific implementation notes, not a rewrite of the copied baseline specification. Any future change to rubric, model, scoring, or scope requires an explicit version/changelog entry and researcher approval.

## v1.2 prototype extraction implementation slice ? 2026-11-29

Added an optional AI canonical-draft proposal path to the experimental uploader. The proposal remains provisional, displays source citations and warnings, requires schema-valid user-edited JSON, and is saved only through the existing explicit revision action. Adapter and extraction validation use software stubs; no extraction accuracy or generalization claim. Live model behavior on `bd_telkom.pdf` remains exploratory and not independently validated.
