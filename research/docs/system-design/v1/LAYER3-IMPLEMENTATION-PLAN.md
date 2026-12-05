# Layer 3 implementation plan

**Status:** Layer 3 software slice implemented for testing. Live run blocked pending explicit approval of the selected fixture pair and 1,282-request maximum. Data-pair comparability and transcription completeness remain unverified.

## Confirmed scope

Compare two selected RPS from different universities. User selection itself is sufficient; no comparability checkbox. Show metadata differences as warnings, not grounds for declaring equivalence. Pair labels: `SETARA`, `BERKAITAN`, `BERBEDA`, `NE`, `ERROR`. Directional coverage labels: `FULL`, `PARTIAL`, `NONE`, `NE`, `ERROR`. Categorical labels only. Exclude Bloom, scores, ranking, credit-equivalence, and normative campus judgments. Expert validation remains excluded.

## Eligibility and preview

- Select two snapshots, require different universities.
- Same-type comparisons only: CPMK, Sub-CPMK, material. Preserve duplicates and provenance; no CPL, methods, assessment, code, order, or cross-type comparisons.
- Display metadata differences and source/transcription caveat. Do not infer courses are equivalent or documents complete.
- Generate full cross-product per type. Display exact pair count and maximum calls including one retry per unit. Empty sides yield no pairs; corresponding coverage is `NE`, not source absence.
- Baseline max 10,000 pairs. Reject above limit before API call.

## Pair classification

Classify every cross-product pair independently; no thresholds, retrieval, or forced 1:1 matching. Persist canonical pair classifications with both immutable revision IDs and component IDs. A reversed target/reference reuses the pair label/evidence, but runs directional coverage separately.

Strict pair response: qualified left/right IDs, component type, label, concise reason, and exact quoted substring from both source items. `NE` may omit citations but requires reason. Validate IDs, enums, shape, and evidence against source snapshots. Retry once; then persist `ERROR`. No LLM aggregate.

## Directional coverage

Evaluate each target item against all counterpart items labelled `SETARA` or `BERKAITAN`, in both directions. Never truncate candidate sets.

- Any relevant pair `NE`/`ERROR` yields coverage `NE`, unless there is a valid `SETARA` pair, then coverage is deterministic `FULL`.
- If every pair is evaluable and `BERBEDA`, coverage is deterministic `NONE`.
- If candidates are all `BERKAITAN`, call model once per target using the complete candidate list. If context cannot fit, record `NE` (`context_limit`), never omit candidates.
- Group evidence must cite exact target substrings and valid candidate IDs. `FULL`: covered evidence, no missing aspects. `PARTIAL`: both covered and missing. `NONE`: missing only. `NE`: reason.
- Coverage does not change pair labels. Multiple related pairs can collectively cover a target without becoming individually equivalent.

## Calls and retries

Same retry policy as Layer 2: one retry per failed/invalid unit. Preview hard maximum: `2 × (pair count + eligible group calls)`. Eligible group calls can be bounded by pair plan: at most one per target item, per component type, per direction, when only `BERKAITAN` candidates remain. Avoid automatic repeat from dashboard reruns; user button triggers one run, an active run blocks another.

## Persistence and interface

Separate append-only tables `l3_runs`, `l3_pairs`, `l3_coverage` in shared SQLite file; never mutate L1/L2 records. Record both snapshot revisions, target direction, model/prompt/rubric versions, status, counts, and timestamps. Save results incrementally; distinguish failed, partial, and unprocessed units. UI: target/reference selection, eligibility warnings, call estimate and explicit data-transfer consent, separate pair matrix and A-by-B/B-by-A coverage, filters, source text/evidence/reason, error states, JSON export. Hide internal identifiers from primary labels; retain in details/export.

Aggregate by component type and direction only. Report every label count and denominator, evaluability, item counts, pair counts, coverage counts. No combined RPS score or ranking.

## Tests and audit

Software tests use deterministic fake adapters only and cover Cartesian pair count, same-type restriction, duplicates, different-university gate, empty sides, exact quote/ID validation, malformed response, retries, partial/fatal run, persistence, reverse-direction coverage reuse, one-to-many group FULL, and dashboard preview/filter/export/error states. Stub results are never represented as model evidence.

Live audit, after pair and maximum call estimate are known: run only explicitly approved pair; retain outputs in an isolated audit run store; inspect every pair/group for source citation fidelity, label-contract compliance, and unsupported claims. Report technical validity separately from semantic plausibility. One model run cannot establish academic correctness. Do not auto-correct model outputs.

## Data readiness

Current fixture inventory contains `sample-rps.json` (synthetic) and `rps-perancangan-basis-data.json` (one mapped course). They are not an eligible, evidence-backed inter-university pair. Do not compare the synthetic sample with the mapped fixture or send either as a purported real pair. A live Layer 3 run remains blocked until a second real, eligible RPS snapshot is supplied and its call estimate is shown for approval.