# 10 — References, traceability & limitations

References checked 28 November 2026. This file distinguishes source claims and design decisions. No official standard defines the complete matrix, 0–2 scale, weighting, or NLP algorithms proposed here.

## 1. Public references

| ID | Source & access | What it supports | Limits |
|---|---|---|---|
| S1 | ASEAN University Network (2020), [Guide to AUN-QA Assessment at Programme Level v4.0](https://www.aunsec.org/application/files/2816/7290/3752/Guide_to_AUN-QA_Assessment_at_Programme_Level_Version_4.0_4.pdf), printed pp. 16, 19–20; [resources](https://www.aunsec.org/discover-aun/thematic-networks/aun-qa/aun-qa-resources-and-publications) | Criterion 1.2 appropriate course outcomes & alignment with programme outcomes; explanation of observable and measurable outcomes; 2.1 course specifications; 2.2 constructive alignment | Programme-level, evidence of implementation, not direct RPS text scoring. 1.1 specifically programme outcomes, not direct CPMK rubric; 2.5 concerns sequencing courses, not internal weekly material order. |
| S2 | Ditjen Diktiristek, Direktorat Pembelajaran dan Kemahasiswaan (2024), *Panduan Penyusunan Kurikulum Pendidikan Tinggi Mendukung Merdeka Belajar–Kampus Merdeka Menuju Indonesia Emas*, Edisi V. [Official catalogue](https://dikti.go.id/library/book/panduan-penyusunan-kurikulum-pendidikan-tinggi-mendukung-merdeka-belajar-kampus-merdeka-menuju-indonesia-emas), [PDF on FMIPA Unpad](https://fmipa.unpad.ac.id/wp-content/uploads/2024/07/Buku-Panduan-KPT-2024-Direktorat-Pembelajaran-dan-Kemahasiswaan.pdf), [readable copy](https://fliphtml5.com/auwse/mjdt/Buku-Panduan-KPT-2024-Direktorat-Pembelajaran-dan-Kemahasiswaan/) | CPMK/Sub-CPMK formulation, SMART Sub-CPMK, analysis of learning, material as elaboration of bahan kajian, RPS planning | Official catalogue verified; direct large PDF fetch failed in this session, relevant sections checked in readable copy. Confirm exact printed pagination in official PDF before thesis citation. Guide predates 2025 regulation, do not treat it as latest binding law. |
| S3 | Quality Matters, [Higher Education Rubric](https://qualitymatters.org/qa-resources/rubric-standards/higher-ed-rubric) Seventh Edition (site notes v2.0); [public Seventh Edition criteria at Indiana University](https://ooe.iu.edu/program-support/quality-matters/qm-rubric.html) | 2.1–2.3 outcome measurability, coherence and clarity/learner orientation; 4.1 contribution of materials to outcomes | Online/hybrid course design, not accreditation RPS. Only relevant principles adapted; no official QM weights or certification threshold applied. |
| S4 | [Permendiktisaintek 39/2025](https://peraturan.bpk.go.id/Details/333967/permendikti-saintek-no-39-tahun-2025), [PDF Pasal 12 dan 24](https://peraturan.bpk.go.id/Download/396522/permendiktisaintek-no-39-tahun-2025.pdf), [perubahan 10/2026](https://peraturan.bpk.go.id/Details/352678/permendikti-saintek-no-10-tahun-2026) | Planning includes learning goals, strategy/method, and assessment; scope of full evaluation broader than present study | No prescribed scoring matrix for three components. 2026 amendment changes other articles, not Article 12. |
| S5 | Anderson, L. W., & Krathwohl, D. R. (eds.) (2001). *A Taxonomy for Learning, Teaching, and Assessing: A Revision of Bloom's Taxonomy of Educational Objectives*. Longman. | Cognitive taxonomy C1–C6 as conceptual framework | Original book not directly inspected in this turn; bibliographic reference to verify for thesis. Does not prescribe numeric quality scores. |
| S6 | [Qwen3-8B model card](https://huggingface.co/Qwen/Qwen3-8B) | Instruction/chat template, non-thinking switch, model details | No proof of accuracy on RPS. Greedy/4-bit configuration is our design decision; actual reproducibility and hardware require testing. |

## 2. Supplied internal reference

| ID | Document | Relevant location | Application |
|---|---|---|---|
| I1 | `Business Requirements Document Dashboard OBE(1).pdf`, v1.2 | §2.1 (RPS and mapping); §5.3 (dosen pengampu) | Input component organization and OBE context |
| I2 | `FSD_Dashboard_OBE_FTG_Unpad.docx.pdf`, draft v0.4 | FR-005–FR-008 pp.15–19; OI-27/28 p.52 | Structural mapping and review workflow reference. FR-007 coverage rule has proposed status. OI-27 checklist and OI-28 official template remain open. |

I1/I2 reviewed from supplied files for relevant sections. Bank Soal and Profil CPL Lulusan BRDs do not form a normative source of L1 scoring in this design; assessment and graduate outcome evaluation are out of scope. Do not claim official Unpad approval. Rules limiting one CPMK parent in FSD are not assumed universal.

## 3. Traceability matrix

| Indicator/module | Basis | Status |
|---|---|---|
| ST01–03 | S2; S1 1.2/2.1 partial | Adapted structural presence in supplied nested data; source completeness not encoded |
| ST04 | S2 analysis/mapping; I2 FR-006 | Proposed cross-university rule, many-to-many permitted |
| ST05 | S2 weekly plan; I2 FR-007 | Proposed scope-specific rule, not universal accreditation requirement |
| LO01–02 | S1 C1 explanation; S2 SMART; S3 2.3 | Adapted textual rubric |
| LO03 | S2 Specific | Adapted, relative to wording/context; explicit granularity is not in the minimum schema |
| LO04 | S2 Measurable; S1 C1 explanation; S3 2.1/2.2 | Potential demonstrability, not measured achievement |
| LC01–02 | S2 material definition and elaboration | Operationalized clarity/informativeness by researcher; no normative breadth/quality claim |
| L2 pair/group | S2 analysis of learning, S1 1.2 and 2.2, S3 2.2/4.1 | Partial internal coherence only, not complete constructive alignment |
| Bloom | S5, S2 | Descriptive classification, not quality ordinal score |
| L3 semantic/coverage | Research design | No official accreditation thresholds; relative benchmarking only |

## 4. Validity boundaries

The source standards establish why appropriate outcomes, aligned structure and relevant learning content matter, not how Qwen should score RPS. The exact rubric descriptors, equal weights, abstention, coverage rules and thresholds are author-designed. The simplified input schema does not record source transcription completeness; findings apply only to supplied JSON. Expert content validation and agreement testing are required. No document extraction, no actual outcome data, no pedagogy/assessment evaluation, no discipline-specific normative content reference. LC scores mean documentation quality, not correctness/currentness of all material. Full/partial alignment scores represent documented content, not actual teaching. If official references change, pin the research rubric and note the update rather than changing older results.
