# 09 — Implementation roadmap & quality gates

## 1. Phased implementation

Implementasi bertahap, tidak menunggu semua layer selesai. Timeline di bawah merupakan estimasi rencana kerja pribadi, bukan jaminan. Layer 1 menjadi vertical slice lengkap dari dataset sampai UI.

| Phase | Work packages | Exit gate |
|---|---|---|
| P0 — foundation | Nested JSON validator, minimal SQLite snapshot save/read, focused tests | Valid/invalid JSON checks and SQLite round-trip pass; no model inference |
| P1 — Layer 1 | ST rules; LO/LC rubric data; deterministic aggregation; result/evidence validation; task service; model adapter only after authorization; UI/history/export | Software acceptance gates; expert assessment and human-model validation excluded from current analyzer scope |
| P2 — Layer 2 | Nested hierarchy pair classifier, group sufficiency, Bloom, L2 page, tests | AC-L2-01…06, nested fixture, annotated evaluation |
| P3 — Layer 3 | Eligibility, comparable units, pair matrix, group coverage dua arah, gap report, cognitive comparison, L3 page | AC-L3-01…07, one-to-many tests, comparison evaluation |
| P4 — integration | Integrated profile, report consistency, usability, final evaluation, documentation, release snapshot | All gates + known limitations and reproducibility manifest |

Suggested allocation (not binding): P0 duration to be estimated after implementation scope is approved; P1 3 minggu, P2 2–3 minggu, P3 3 minggu, P4 1–2 minggu. Availability of data/GPU determines actual duration. Expert annotation/validation is excluded from current analyzer scope. No need to implement extraction or model selection experiments.

## 2. First sprint — simplified P0 backlog

| Ticket | Deliverable | Depends on |
|---|---|---|
| T01 | Minimal isolated package and test runner, reuse installed dependencies where possible | none |
| T02 | Standard-library validator for nested JSON, required fields, IDs and text | T01 |
| T03 | Existing valid fixture plus focused invalid cases: missing field, duplicate ID, blank outcome text; unknown fields warn | T02 |
| T04 | SQLite snapshot save/read repository; application revision ID only | T02 |

P0 check: `.venv/Scripts/python.exe tests/rps_analyzer/test_p0.py`.

Adapter and run-store checks: `.venv/Scripts/python.exe tests/rps_analyzer/test_adapter.py` and `.venv/Scripts/python.exe tests/rps_analyzer/test_run_store.py`. Run-store tests use fake responses and do not call a live endpoint.

| Ticket | Deliverable | Depends on |
|---|---|---|
| T05–T13 | Deferred to P1 or later; see phase table | P0 accepted first |

Start with the synthetic sample. Real RPS transcription is deferred until separately authorized. After pipeline works and scope is approved, consider a dataset target of 3–5 course groups, 3–4 institutions (9–20 documents as a practical initial study, not a statistical minimum). Increase number with available labels; report actual sample and limitations. Prefer diversity of formulations and granularities over many near-duplicates. Obtain permission/use public sources, document sampling inclusion/exclusion.

## 3. Fixed methods ≠ no evaluation

User requests direct method decisions. Therefore no TF-IDF/IndoBERT/LLM model selection benchmark, no fine-tuning, no threshold search. Still necessary: unit tests, functional testing, content validity of rubric, and assessment of agreement between fixed system and humans. If not conducted, describe only a prototype and do not claim accuracy or validated RPS quality.

### Annotation plan

| Task | Annotation unit | Label | Evaluator |
|---|---|---|---|
| L1 | each LO/LC cell | 0/1/2/NE | OBE/kurikulum + dosen bidang |
| L2 | each explicit pair; each parent group | ALIGNED/PARTIAL/NOT_ALIGNED/NE; FULL/PARTIAL/NONE/NE | Dosen bidang + OBE |
| Bloom | item actions | C1–C6, NON_COGNITIVE, UNKNOWN | Dosen memahami taksonomi |
| L3 | item pair; each target and reference set | SETARA/BERKAITAN/BERBEDA/NE; FULL/PARTIAL/NONE/NE | Dosen bidang yang relevan |

Retained as a possible separate future research-validation protocol only. It is not part of current analyzer implementation, P1/P2/P3 software acceptance, or UI. No annotation collection or expert workflow should be built unless explicitly authorized.

If rubric/prompt changes after pilot, freeze versions and separate held-out course groups from pilot. No shared item texts between development and test when possible; no test-driven prompt changes. Pre-register evaluation set, expected labels, and metrics. Model selection is not part of study; validation may reveal weaknesses that require documenting limitations or new version tested separately.

### Metrics

| Module | Primary metric | Supporting measures |
|---|---|---|
| Structural | Expected vs actual for rule fixtures | Pass count/total, edge cases |
| L1 | Quadratic weighted Cohen kappa (model vs adjudicated scores on evaluable cells) | MAE, macro F1 0–2, confusion matrix by criterion, abstention/error rate |
| L2 | Macro F1 per relation type and group sufficiency | per-class precision/recall, confusion matrix, abstention |
| Bloom | per-item multi-label macro F1 over C1–C6 | exact set match, unknown/non-cognitive separate, per-action accuracy only on matched action spans |
| L3 | macro F1 pair labels and separate directional coverage labels | gap precision/recall (NONE; PARTIAL separate), exact/absolute error coverage rates, collective-match performance |
| End-to-end | functional acceptance + evidence validity | usability tasks, time/call counts, invalid output rate |

Human agreement: weighted kappa for 0–2 among two raters, unweighted kappa for nominal relation labels; report disagreement and NE separately. Content validity: expert ratings relevance/clarity (CVI or Aiken's V if enough raters); document how criteria were revised. No threshold imposed as proof of validity without justification. Report conditional accuracy on evaluable items **and** coverage of model decisions across all annotated units; do not remove model errors silently. Treat NE as an explicit abstention and report human NE separately. Confidence intervals, if used, resample by RPS/course group, not independent pairs, and state small-sample limits.

## 4. Minimum test fixtures

| Fixture | Expected behavior |
|---|---|
| Valid nested-schema sample | Structural validation passes; mocked model outputs match schema; no source hallucination claim |
| Empty component list | No claim of source absence; no fake item score |
| Duplicate internal ID | Rejected with JSON path |
| Nested hierarchy | CPMK/Sub-CPMK/materi relationships read from containment; completeness of source transcription remains unverified |
| Noncognitive/multiple verbs | Bloom flag/multiple levels; no score penalty |
| Compound outcome | L3 collective coverage FULL if all aspects covered; otherwise PARTIAL |
| Repeated materi text | Preserve duplicates; do not infer granularity or deduplicate |
| Pair/model error | NE coverage unless valid SETARA already proves full; no false gap |
| Over budget | NE technical, no truncation |
| Context mismatch | Different universities noted; course-group suitability requires curator decision |
| Injection in text | Strict output schema, no tool execution |

Use mocked adapter deterministic results for unit/integration tests; real GPU smoke test and annotated evaluation test semantic accuracy. The mock tests do not validate model understanding.

## 5. Research reporting and change log

Report: source selection & manual transcription procedure, canonical schema, standard mapping/rubric, fixed model/config, all three algorithms, evaluation procedure, per-layer outcomes, cases of failure, limitations. Proposal needs revision to remove document extraction/component identification from research questions/methodology; scope title should specify analysis capaian dan materi RPS (or retain title with explicit operational definition). No claim of complete constructive alignment, accreditation, institutional ranking or outcomes attainment. Record modifications to rubric/model/prompt in changelog and create new version rather than overwriting baseline.
