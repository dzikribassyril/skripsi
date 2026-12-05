# RPS Quality Analyzer — Design Package v1.0

**Baseline:** 28 November 2026  
**Status:** Proposed system design; workspace schema v1.1 and deterministic Layer 1 foundation implemented, not expert-validated. Experimental extraction design v1.2 is specified below; implementation and validation status must be reported separately. Original ZIP preserved as the v1.0 source baseline.  
**Decision:** Potential future primary thesis methodology, subject to methodological and manuscript reconciliation.

This package is the current design reference for development of the new analyzer. It does not replace the existing extraction pipeline, notebooks, outputs, or thesis manuscript. Those remain evidence of prior work and must not be silently reinterpreted as results from this design.

## Reading order

1. `01-system-architecture.md` — scope and architecture.
2. `02-data-design.md` — simplified nested input matching the existing dataset, document metadata, validation and persistence.
3. `03-layer-1-standards-assessment.md` — first implementation target.
4. `04-layer-2-internal-alignment.md` — future Layer 2.
5. `05-layer-3-external-comparison.md` — future Layer 3.
6. `06-shared-nlp-engine.md` — model, output contracts, Bloom.
7. `07-web-design.md` — staged UI.
8. `08-service-contracts.md` — services, jobs, persistence, exports.
9. `09-roadmap-validation.md` — phases and acceptance gates.
10. `10-references.md` — traceability and limitations.
11. `sample-rps.json` — synthetic schema fixture.
12. `research/data/fixtures/rps-perancangan-basis-data.json` — test copy mapped from processed RPS data; not the raw document.
13. `AGENTS.md` — package-specific implementation constraints.
14. `CHANGELOG.md` — baseline and confirmed workspace decisions.
15. `WORKSPACE-DECISIONS.md` — current simplified schema and implementation scope.
16. `workspace-mapping.md` — mapping to current workspace, P0/P1 work order, deferrals.

## Confirmed working decisions (28 November 2026)

- Treat this package as a candidate future primary methodology, still subject to adaptation; do not update thesis claims until explicitly reconciled.
- **Superseded 29 November 2026:** Experimental PDF/DOCX extraction and rule/model hybrid component identification are approved as an optional input path. Manually prepared canonical JSON remains supported. See the v1.2 addendum below; existing extraction artifacts remain prior experiments.
- Expert assessment/validation is excluded from the current analyzer design and implementation scope. Do not add expert review, annotations, or human-vs-model evaluation UI/workflows unless separately authorized. Describe implemented results as machine-generated/prototype outputs, not expert-validated or scientifically validated.
- Keep `Qwen/Qwen3-8B` as the planned fixed model. Do not silently substitute the existing `Qwen3-Embedding-0.6B`. Runtime/model smoke testing is pending; until available, use deterministic stub adapters strictly for software tests, never as NLP results.
- Implement P0 foundation and Layer 1 (P1) first. Layers 2 and 3 stay disabled until separately authorized and acceptance gates are met.
- Exclude learning methods and assessment from the current analysis scope. Do not create cross-component comparisons involving methods. They may be reconsidered only after a research-scope decision.

## v1.2 experimental extraction addendum (29 November 2026)

This addendum supersedes conflicting extraction deferrals in historical v1 documents and workspace notes. It is an approved design change, not evidence of implementation, accuracy, model execution, or validation.

- Accept PDF with extractable text and DOCX as optional inputs. OCR is excluded; scanned or unreadable pages require manual preparation or correction. Preserve the original source unchanged.
- Use deterministic extraction and rules alongside optional model-assisted component identification. Extraction, model suggestions, and errors remain provisional; do not silently infer missing content, metadata, completeness, or relationships. Preserve source wording and duplicates; keep unassigned or uncertain relationships unknown rather than inventing hierarchy.
- Obtain explicit user consent before processing a document. Obtain separate explicit consent before sending document text to a model endpoint or running inference; identify the recipient and scope of text. No model call is automatic. Existing runtime authorization requirements remain applicable.
- Present extracted source and proposed canonical data for user review and correction. Save an immutable canonical snapshot only after explicit user confirmation and successful existing schema validation. User review is input correction, not expert annotation or scientific validation. If uncertainty cannot be represented faithfully in the canonical schema, leave it unresolved for manual correction; do not force a link merely to save.
- Reject unsupported, unreadable, or failed inputs visibly; retain original files and provisional information without manufacturing evidence. Follow existing snapshot and analysis contracts after confirmation. Methods and assessment remain outside analysis scope.
- Tests and observed results must distinguish parser/rule tests, stub tests, real model execution, and any independent validation. No accuracy or validation claim without evidence. Manuscript reconciliation remains pending.

## Relationship to current workspace

- Existing experiments: `research/notebooks/01_ekstraksi_dokumen_rps.ipynb` through `04_komparasi_5mk_embedding.ipynb`, existing `research/src/`, `research/data/`, and `research/outputs/`.
- New analyzer implementation: `research/src/rps_analyzer/` (planned; keep isolated from legacy extraction modules).
- Synthetic fixtures: `research/data/fixtures/`.
- Tests: `research/tests/`; new analyzer tests should be isolated under `research/tests/rps_analyzer/`.
- This design package: `research/docs/system-design/v1/`.

## Status

P0 validator and SQLite snapshot repository are implemented in this workspace. The deterministic Layer 1 foundation is implemented. Nothing here is evidence of model-scored Layer 1, execution on real RPS datasets, or scientific validation. Expert validation is outside the current analyzer scope. Record implementation versions and actual model/runtime details only when observed.
