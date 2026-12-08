"""Local Streamlit dashboard for instructor-oriented RPS assessment."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import uuid
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

import streamlit as st

from rps_analyzer.layer1 import RUBRIC, aggregate, plan
from rps_analyzer.layer2 import plan as layer2_plan
from rps_analyzer.layer2_store import Layer2Store
from rps_analyzer.layer3 import plan as layer3_plan
from rps_analyzer.layer3_store import Layer3Store
from rps_analyzer.layer3_hierarchy_store import HierarchyStore
from urllib.parse import urlsplit
from rps_analyzer.openai_compatible_adapter import OpenAICompatibleAdapter
from rps_analyzer.run_store import RunStore
from rps_analyzer.schema import ValidationError, validate_payload
from rps_analyzer.storage import SnapshotStore

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = ROOT / "data" / "rps_analyzer.sqlite3"


def _load_local_env(path: Path) -> None:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return
    for number, line in enumerate(lines, 1):
        entry = line.strip()
        if not entry or entry.startswith("#"):
            continue
        if entry.startswith("export "):
            entry = entry[7:].lstrip()
        key, separator, value = entry.partition("=")
        key = key.strip()
        if not separator or not key or not key.replace("_", "").isalnum():
            raise ValueError(f"Invalid environment entry in {path.name} at line {number}")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        os.environ.setdefault(key, value)


_load_local_env(ROOT / ".env")
DB_PATH = Path(os.environ.get("RPS_ANALYZER_DB", str(DEFAULT_DB))).expanduser()
st.set_page_config(page_title="Dashboard Analisis RPS", page_icon=None, layout="wide")
st.title("Dashboard Analisis RPS")

try:
    snapshots = SnapshotStore(DB_PATH)
    runs = RunStore(DB_PATH)
except (OSError, ValueError) as error:
    st.error(f"Database tidak dapat dibuka: {error}")
    st.stop()

pages = ["Repository RPS", "Standards-Based Quality Assessment", "Internal Alignment", "External Comparison", "Rubrik", "History"]
if "dashboard_page" not in st.session_state:
    st.session_state.dashboard_page = pages[0]
page = st.segmented_control("Halaman", pages, key="dashboard_page", selection_mode="single", width="stretch") or pages[0]


def revisions() -> list[dict[str, Any]]:
    return snapshots.list_revisions()


def course_label(revision: dict[str, Any]) -> str:
    return f"{revision['nama']} · {revision['universitas']}"


def _all_runs(store: RunStore) -> list[dict[str, Any]]:
    with store._connection() as db:
        run_ids = [row[0] for row in db.execute("SELECT run_id FROM l1_runs ORDER BY started_at DESC")]
    return [store.get_run(run_id) for run_id in run_ids]


def _runs_csv(history: list[dict[str, Any]]) -> str:
    import csv
    import io
    output = io.StringIO(newline="")
    fields = ("run_id", "revision_id", "model", "status", "started_at", "finished_at", "processed", "total", "seed", "prompt_version", "model_revision")
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    writer.writerows({field: run.get(field) for field in fields} for run in history)
    return output.getvalue()


def _latest_successful(store: RunStore, revision_id: str) -> dict[str, Any] | None:
    candidates = [run for run in _all_runs(store) if run["revision_id"] == revision_id and run["status"] in {"SUCCEEDED", "PARTIAL"}]
    return candidates[0] if candidates else None


def start_run(revision_id: str, adapter: Any) -> None:
    run_id = runs.register(revision_id, adapter)
    def work() -> None:
        try:
            RunStore(DB_PATH).execute(revision_id, adapter, authorized=True, run_id=run_id, registered=True)
        except Exception:
            with runs._connection() as db:
                db.execute("UPDATE l1_runs SET status='FAILED' WHERE run_id=? AND status IN ('QUEUED','RUNNING')", (run_id,))
    try:
        threading.Thread(target=work, name="rps-assessment", daemon=True).start()
    except Exception:
        with runs._connection() as db:
            db.execute("UPDATE l1_runs SET status='FAILED' WHERE run_id=? AND status='QUEUED'", (run_id,))
        raise


def _criterion(criterion_id: str, item_type: str) -> dict[str, Any] | None:
    return next((item for item in RUBRIC["rubrics"][item_type] if item["id"] == criterion_id), None)


def _criterion_name(criterion_id: str) -> str:
    return next((criterion["name"] for group in RUBRIC["rubrics"].values() for criterion in group if criterion["id"] == criterion_id), criterion_id)


def _kind_name(item_type: str) -> str:
    return {"cpmk": "CPMK", "sub_cpmk": "Sub-CPMK", "materi": "Materi"}.get(item_type, item_type)


def _component_text(payload: dict[str, Any], item_id: str) -> tuple[str, str] | None:
    for course in payload["mata_kuliah"]:
        for index, cpmk in enumerate(course["cpmk"], 1):
            if cpmk["id"] == item_id:
                return f"CPMK {index:02d}", cpmk["teks"]
            for sub_index, sub in enumerate(cpmk["sub_cpmk"], 1):
                if sub["id"] == item_id:
                    return f"Sub-CPMK {index:02d}.{sub_index:02d}", sub["teks"]
                for material_index, material in enumerate(sub["materi"], 1):
                    if f"{sub['id']}:materi:{material_index - 1}" == item_id:
                        return f"Materi {index:02d}.{sub_index:02d}.{material_index:02d}", material
    return None


def _find_source_text(payload: dict[str, Any], item_id: str) -> str | None:
    for course in payload["mata_kuliah"]:
        for cpmk in course["cpmk"]:
            if cpmk["id"] == item_id:
                return cpmk["teks"]
            for sub in cpmk["sub_cpmk"]:
                if sub["id"] == item_id:
                    return sub["teks"]
                for index, material in enumerate(sub["materi"]):
                    if f"{sub['id']}:materi:{index}" == item_id:
                        return material
    return None


def _score_label(score: float | None) -> str:
    return "Belum dapat dihitung" if score is None else f"{score:g}%"


def _interpretation(run: dict[str, Any]) -> dict[str, Any]:
    grouped: dict[str, list[dict[str, Any]]] = {kind: [] for kind in ("cpmk", "sub_cpmk", "materi")}
    for item in run["items"]:
        for cell in item["criteria"] or []:
            grouped[item["item_type"]].append({**cell, "item_id": item["item_id"], "item_error": item["error"]})
    return {"cells": grouped, "profiles": run["summary"]["by_type"] if run["summary"] else aggregate([cell for cells in grouped.values() for cell in cells])}


def _group_cells_by_item(cells: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for cell in cells:
        grouped.setdefault(cell["item_id"], []).append(cell)
    return grouped


def _recommendation(cell: dict[str, Any]) -> str:
    if cell["status"] == "NE":
        return "Periksa kecukupan konteks dan transkripsi sumber. NE berarti bukti belum cukup untuk memberi skor, bukan kekurangan mutu."
    if cell["score"] == 0:
        return "Tinjau kembali rumusan pada kriteria ini. Perjelas unsur yang disebut dalam alasan tanpa mengubah maksud capaian."
    if cell["score"] == 1:
        return "Perbaiki bagian yang masih ambigu sesuai alasan penilaian, lalu pastikan rumusan tetap sesuai tingkat komponen."
    return "Pertahankan aspek yang sudah terpenuhi."


def _render_component_recommendation(run: dict[str, Any], kind: str, item_id: str, text: str, cells: list[dict[str, Any]]) -> None:
    eligible = [cell for cell in cells if cell["status"] in {"SCORED", "NE"}]
    if not eligible:
        st.caption("Saran tidak tersedia karena tidak ada hasil kriteria yang dapat digunakan.")
        return
    endpoint = os.getenv("OPENAI_BASE_URL", "")
    model = os.getenv("OPENAI_MODEL", "")
    parsed = urlsplit(endpoint)
    provider = parsed.hostname or "belum dikonfigurasi"
    configured = parsed.scheme in {"http", "https"} and bool(parsed.hostname and model)
    key = f"recommendation-{run['run_id']}-{kind}-{item_id}"
    st.caption(f"Teks komponen dan temuan selain ERROR dikirim ke {provider}, model {model or 'belum dikonfigurasi'}. Saran tersimpan hanya selama sesi ini; tidak mengubah RPS atau skor.")
    consent = st.checkbox(f"Saya menyetujui pengiriman data komponen ini ke {provider}.", key=f"{key}-consent-{endpoint}-{model}")
    if st.button("Buat saran", key=f"{key}-button", disabled=not configured or not consent):
        try:
            findings = [{field: cell[field] for field in ("criterion_id", "status", "score", "reason", "evidence")} for cell in eligible]
            with st.spinner("Membuat saran..."):
                result = OpenAICompatibleAdapter(timeout=90).generate_json("layer1_recommendation", {"item_type": kind, "original_text": text, "findings": findings}, config={"authorized": consent})
            st.session_state[key] = {"result": result, "provider": provider, "model": model}
        except Exception as error:
            st.error(f"Saran gagal dibuat ({type(error).__name__}). Saran template tetap tersedia.")
    saved = st.session_state.get(key)
    if saved:
        st.caption(f"Saran model {saved['model']} melalui {saved['provider']}. Periksa kembali sebelum digunakan.")
        st.write(saved["result"]["advice"])
        if saved["result"]["example"].strip():
            st.write("Contoh tentatif, bukan perubahan otomatis:", saved["result"]["example"])


def _validate_narrative(result: Any) -> dict[str, str]:
    fields = ("summary", "strengths", "improvements", "recommended_actions")
    if not isinstance(result, dict) or set(result) != set(fields):
        raise ValueError("format ringkasan tidak sesuai")
    for field in fields:
        if not isinstance(result[field], str) or len(result[field]) > 1800:
            raise ValueError("teks ringkasan tidak valid")
    return result


def _render_narrative(run: dict[str, Any], report: dict[str, Any]) -> None:
    state_key = f"narrative-{run['run_id']}"
    if state_key not in st.session_state:
        st.session_state[state_key] = None
    if st.button("Buat ringkasan naratif", key=f"generate-{run['run_id']}", disabled=run["status"] not in {"SUCCEEDED", "PARTIAL"}):
        try:
            profile = {kind: {key: value for key, value in item.items() if key in {"score", "scored_cells", "evaluability", "status_counts", "criteria"}} for kind, item in report["profiles"].items()}
            findings = [{key: cell[key] for key in ("item_id", "criterion_id", "item_type", "status", "score", "reason", "evidence")} for cells in report["cells"].values() for cell in cells]
            result = OpenAICompatibleAdapter(timeout=90).generate_json("layer1_summary", {"summary": profile, "findings": findings}, config={"authorized": True})
            st.session_state[state_key] = _validate_narrative(result)
        except Exception as error:
            if isinstance(error, (ValueError, PermissionError)):
                st.error(f"Ringkasan naratif gagal dibuat: {error}. Temuan terstruktur tetap tersedia.")
            else:
                st.error(f"Ringkasan naratif gagal dibuat ({type(error).__name__}). Temuan terstruktur tetap tersedia.")
    if st.session_state[state_key]:
        narrative = st.session_state[state_key]
        st.caption("Ringkasan otomatis dari hasil tersimpan. Bukan validasi akademik.")
        for field, title in (("summary", "Ringkasan"), ("strengths", "Kekuatan"), ("improvements", "Perlu ditinjau"), ("recommended_actions", "Saran tindak lanjut")):
            if not narrative[field].strip():
                continue
            st.markdown(f"**{title}**")
            st.write(narrative[field])


def _render_interpretation(run: dict[str, Any]) -> None:
    report = _interpretation(run)
    profiles = report["profiles"]
    st.subheader("Ringkasan")
    _render_narrative(run, report)

    st.subheader("Profil komponen")
    snapshot = snapshots.load(run["revision_id"])
    tasks = plan(snapshot)
    for kind, title in (
        ("cpmk", "Capaian Pembelajaran Mata Kuliah (CPMK)"),
        ("sub_cpmk", "Sub Capaian Pembelajaran Mata Kuliah (Sub-CPMK)"),
        ("materi", "Materi pembelajaran"),
    ):
        with st.expander(title, expanded=True):
            profile = profiles.get(kind)
            kind_tasks = [task for task in tasks if task["item_type"] == kind]
            kind_items = [item for item in run["items"] if item["item_type"] == kind]
            if not kind_tasks:
                st.info("Tidak ada item pada snapshot untuk komponen ini. Data kosong tidak membuktikan komponen tidak ada di dokumen sumber.")
                continue
            errors = [item for item in kind_items if item["status"] == "ERROR"]
            pending = len(kind_tasks) - len(kind_items)
            if pending > 0:
                st.info(f"{pending} item belum selesai diproses.")
            for item in errors:
                source = _component_text(snapshot, item["item_id"])
                name = source[0] if source else item["item_id"]
                st.error(f"{name}: penilaian gagal setelah {item['attempts']} percobaan. {item['error'] or 'Tanpa detail tambahan.'}")
            if not profile or profile["evaluability"] is None:
                st.info("Belum ada keluaran kriteria yang dapat ditampilkan untuk komponen ini.")
                continue
            counts = profile["status_counts"]
            st.write(f"**Skor:** {_score_label(profile['score'])} · **Cakupan:** {profile['evaluability']:.0%} · **Sel berskor:** {profile['scored_cells']} · **NE:** {counts.get('NE', 0)} · **Error:** {counts.get('ERROR', 0)}")
            by_criterion = []
            for criterion_id, score in profile["criteria"].items():
                criterion = _criterion(criterion_id, kind)
                by_criterion.append({"Kriteria": criterion["name"] if criterion else criterion_id, "Skor": _score_label(score)})
            if by_criterion:
                st.dataframe(by_criterion, hide_index=True, width="stretch")
            cells = report["cells"][kind]
            if not cells:
                st.info("Item belum memiliki keluaran kriteria.")
            for item_id, item_cells in _group_cells_by_item(cells).items():
                source = _component_text(snapshot, item_id)
                component_name, component_text = source if source else ("Komponen", "Teks tidak ditemukan di snapshot.")
                with st.expander(f"**{component_name}** : {component_text}"):
                    for i, cell in enumerate(item_cells, 1):
                        score_label = str(cell["score"]) if cell["score"] is not None else cell["status"]
                        criterion = _criterion(cell["criterion_id"], kind)
                        criterion_name = criterion["name"] if criterion else cell["criterion_id"]
                        with st.expander(f"**Kriteria**: {criterion_name} ({score_label})"):
                            st.write(f"**Skor:** {score_label} ({cell['reason']})")
                            if cell["evidence"]:
                                st.markdown("**Bukti** :")
                                for citation in cell["evidence"]:
                                    st.text("- " + citation["quote"])
                            else:
                                st.caption("Keluaran tidak menyertakan kutipan bukti.")
                            if cell["status"] == "ERROR":
                                st.error(f"Kegagalan teknis: {cell['item_error'] or 'tanpa detail tambahan'}")
                            else:
                                advice = cell.get("recommendation", "").strip() if cell["status"] == "SCORED" and cell["score"] in (0, 1) else ""
                                st.markdown("**Saran** : " + (advice or _recommendation(cell)))

def _render_structure(payload: dict[str, Any]) -> None:
    st.subheader("Pemeriksaan struktur")
    descriptions = {
        "ST01": "Rumusan CPMK tersedia: memeriksa apakah data memuat minimal satu CPMK.",
        "ST02": "Rumusan Sub-CPMK tersedia: memeriksa apakah ada Sub-CPMK di bawah CPMK.",
        "ST03": "Materi tersedia: memeriksa apakah ada materi tercatat di bawah Sub-CPMK.",
        "ST04": "Hubungan CPMK–Sub-CPMK: memeriksa susunan hierarki pada JSON.",
        "ST05": "Hubungan Sub-CPMK–materi: memeriksa susunan hierarki pada JSON.",
    }
    st.dataframe([{"Kriteria": descriptions[check["criterion_id"]], "Hasil struktur": "Terpenuhi pada data" if check["status"] == "PASS" else "Tidak terpenuhi pada data"} for check in structural_checks(payload)], hide_index=True, width="stretch")
    st.caption("Pemeriksaan ini menilai struktur JSON yang diberikan, bukan kelengkapan dokumen sumber.")


def _latest_revision_per_course(revisions_list: list[dict[str, Any]]) -> list[dict[str, Any]]:
    latest: dict[tuple[str, str], dict[str, Any]] = {}
    for revision in revisions_list:
        identity = (revision["nama"], revision["universitas"])
        latest.setdefault(identity, revision)
    return list(latest.values())


def _candidate_rows(draft: dict[str, Any]) -> dict[str, list[dict[str, str]]]:
    rows: dict[str, list[dict[str, str]]] = {kind: [] for kind in ("CPMK", "Sub-CPMK", "Bahan Kajian")}
    for source, candidates in (("aturan", draft["rule_candidates"]), ("model", draft["model_candidates"])):
        for candidate in candidates:
            kind = candidate.get("component")
            text = candidate.get("text") if source == "aturan" else candidate.get("quote")
            if kind not in rows or not isinstance(text, str) or not text.strip():
                continue
            rows[kind].append({"id": str(uuid.uuid4()), "teks": text, "induk": "", "sumber": source})
    return rows


def _review_rows_legacy(rows: dict[str, list[dict[str, str]]], token: str) -> None:
    for kind in ("CPMK", "Sub-CPMK", "Bahan Kajian"):
        st.markdown(f"**{kind}**")
        parents = rows["CPMK"] if kind == "Sub-CPMK" else rows["Sub-CPMK"] if kind == "Bahan Kajian" else []
        labels = {row["id"]: f"{row.get('kode') or 'Tanpa kode'}: {row.get('teks', '')[:100]} [{row['id']}]" for row in parents}
        for row in rows[kind]:
            row_id = row["id"]
            key = f"review-{token}-{kind}-{row_id}"
            row["teks"] = st.text_area(f"Teks {kind}", value=row.get("teks", ""), key=f"{key}-text")
            if kind != "CPMK":
                current = row.get("induk") or ""
                options = [""] + list(labels)
                if current and current not in labels:
                    options.append(current)
                options = ["Belum dipilih"] + list(labels)
                if current and current not in labels:
                    options.append(current)
                selected = st.selectbox(
                    f"Induk {kind}", options, index=options.index(current) if current else 0,
                    key=f"{key}-parent",
                )
                row["induk"] = "" if selected == "Belum dipilih" else selected
                if selected in labels:
                    st.caption(labels[selected])
                elif row["induk"]:
                    st.warning("Induk tidak tersedia; pilih induk lain.")
            def delete_row(items: list[dict[str, str]] = rows[kind], target: str = row_id) -> None:
                items[:] = [item for item in items if item["id"] != target]
            st.button(f"Hapus {kind}", key=f"{key}-delete", on_click=delete_row)
        def add_row(items: list[dict[str, str]] = rows[kind]) -> None:
            items.append({"id": str(uuid.uuid4()), "kode": "", "teks": "", "induk": "", "sumber": "manual"})
        st.button(f"Tambah {kind}", key=f"review-{token}-{kind}-add", on_click=add_row)


def _review_rows(rows: dict[str, list[dict[str, str]]], token: str) -> None:
    import pandas as pd
    from rps_analyzer.draft_review import component_codes

    for kind in ("CPMK", "Sub-CPMK", "Bahan Kajian"):
        st.markdown(f"**{kind}**")
        codes = component_codes(rows)
        parent_kind = "CPMK" if kind == "Sub-CPMK" else "Sub-CPMK"
        parents = rows[parent_kind] if kind != "CPMK" else []
        children = rows["Sub-CPMK"] if kind == "CPMK" else rows["Bahan Kajian"] if kind == "Sub-CPMK" else []
        labels = {p["id"]: f"{codes[parent_kind][p['id']]}: {p.get('teks', '')[:100]}" for p in parents}
        for row in rows[kind]:
            parent = row.get("induk") or ""
            if parent and parent not in labels:
                labels[parent] = f"Induk tidak tersedia ({parent})"
        lookup = {label: parent for parent, label in labels.items()}
        table = [{"Kode": codes[kind][row["id"]], "Teks": row.get("teks", ""),
                  **({"Induk": labels.get(row.get("induk"), "Belum dipilih")} if kind != "CPMK" else {})}
                 for row in rows[kind]]
        columns = ["Kode", "Teks"] + (["Induk"] if kind != "CPMK" else [])
        frame = pd.DataFrame(table, columns=columns).astype("string")
        version_key = f"review-version-{token}-{kind}"
        version = st.session_state.get(version_key, 0)
        key = f"review-table-{token}-{kind}-{version}"

        def apply_edits(items=rows[kind], dependents=children, editor_key=key,
                        version_key=version_key, lookup=lookup):
            edits = st.session_state[editor_key]
            for index, changes in edits["edited_rows"].items():
                if 0 <= int(index) < len(items):
                    row = items[int(index)]
                    if "Teks" in changes:
                        row["teks"] = changes["Teks"] or ""
                    if "Induk" in changes:
                        row["induk"] = lookup.get(changes["Induk"], "")
            blocked = False
            for index in sorted(edits["deleted_rows"], reverse=True):
                if 0 <= index < len(items):
                    if any(child.get("induk") == items[index]["id"] for child in dependents):
                        blocked = True
                    else:
                        del items[index]
            for added in edits["added_rows"]:
                items.append({"id": str(uuid.uuid4()), "teks": added.get("Teks") or "",
                              "induk": lookup.get(added.get("Induk"), ""), "sumber": "manual"})
            st.session_state[f"{version_key}-blocked"] = blocked
            st.session_state[version_key] = st.session_state.get(version_key, 0) + 1

        if st.session_state.get(f"{version_key}-blocked"):
            st.warning("Pindahkan atau hapus seluruh anak sebelum menghapus komponen ini.")
        config = {"Kode": st.column_config.TextColumn("Kode", disabled=True)}
        if kind != "CPMK":
            config["Induk"] = st.column_config.SelectboxColumn("Induk", options=["Belum dipilih", *labels.values()])
        st.data_editor(frame, key=key, num_rows="dynamic", hide_index=True, column_config=config,
                       on_change=apply_edits, alt=f"Tabel sunting {kind}")


def _render_extraction() -> dict[str, Any] | None:
    st.subheader("Ekstraksi Dokumen")
    st.caption("Hasil ekstraksi perlu diperiksa dengan dokumen asli.")

    def clear_draft() -> None:
        st.session_state.pop("extraction-draft", None)
        st.session_state.pop("extraction-rows", None)
        st.session_state.pop("extraction-token", None)

    uploaded = st.file_uploader("Pilih PDF atau DOCX", type=["pdf", "docx"], key="extract-file", on_change=clear_draft)
    use_model = st.checkbox("Minta AI menyusun usulan RPS", key="extract-model")
    consent = False
    if use_model:
        consent = st.checkbox("Saya menyetujui pengiriman teks dokumen ke model.", key="extract-consent")
    if st.button("Ekstrak dokumen", disabled=not uploaded or (use_model and not consent)):
        clear_draft()
        try:
            if uploaded.size > 20 * 1024 * 1024:
                raise ValueError("Ukuran dokumen melewati batas 20 MiB.")
            from rps_analyzer.extraction import extract_draft

            with st.spinner("Mengekstrak dokumen..."):
                with tempfile.TemporaryDirectory() as directory:
                    path = Path(directory) / Path(uploaded.name).name
                    path.write_bytes(uploaded.getvalue())
                    draft = extract_draft(path)
                    if use_model:
                        try:
                            model_draft = extract_draft(path, adapter=OpenAICompatibleAdapter(timeout=90), authorized=consent)
                            draft["model_candidates"] = model_draft["model_candidates"]
                            for key in ("canonical_proposal", "source_map", "warnings", "repairs", "relations"):
                                if key in model_draft:
                                    draft[key] = model_draft[key]
                            if "canonical_proposal" in model_draft:
                                from rps_analyzer.draft_review import rows_from_proposal

                                draft["review_identity"] = model_draft["canonical_proposal"]["mata_kuliah"][0]
                                draft["review_rows"] = rows_from_proposal(model_draft["canonical_proposal"], model_draft.get("relations", []))
                                for kind in ("Sub-CPMK", "Bahan Kajian"):
                                    for row in draft["review_rows"][kind]:
                                        row["induk"] = ""
                                for kind, candidates in _candidate_rows(draft).items():
                                    existing = {row["teks"].strip() for row in draft["review_rows"][kind]}
                                    for candidate in candidates:
                                        if candidate["teks"].strip() not in existing:
                                            draft["review_rows"][kind].append(candidate)
                                            existing.add(candidate["teks"].strip())
                                st.session_state["review_identity"] = draft["review_identity"]
                                st.session_state["review_rows"] = draft["review_rows"]
                        except Exception as error:  # the rule draft stays usable when the model fails
                            draft["model_error"] = type(error).__name__
                    st.session_state["extraction-draft"] = draft
                    st.session_state["extraction-rows"] = _candidate_rows(draft)
                    st.session_state["extraction-token"] = uuid.uuid4().hex
        except Exception as error:
            st.error(f"Ekstraksi gagal ({type(error).__name__}: {error}). Periksa dependensi dan konfigurasi model.")
    draft = st.session_state.get("extraction-draft")
    if not draft:
        return None
    st.write(f"Sumber: {draft['source']}")
    st.warning("Periksa kandidat dan tentukan hubungan sendiri. Hasil ekstraksi dapat tidak lengkap, terutama untuk PDF hasil pindai.")
    st.caption("Bukti dan kandidat hanya tersedia selama sesi ini. Revisi RPS yang disimpan tidak menyertakannya; unduh bukti untuk menyimpannya secara terpisah.")
    st.download_button("Unduh bukti dan kandidat ekstraksi", json.dumps(draft, ensure_ascii=False, indent=2, default=str),
                       file_name="bukti-ekstraksi.json", mime="application/json", key=f"draft-export-{st.session_state['extraction-token']}")
    if draft.get("model_error"):
        st.warning(f"Model gagal ({draft['model_error']}); kandidat aturan tetap tersedia.")
    proposal = None
    if "canonical_proposal" in draft:
        st.subheader("Tinjau draf RPS")
        st.caption("Periksa identitas, teks, dan hubungan dengan dokumen asli. Skema hanya mendukung satu induk; validasi tidak membuktikan isi benar. Catatan dan koreksi model tersedia pada unduhan bukti.")
        if "review_identity" not in draft or "review_rows" not in st.session_state:
            st.error("Draf model tidak memiliki struktur yang dapat disunting.")
            return None
        token = st.session_state["extraction-token"]
        identity = draft["review_identity"]
        st.text_input("ID mata kuliah", identity["id"], disabled=True, key=f"review-course-id-{token}")
        name = st.text_input("Nama mata kuliah", identity["nama"], key=f"review-course-name-{token}")
        university = st.text_input("Universitas", identity["universitas"], key=f"review-course-university-{token}")
        program = st.text_input("Program studi", identity["program_studi"] or "", key=f"review-program-{token}")
        code = st.text_input("Kode mata kuliah", identity.get("kode") or "", key=f"review-course-code-{token}")
        title = st.text_input("Judul dokumen", identity["dokumen"]["judul"], key=f"review-document-title-{token}")
        edited_identity = {**identity, "nama": name, "universitas": university, "program_studi": program or None,
                           "kode": code or None, "dokumen": {**identity["dokumen"], "judul": title}}
        rows = st.session_state["review_rows"]
        _review_rows(rows, token)
        try:
            from rps_analyzer.draft_review import canonical_from_rows

            proposal = canonical_from_rows(edited_identity, rows)
            warnings = validate_payload(proposal)
            if warnings:
                st.warning("Field tambahan: " + "; ".join(warnings))
            st.success("Draf hasil revisi lolos validasi skema. Belum disimpan.")
        except (ValidationError, ValueError) as error:
            st.error(f"Draf belum valid: {error}")
            return None
    else:
        st.subheader("Tinjau draf RPS")
        st.caption("Periksa seluruh kandidat. Tentukan hubungan secara manual; kandidat tanpa hubungan tidak dapat disimpan sebagai RPS kanonis. Bukti dan kandidat hanya tersimpan selama sesi ini.")
        token = st.session_state["extraction-token"]
        identity = {
            "id": st.text_input("ID mata kuliah", key=f"draft-id-{token}"),
            "nama": st.text_input("Nama mata kuliah", key=f"draft-name-{token}"),
            "universitas": st.text_input("Universitas", key=f"draft-university-{token}"),
            "program_studi": st.text_input("Program studi", key=f"draft-program-{token}") or None,
            "kode": st.text_input("Kode mata kuliah", key=f"draft-code-{token}") or None,
            "sks": None,
            "semester": None,
            "dokumen": {"judul": st.text_input("Judul dokumen", key=f"draft-title-{token}"), "uri": None, "tanggal": None, "catatan": None},
        }
        rows = st.session_state["extraction-rows"]
        _review_rows(rows, token)
        try:
            proposal = _canonical_from_rows(identity, rows)
        except (ValidationError, ValueError) as error:
            st.info(f"Lengkapi draf sebelum menyimpan: {error}")
            return None
    return proposal


def _canonical_from_rows(identity: dict[str, Any], rows: dict[str, list[dict[str, str]]]) -> dict[str, Any]:
    from rps_analyzer.draft_review import canonical_from_rows

    proposal = canonical_from_rows(identity, rows)
    validate_payload(proposal)
    return proposal


def _render_repository() -> None:
    st.header("Repository RPS")
    crud, imported, extraction = st.tabs(["Kelola RPS", "Impor JSON", "PDF atau DOCX (eksperimental)"])
    with crud:
        _render_repository_source("CRUD")
    with imported:
        _render_repository_source("JSON")
    with extraction:
        _render_repository_source("PDF atau DOCX (eksperimental)")


def _render_repository_source(mode: str) -> None:
    if mode == "PDF atau DOCX (eksperimental)":
        payload = _render_extraction()
        if payload is not None and st.button("Simpan JSON hasil revisi", type="primary"):
            try:
                snapshots.save(payload)
                st.success("Revisi tersimpan. Bukti ekstraksi tidak disimpan; simpan dokumen asli secara terpisah.")
            except (OSError, ValueError) as error:
                st.error(f"Revisi tidak tersimpan: {error}")
        return
    uploaded = st.file_uploader("Pilih berkas JSON RPS", type=["json"], key="import-json") if mode == "JSON" else None
    latest = _latest_revision_per_course(revisions())
    if mode == "CRUD":
        choices = ["RPS baru"] + [item["revision_id"] for item in latest]
        by_revision = {item["revision_id"]: item for item in latest}
        choice = st.selectbox("Tambah atau pilih RPS tersimpan", choices, format_func=lambda value: value if value == "RPS baru" else course_label(by_revision[value]), key="crud-choice")
        selected = by_revision.get(choice)
    else:
        selected = None
    payload = None
    if mode == "CRUD" and selected is None:
        st.session_state.setdefault("new-course-id", str(uuid.uuid4()))
        payload = {"mata_kuliah": [{"id": st.session_state["new-course-id"], "nama": "", "universitas": "", "program_studi": None, "kode": None, "sks": None, "semester": None, "dokumen": {"judul": "", "uri": None, "tanggal": None, "catatan": None}, "cpmk": []}]}
    if uploaded:
        try:
            if uploaded.size > 2 * 1024 * 1024:
                raise ValueError("Ukuran JSON melewati batas 2 MiB.")
            payload = json.loads(uploaded.getvalue().decode("utf-8"))
            warnings = validate_payload(payload)
            st.success("Struktur JSON valid.")
            if warnings:
                st.warning("Field tambahan: " + "; ".join(warnings))
        except (UnicodeDecodeError, json.JSONDecodeError, ValidationError, ValueError) as error:
            st.error(f"JSON belum dapat disunting: {error}")
            return
    if payload is None and selected:
        payload = snapshots.load(selected["revision_id"])
    if payload is not None:
        st.subheader(payload["mata_kuliah"][0]["nama"] if payload.get("mata_kuliah") else "RPS baru")
        course = payload["mata_kuliah"][0]
        if len(payload["mata_kuliah"]) > 1:
            course = st.selectbox("Mata kuliah dalam berkas", payload["mata_kuliah"], format_func=lambda item: item["nama"], key="edit-course-in-file")
        import hashlib
        from rps_analyzer.draft_review import rows_from_proposal, canonical_from_rows

        source = (hashlib.sha256(uploaded.getvalue()).hexdigest() if uploaded else
                  st.session_state["new-course-id"] if selected is None else selected["revision_id"])
        token = f"{source}-{course['id']}"
        rows_key = f"repository-rows-{token}"
        if rows_key not in st.session_state:
            st.session_state[rows_key] = rows_from_proposal({"mata_kuliah": [course]}, [])
        identity = dict(course)
        for field, label in (("id", "ID mata kuliah"), ("nama", "Nama mata kuliah"), ("universitas", "Universitas"), ("program_studi", "Program studi"), ("kode", "Kode mata kuliah")):
            value = st.text_input(label, value=course.get(field) or "", key=f"repository-{token}-{field}")
            identity[field] = value if field in ("id", "nama", "universitas") else value or None
        numeric = {}
        for field, label in (("sks", "SKS"), ("semester", "Semester")):
            numeric[field] = st.text_input(label, value=str(course[field]) if course.get(field) is not None else "", key=f"repository-{token}-{field}")
        identity["dokumen"] = dict(course["dokumen"])
        for field, label in (("judul", "Judul dokumen"), ("uri", "URI dokumen"), ("tanggal", "Tanggal dokumen"), ("catatan", "Catatan dokumen")):
            value = st.text_input(label, value=course["dokumen"].get(field) or "", key=f"repository-{token}-doc-{field}")
            identity["dokumen"][field] = value if field == "judul" else value or None
        st.caption("Setiap Sub-CPMK dan materi hanya dapat memiliki satu induk. Hubungan tambahan tidak disimpan dalam skema ini.")
        rows = st.session_state[rows_key]
        _review_rows(rows, token)
        try:
            identity["sks"] = float(numeric["sks"]) if numeric["sks"].strip() else None
            identity["semester"] = int(numeric["semester"]) if numeric["semester"].strip() else None
            edited = canonical_from_rows(identity, rows)["mata_kuliah"][0]
            payload["mata_kuliah"][payload["mata_kuliah"].index(course)] = edited
            warnings = validate_payload(payload)
            if warnings:
                st.warning("Field tambahan dipertahankan: " + "; ".join(warnings))
            if st.button("Simpan sebagai revisi baru", type="primary"):
                snapshots.save(payload)
                st.success("Revisi baru tersimpan.")
        except (ValidationError, ValueError, OSError) as error:
            st.error(f"Periksa isian sebelum menyimpan: {error}")
    elif not latest:
        st.info("Belum ada RPS. Unggah JSON kanonis untuk mulai mengisi tabel komponen.")


def _alignment_label(label: str) -> str:
    return {"ALIGNED": "Selaras", "PARTIAL": "Sebagian selaras", "NOT_ALIGNED": "Tidak selaras", "NE": "Belum dapat dinilai", "ERROR": "Gagal diproses"}.get(label, label)


def _render_layer2(payload: dict[str, Any], revision_id: str) -> None:
    tasks = layer2_plan(payload)
    configured = bool(os.getenv("OPENAI_BASE_URL") and os.getenv("OPENAI_MODEL"))
    consent = st.checkbox("Saya menyetujui pengiriman teks RPS ini ke endpoint yang dikonfigurasi.", key=f"l2-consent-{revision_id}")
    if st.button("Jalankan internal alignment", type="primary", disabled=not configured or not consent, key=f"l2-run-{revision_id}"):
        try:
            Layer2Store(DB_PATH).execute(revision_id, OpenAICompatibleAdapter(timeout=90), authorized=True)
            st.rerun()
        except Exception as error:
            st.error(f"Analisis relasi gagal: {type(error).__name__}")
    result = Layer2Store(DB_PATH).latest_successful(revision_id)
    if not result:
        st.info("Belum ada hasil relasi tersimpan.")
        return
    if result["summary"].get("legacy"):
        st.warning("Hasil ini memakai format analisis lama (pasangan/kelompok terpisah). Jalankan ulang untuk hasil hierarki per CPMK.")
        return
    if result["status"] == "PARTIAL":
        st.warning("Sebagian kelompok gagal diproses. ERROR adalah kegagalan teknis, bukan penilaian akademik.")
    task_by_id = {task["cpmk"]["id"]: task for task in tasks}
    for record in result["results"]:
        task = task_by_id.get(record.get("cpmk_id"))
        label = record.get("label", "ERROR")
        component = _component_text(payload, record.get("cpmk_id", ""))
        cpmk_name = component[0] if component else "CPMK"
        cpmk_text = task["cpmk"]["text"] if task else "Komponen tidak ditemukan"
        with st.expander(f"**{cpmk_name}** : {cpmk_text} **({_alignment_label(label)})**", expanded=False):
            if not task or label == "ERROR":
                st.error(record.get("reason", "Kelompok gagal diproses."))
                continue
            st.markdown(f"**CPMK** : {task['cpmk']['text']}")
            st.markdown(f"**Ringkasan** : {record['reason']}")
            for path in record["jalur"]:
                sub = next(item for item in task["sub_cpmk"] if item["id"] == path["sub_cpmk_id"])
                with st.container(border=True):
                    st.markdown(f"**Sub-CPMK** : {sub['text']} **({_alignment_label(path['sub_cpmk_label'])})**")
                    st.markdown(f"**Alasan** : {path['sub_cpmk_reason']}")
                    if path["materi"]:
                        for item in path["materi"]:
                            source = next(material for material in sub["materi"] if material["id"] == item["materi_id"])
                            with st.container(border=True):
                                st.markdown(f"**Materi** : {source['text']} **({_alignment_label(item['label'])})**")
                                st.markdown(f"**Alasan** : {item['reason']}")
                    else:
                        st.caption("Tidak ada materi yang tercatat untuk Sub-CPMK ini.")


@st.fragment(run_every="2s")
def _render_assessment() -> None:
    saved = _latest_revision_per_course(revisions())
    if not saved:
        st.info("Belum ada RPS. Simpan data melalui Repository RPS terlebih dahulu.")
        return
    chosen = st.selectbox("Pilih RPS", saved, format_func=course_label, key="assessment-course")
    payload = snapshots.load(chosen["revision_id"])
    current_runs = [run for run in _all_runs(runs) if run["revision_id"] == chosen["revision_id"]]
    from datetime import datetime, timedelta, timezone
    now = datetime.now(timezone.utc)
    stale_runs = [r for r in current_runs if r["status"] == "RUNNING" and (now - datetime.fromisoformat(r["started_at"])).total_seconds() > 21600]
    active = next((run for run in current_runs if run["status"] in {"QUEUED", "RUNNING"}), None)
    if stale_runs:
        st.warning(f"{len(stale_runs)} run berstatus RUNNING lebih dari 6 jam. Status tidak diubah otomatis agar worker aktif tidak terputus.")
        stale_choice = st.selectbox("Pilih run basi untuk ditandai STALE", stale_runs, format_func=lambda item: f"{item['started_at']} · {item['run_id']}", key="stale-run")
        if st.button("Tandai terpilih sebagai STALE", key="mark-stale"):
            RunStore.mark_stale(DB_PATH, stale_choice["run_id"], older_than_hours=6)
            st.rerun()
    if active:
        st.info("Penilaian sedang berjalan. Permintaan yang sedang diproses tidak dapat dihentikan; penghentian berlaku sebelum permintaan atau percobaan ulang berikutnya.")
        st.progress(active["progress"]["processed"] / active["progress"]["total"] if active["progress"]["total"] else 0)
        if st.button("Batalkan setelah item aktif", key=f"cancel-{active['run_id']}"):
            runs.request_cancel(active["run_id"])
            st.rerun()
        if st.button("Perbarui status penilaian", key=f"refresh-{active['run_id']}"):
            st.rerun()
    else:
        configured = bool(os.getenv("OPENAI_BASE_URL") and os.getenv("OPENAI_MODEL"))
        if not configured:
            st.warning("Konfigurasi endpoint belum tersedia. Atur OPENAI_BASE_URL dan OPENAI_MODEL di environment lokal.")
        consent = st.checkbox("Saya menyetujui pengiriman teks RPS ini ke endpoint yang dikonfigurasi.", key=f"consent-{chosen['revision_id']}")
        if st.button("Jalankan Standards-Based Quality Assessment", type="primary", disabled=not configured or not consent):
            try:
                start_run(chosen["revision_id"], OpenAICompatibleAdapter(timeout=90))
                st.rerun()
            except (ValueError, OSError) as error:
                st.error(f"Penilaian tidak dimulai: {type(error).__name__}")
    current = active or (current_runs[0] if current_runs else None)
    if current is None:
        st.info("Belum ada penilaian untuk revisi ini.")
    elif current["status"] in {"FAILED", "CANCELLED"}:
        previous = runs.compatible_previous_run(current["run_id"])
        if previous:
            _render_interpretation(previous)
        else:
            st.warning(f"Run terbaru {current['run_id']} berstatus {current['status']}. Tidak ada hasil penilaian sebelumnya untuk revisi ini.")
    elif current["status"] in {"QUEUED", "RUNNING"}:
        if current["items"]:
            st.caption(f"Hasil sementara run {current['run_id']} dari item yang sudah selesai.")
            _render_interpretation(current)
    elif current["status"] in {"SUCCEEDED", "PARTIAL"}:
        st.caption(f"Run {current['run_id']} · {current['status']}")
        _render_interpretation(current)
    else:
        st.warning(f"Run terbaru {current['run_id']} berstatus {current['status']}. Tidak ada fallback otomatis.")
        if current["items"]:
            _render_interpretation(current)


if page == "Repository RPS":
    _render_repository()
elif page == "Standards-Based Quality Assessment":
    st.header("Standards-Based Quality Assessment")
    _render_assessment()
    with st.expander("Rubrik penilaian", expanded=False):
        for item_type, criteria in RUBRIC["rubrics"].items():
            st.markdown(f"#### {_kind_name(item_type)}")
            st.dataframe([{"Kriteria": item["name"], "Deskriptor skor 0": item["scores"]["0"], "Deskriptor skor 1": item["scores"]["1"], "Deskriptor skor 2": item["scores"]["2"]} for item in criteria], hide_index=True, width="stretch")
elif page == "History":
    st.header("Riwayat penilaian")
    history = _all_runs(runs)
    if not history:
        st.info("Belum ada run tersimpan.")
    else:
        st.dataframe([{"Run": r["run_id"], "Revisi": r["revision_id"], "Model": r["model"], "Status": r["status"], "Mulai": r["started_at"], "Progres": f"{r['processed']}/{r['total']}", "Seed": r.get("seed"), "Prompt": r.get("prompt_version"), "Revisi model": r.get("model_revision")} for r in history], hide_index=True, width="stretch")
        st.download_button("Ekspor riwayat CSV", _runs_csv(history), file_name="riwayat-run.csv", mime="text/csv")
        selected = st.selectbox("Pilih run untuk rincian", history, format_func=lambda item: f"{item['started_at']} · {item['status']} · {item['run_id']}", key="history-run")
        st.json(selected)
elif page == "Rubrik":
    st.header("Rubrik Layer 1")
    st.caption("Deskriptor aktif dibaca dari configs/rubric_v1.json.")
    for item_type, criteria in RUBRIC["rubrics"].items():
        st.subheader(_kind_name(item_type))
        st.dataframe([{"Kriteria": item["id"] + " · " + item["name"], "Skor 0": item["scores"]["0"], "Skor 1": item["scores"]["1"], "Skor 2": item["scores"]["2"]} for item in criteria], hide_index=True, width="stretch")
elif page == "Internal Alignment":
    st.header("Internal Alignment")
    saved = _latest_revision_per_course(revisions())
    if not saved:
        st.info("Belum ada RPS. Simpan data melalui Repository RPS terlebih dahulu.")
    else:
        chosen = st.selectbox("Pilih RPS", saved, format_func=course_label, key="l2-course")
        _render_layer2(snapshots.load(chosen["revision_id"]), chosen["revision_id"])
elif page == "External Comparison":
    st.header("External Comparison")
    mode = st.radio("Metode perbandingan", ["LLM hierarkis (eksperimental)", "LLM (hasil metode lama)", "Kemiripan semantik lokal (Fine-Tuned E5-Base)", "Kemiripan semantik Gemini (eksperimental)"])
    if mode == "Kemiripan semantik lokal (Fine-Tuned E5-Base)":
        from rps_analyzer.local_embedding_similarity import (
            DEFAULT_BERKAITAN_THRESHOLD,
            DEFAULT_QUERY_PREFIX,
            DEFAULT_SETARA_THRESHOLD,
            MAX_ITEMS as LOCAL_MAX_ITEMS,
            compare as local_compare,
            resolve_model_path,
        )
        st.info("Berjalan 100% lokal/offline menggunakan model Bi-Encoder hasil fine-tuning (tanpa pengiriman data ke API eksternal dan tanpa biaya token).")
        saved = _latest_revision_per_course(revisions())
        if len(saved) < 2:
            st.warning("Diperlukan dua snapshot RPS tersimpan dari universitas berbeda.")
        else:
            left = st.selectbox("RPS target A", saved, format_func=course_label, key="local-emb-left")
            right = st.selectbox("RPS pembanding B", [x for x in saved if x["revision_id"] != left["revision_id"]], format_func=course_label, key="local-emb-right")
            col_path, col_prefix = st.columns([3, 1])
            with col_path:
                model_path = st.text_input("Path folder model lokal / HF ID", value=resolve_model_path(), key="local-emb-model-path")
            with col_prefix:
                query_prefix = st.text_input("Prefix query", value=DEFAULT_QUERY_PREFIX, key="local-emb-prefix")
            col_t1, col_t2 = st.columns(2)
            with col_t1:
                setara_th = st.slider("Threshold SETARA", min_value=0.30, max_value=0.95, value=DEFAULT_SETARA_THRESHOLD, step=0.01, key="local-emb-th-setara")
            with col_t2:
                berkaitan_th = st.slider("Threshold BERKAITAN", min_value=0.10, max_value=float(setara_th), value=min(DEFAULT_BERKAITAN_THRESHOLD, float(setara_th)), step=0.01, key="local-emb-th-berkaitan")
            try:
                left_data, right_data = snapshots.load(left["revision_id"]), snapshots.load(right["revision_id"])
                preview = layer3_plan(left_data, right_data)
                count = sum(len(preview["items_a"][c]) + len(preview["items_b"][c]) for c in preview["pair_counts"] if preview["pair_counts"][c])
                st.write({"Pasangan per jenis": preview["pair_counts"], "Total teks diproses": count, "Model": model_path})
                if st.button("Hitung kemiripan semantik lokal", type="primary", disabled=not count or count > LOCAL_MAX_ITEMS, key="local-emb-run"):
                    try:
                        with st.spinner("Menghitung embedding lokal..."):
                            output = local_compare(
                                left_data,
                                right_data,
                                model_path=model_path,
                                query_prefix=query_prefix,
                                setara_threshold=setara_th,
                                berkaitan_threshold=berkaitan_th,
                            )
                            output["left_revision_id"] = left["revision_id"]
                            output["right_revision_id"] = right["revision_id"]
                            st.session_state["local-emb-result"] = (left["revision_id"], right["revision_id"], output)
                    except (ValueError, RuntimeError, FileNotFoundError) as error:
                        st.session_state.pop("local-emb-result", None)
                        st.error(str(error))
                result = st.session_state.get("local-emb-result")
                if result and result[:2] == (left["revision_id"], right["revision_id"]):
                    out = result[2]
                    st.subheader("Ringkasan Klasifikasi per Komponen")
                    summary_rows = [
                        {
                            "Komponen": _kind_name(comp),
                            "Total Pasangan": info["total"],
                            "SETARA": info["counts"].get("SETARA", 0),
                            "BERKAITAN": info["counts"].get("BERKAITAN", 0),
                            "BERBEDA": info["counts"].get("BERBEDA", 0),
                        }
                        for comp, info in out["summary"].items()
                        if info["total"] > 0
                    ]
                    if summary_rows:
                        st.dataframe(summary_rows, hide_index=True, width="stretch")
                    only_candidates = st.checkbox("Tampilkan hanya kandidat SETARA & BERKAITAN (pre-filter)", value=False, key="local-emb-filter")
                    shown_pairs = [p for p in out["pairs"] if p["predicted_label"] != "BERBEDA"] if only_candidates else out["pairs"]
                    st.dataframe(shown_pairs, hide_index=True, width="stretch")
                    st.download_button(
                        "Ekspor kemiripan lokal JSON",
                        json.dumps(out, ensure_ascii=False, indent=2),
                        file_name="local-embedding-similarity.json",
                        mime="application/json",
                    )
            except ValueError as error:
                st.error(f"Pasangan tidak memenuhi syarat: {error}")
        st.stop()
    if mode == "Kemiripan semantik Gemini (eksperimental)":
        from rps_analyzer.gemini_similarity import compare, MAX_ITEMS, MAX_TEXT_BYTES, MODEL
        st.info("Eksperimental: skor cosine antarteks sejenis, bukan kesetaraan, cakupan, atau penilaian mutu. Metode ini bukan baseline LLM.")
        saved = _latest_revision_per_course(revisions())
        if len(saved) < 2:
            st.warning("Diperlukan dua snapshot RPS tersimpan dari universitas berbeda.")
        else:
            left = st.selectbox("RPS target A", saved, format_func=course_label, key="gemini-left")
            right = st.selectbox("RPS pembanding B", [x for x in saved if x['revision_id'] != left['revision_id']], format_func=course_label, key="gemini-right")
            try:
                left_data, right_data = snapshots.load(left['revision_id']), snapshots.load(right['revision_id'])
                preview = layer3_plan(left_data, right_data)
                count = sum(len(preview['items_a'][c]) + len(preview['items_b'][c]) for c in preview['pair_counts'] if preview['pair_counts'][c])
                st.write({"Pasangan per jenis": preview['pair_counts'], "Teks dikirim": count, "Model diminta": MODEL})
                st.caption(f"Batas: {MAX_ITEMS} teks dan {MAX_TEXT_BYTES} byte per teks. Hanya teks dari jenis yang tersedia pada kedua RPS dikirim.")
                st.warning("Teks dari kedua snapshot akan dikirim ke Google Gemini API. Periksa izin penggunaan data sebelum melanjutkan. Permintaan dapat dikenai biaya.")
                consent = st.checkbox("Saya menyetujui pengiriman teks kedua snapshot ke Google untuk perbandingan ini.", key=f"gemini-consent-{left['revision_id']}-{right['revision_id']}")
                if st.button("Hitung kemiripan semantik", disabled=not consent or not count or count > MAX_ITEMS):
                    try:
                        with st.spinner("Menghitung kemiripan..."):
                            output = compare(left_data, right_data, authorized=consent)
                            output['left_revision_id'] = left['revision_id']
                            output['right_revision_id'] = right['revision_id']
                            st.session_state['gemini-result'] = (left['revision_id'], right['revision_id'], output)
                    except (ValueError, RuntimeError) as error:
                        st.session_state.pop('gemini-result', None)
                        st.error(str(error))
                result = st.session_state.get('gemini-result')
                if result and result[:2] == (left['revision_id'], right['revision_id']):
                    st.write("Model diminta:", result[2]['model_requested'], "| Revisi model: tidak tersedia dari respons API")
                    st.dataframe(result[2]['pairs'], hide_index=True, width="stretch")
                    st.download_button("Ekspor kemiripan JSON", json.dumps(result[2], ensure_ascii=False, indent=2), file_name="gemini-similarity.json", mime="application/json")
            except ValueError as error:
                st.error(f"Pasangan tidak memenuhi syarat: {error}")
        st.stop()
    if mode == "LLM (hasil metode lama)":
        saved = _latest_revision_per_course(revisions())
        if len(saved) < 2:
            st.warning("Diperlukan dua snapshot RPS tersimpan.")
        else:
            old_left = st.selectbox("RPS target A", saved, format_func=course_label, key="l3-old-left")
            old_right = st.selectbox("RPS pembanding B", [x for x in saved if x["revision_id"] != old_left["revision_id"]], format_func=course_label, key="l3-old-right")
            old_result = Layer3Store(DB_PATH).latest(old_left["revision_id"], old_right["revision_id"])
            if old_result:
                st.json(old_result)
                st.download_button("Ekspor hasil metode lama", json.dumps(old_result, ensure_ascii=False, indent=2), file_name="layer3-legacy.json", mime="application/json")
            else:
                st.info("Belum ada hasil metode lama untuk pasangan ini.")
        st.stop()
    st.info("Perbandingan hierarkis menilai pasangan CPMK, Sub-CPMK, dan materi yang diperiksa. Cakupan tidak dinilai; hasil bukan penilaian mutu kampus.")
    saved = _latest_revision_per_course(revisions())
    if len(saved) < 2:
        st.warning("Diperlukan dua snapshot RPS tersimpan dari universitas berbeda.")
    else:
        left = st.selectbox("RPS target A", saved, format_func=course_label, key="l3-left")
        right_options = [item for item in saved if item["revision_id"] != left["revision_id"]]
        right = st.selectbox("RPS pembanding B", right_options, format_func=course_label, key="l3-right")
        if left["universitas"].strip().casefold() == right["universitas"].strip().casefold():
            st.error("Pilih universitas berbeda.")
        else:
            try:
                if {left["universitas"], right["universitas"]} == {"Institut Teknologi Telkom Surabaya", "Universitas Padjadjaran"} and {left["nama"], right["nama"]} == {"Perancangan Basis Data", "Sistem Database I"}:
                    st.warning("Pilihan ini adalah fixture uji perangkat lunak berbasis data processed. Kesebandingan mata kuliah dan kelengkapan transkripsi belum diverifikasi.")
                preview = layer3_plan(snapshots.load(left["revision_id"]), snapshots.load(right["revision_id"]))
                st.write({"Batas atas pasangan teks tidak kosong": preview["total_pairs"], "Batas atas panggilan termasuk retry": 2 * preview["total_pairs"]})
                endpoint = os.getenv("OPENAI_BASE_URL", "")
                model = os.getenv("OPENAI_MODEL", "")
                parsed = urlsplit(endpoint)
                provider = parsed.hostname or "belum dikonfigurasi"
                configured = parsed.scheme in {"http", "https"} and bool(parsed.hostname and model)
                st.warning(f"Teks kedua snapshot akan dikirim ke endpoint {provider}, model {model or 'belum dikonfigurasi'}. Periksa izin dan biaya sebelum melanjutkan.")
                consent = st.checkbox(f"Saya menyetujui pengiriman teks ke {provider} untuk pasangan ini.", key=f"l3-h-consent-{left['revision_id']}-{right['revision_id']}-{endpoint}-{model}")
                override = st.checkbox("Lanjutkan pemeriksaan turunan meskipun induk BERBEDA", key="l3-h-override")
                store = HierarchyStore(DB_PATH)
                if st.button("Jalankan perbandingan hierarkis", type="primary", disabled=not consent or not configured or not preview["total_pairs"]):
                    progress = st.empty()
                    try:
                        def report(done, upper):
                            progress.info(f"{done} pasangan diperiksa. Batas atas {upper}; jumlah akhir dapat lebih kecil karena penyaringan hierarkis.")
                        store.execute(left["revision_id"], right["revision_id"], OpenAICompatibleAdapter(timeout=90), authorized=True, progress=report, override_different=override)
                        st.rerun()
                    except Exception as error:
                        st.error(f"Perbandingan gagal atau run lain masih aktif: {type(error).__name__}")
                if not configured:
                    st.warning("Endpoint atau model belum dikonfigurasi pada sesi ini.")
                result = store.latest(left["revision_id"], right["revision_id"])
                if result:
                    st.write(f"Status: {result['status']} · Model: {result['model']}")
                    st.caption("SKIPPED berarti tidak diperiksa, bukan tidak ada atau berbeda. Cakupan tidak dinilai.")
                    st.dataframe(result["pairs"], hide_index=True, width="stretch")
                    st.download_button("Ekspor hasil perbandingan JSON", json.dumps(result, ensure_ascii=False, indent=2), file_name=f"layer3-{result['run_id']}.json", mime="application/json")
            except ValueError as error:
                st.error(f"Pasangan tidak memenuhi syarat: {error}")
