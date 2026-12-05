# 07 — Web prototype design

**Stack:** Streamlit (Python) + Plotly + SQLite. Single-user lokal; fungsi utama adalah research dashboard dan evidence review, bukan LMS. Seluruh wireframe berikut konseptual; bukan UI yang telah diimplementasikan.

## 1. Information architecture & progressive release

```text
RPS Quality Analyzer
├── Overview
├── RPS Repository
│   ├── Import JSON
│   └── Detail & revisions
├── Layer 1 · Standards Assessment       [P1]
├── Layer 2 · Internal Alignment         [P2]
├── Layer 3 · External Comparison        [P3]
├── Analysis History / Reports           [P1+]
└── Rubric & Methodology                  [P1+]
```

P1 hanya aktifkan menu Overview, Repository, Layer 1, History, Rubric. P2 tambah Layer 2 dan profil Bloom. P3 tambah Layer 3 dan integrated overview. Menu yang belum tersedia dapat disembunyikan atau diberi teks "belum diimplementasikan", bukan menampilkan hasil mock sebagai hasil real. Semua tombol harus menjalankan aksi nyata.

## 2. Global design system

- Bahasa Indonesia; istilah teknis Inggris pada subtitle. Desktop-first 1280px, sidebar ~240px, main area max 1280px; mobile stack dan horizontal scroll khusus tabel/matrix.
- Background #F8FAFC, surface #FFFFFF, text #0F172A, secondary #475569, primary #1D4ED8. Status: green #166534 + label PASS/FULL, amber #92400E + PARTIAL, red #B91C1C + FAIL/NONE, slate #475569 + NE, ERROR icon + teks. Jangan menyamakan NONE dengan kegagalan mutu dalam Layer 3; label "Tidak ada padanan".
- Typography system sans 14–16 px body, heading 24–28px, spacing 8/16/24. Light theme. Focus visible, status bukan warna saja; chart punya tabel alternatif, evidence drawer menggunakan teks selectable.
- Header selalu tampilkan RPS/revision, run status, model/rubric version; tooltip definisi skor dan denominator. Tidak ada university leaderboard, gauge kualitas keseluruhan atau radar campuran konstruk.

## 3. User flow

```mermaid
flowchart TD
 A[Repository] --> B[Import structured JSON]
 B --> C{Schema valid?}
 C -->|No| E[Field errors / correct JSON]
 E --> B
 C -->|Yes| D[Preview / confirm source transcription]
 D --> F[Save revision]
 F --> G[Layer 1 select RPS & run]
 G --> H[Progress / result]
 H --> I[Matrix / inspect evidence / review]
 I --> J[Export / history]
 F --> K[Layer 2 in P2]
 F --> L[Select reference RPS in P3]
 K --> J
 L --> J
```

## 4. Screen specifications

### 4.1 Overview — `/home` logical page

```text
┌ Sidebar ─────────┬ Overview ──────────────────────────────────────┐
│ Repository      │ RPS Quality Analyzer                           │
│ Layer 1         │ [RPS stored] [Groups] [Completed runs]          │
│ History         │ Recent analyses: RPS | Layer | Status | Open    │
│ Rubric          │ Group filter: [All]                             │
│                 │ [Import JSON] [Start Layer 1]                   │
└─────────────────┴──────────────────────────────────────────────────┘
```

Counts from database; zero state explains next step. P3: overview for selected revision with distinct cards L1 structural/formulation, L2 pair/group, L3 comparison against selected reference; no arithmetic aggregation.

### 4.2 Repository — import and revision detail

```text
Repository                                  [Import structured JSON]
Filters: [University] [Study program] [Search course]
Course         University   CPMK  Sub-CPMK  Materi  [Open]
[actual imported data only; illustrative row omitted]

Import drawer/page
[Select .json] [Download example]
Schema checks: errors by JSON path; preview metadata and nested CPMK/Sub-CPMK/materi
Input checks: field wajib, teks CPMK/Sub-CPMK nonkosong, ID internal unik. Daftar kosong tidak ditafsirkan otomatis sebagai komponen sumber absent.
[ ] Saya telah memeriksa transkripsi terhadap sumber
[Save revision] (disabled until valid + verified)
```

No PDF upload or auto extraction. Data correction uses new JSON revision or structured form later; v1 supports import revised JSON. Tampilkan metadata dokumen dan hierarki CPMK/Sub-CPMK/materi. Metode ditampilkan sebagai data sumber saja. CPL dan relasi terpisah tidak tersedia di schema minimum; hubungan yang ada mengikuti hierarki nested. Revisions immutable di penyimpanan aplikasi.

### 4.3 Layer 1 — primary release

```text
Layer 1 · Standards-Based Quality Assessment (P1, not implemented)
Select an imported synthetic fixture; real RPS import pending authorization.
Run state and results are runtime data, not static mock values.

Show only persisted rubric results; omit the structural-checks table.
Empty, loading, and error states are required.
Each result links to the original nested item text; document page is optional and not assumed.
```

Build st.dataframe or selectable table plus ID/criterion selectbox (avoid unsupported custom click); Plotly categorical heatmap optional, not continuous heatmap for NE. Matrix row score shown as earned/possible and evaluable count. Structural findings table status, rule, reason, related IDs. Review form records reviewer name/pseudonym, label override and reason, immutable machine output visible alongside. No AI editing original item.

### 4.4 Layer 2 — internal alignment

```text
Layer 2 · Internal Alignment (future, disabled)
Illustrative layout only; do not display sample results as actual output.
Nested hierarchy: CPMK → Sub-CPMK → Materi
Pair and group results limited to supplied JSON; source completeness unknown.
```

Use nested hierarchy tree/expanders. Group analysis limited to supplied nested pairs; show an empty-data state when no child items exist. Do not imply source mapping completeness.

### 4.5 Layer 3 — external comparison

```text
Layer 3 · External Comparison (future, disabled)
Illustrative layout only; do not display sample results as actual output.
Choose two imported RPS from different universities; confirm comparable course group.
Show pair matrix and directional coverage only when authorized and implemented.
```

Matrix legend SETARA/BERKAITAN/BERBEDA/NE/ERROR. Group coverage table shows target ID, supporting IDs (multiple allowed), label, covered/missing aspects. Swap direction uses existing pair matrix and stored reverse group coverage; no silent rerun. Show dedup/excluded units and context warnings. Bloom comparison highlights differences without interpreting hierarchy as quality ranking.

### 4.6 History & rubric

History filters by layer, course, status, version, date; open run from stored snapshot even if a new revision exists. Export JSON full result and CSV tables; include provenance and run config. Rubric page read-only versioned matrix and links to source; state "rubrik adaptasi penelitian, bukan rubrik akreditasi resmi". Method page describes model, no benchmark, limitations, and current scope exclusions. Expert review/annotation UI is out of scope.

## 5. UX state rules

| State | Behavior |
|---|---|
| No dataset | Show import CTA and sample JSON |
| Invalid import | Show path errors; no save |
| Ready | Run enabled if eligible and worker idle |
| Queued/running | Poll stored status; show processed/total, cancel, no fake percentages |
| Partial/failed | Show technical errors and partial denominators; retry creates new run |
| Cancelled | Retain finished results; unprocessed not considered academic gaps |
| Succeeded | Show final aggregate, export enabled |
| No evaluable data | Show NE and why, not 0% or 100% |
| Old run | Label snapshot/versions; no overwrite |

Use st.session_state for selections only; database is source of truth. Worker state persists across UI rerun. Poll with Streamlit fragment/timed refresh where supported, otherwise explicit refresh. Long inference does not block UI. Avoid storing loaded model in per-session state; worker owns it. See service contracts for state machine.
