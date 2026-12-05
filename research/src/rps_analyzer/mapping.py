"""Assemble a canonical RPS payload from rule candidates; a model may only link them.

Rules close everything geometry can prove: identity fields, code tables (CPMK /
Sub-CPMK), the bahan-kajian outline and the method vocabulary. What is left is
semantic: which weekly topic a Sub-CPMK covers, and how outline items collapse
into one readable materi sentence. That gap is the model's only job, and every
model claim has to quote source text; ungrounded claims are dropped, never
repaired.
"""

from __future__ import annotations

import re
from typing import Any

from .extraction import _is_heading, _is_prose, _norm, _squash, to_canonical

_TAIL_PARENS = re.compile(r"\((?P<inside>[^()]{1,120})\)\s*$")
_CITE = re.compile(r"[\[(](?P<inside>[^\])]{1,160})[\])]")
_LEAD_CITE = re.compile(r"^\s*\[[^\]]{1,160}\]\s*:?\s*")
_PARENT_TOKEN = re.compile(r"^(?:(?:CPMK|M)\s*[-–.:]?\s*(\d{1,2}(?:\.\d{1,2})?)|(\d{1,2}(?:\.\d{1,2})?))$", re.IGNORECASE)
_TOPIC = re.compile(r"^(?P<no>\d{1,2})\.\s+(?P<title>\S.*)$")
_ITEM = re.compile(r"^(?P<no>\d{1,2}\.\d{1,2})\.?\s+(?P<title>\S.*)$")
_METHOD = re.compile(r"^metode(?:\s+(?:pembelajaran|perkuliahan|lainnya|luring|daring))?\s*:\s*(?P<value>.+)$", re.IGNORECASE)
_METHOD_LABEL = re.compile(r"^metode(?:\s+(?:pembelajaran|perkuliahan|lainnya|luring|daring))?\s*:\s*(?P<value>.*)$", re.IGNORECASE)
_METHOD_END = re.compile(r"^(bentuk|tm|bt|bm|kriteria|indikator|bobot)\b", re.IGNORECASE)
_BAHAN_SECTION = re.compile(r"bahan kajian|materi pembelajaran|pokok bahasan", re.IGNORECASE)
# Trailing CPL citation such as `(KU.2, KU.3, KK.2)` is a cross-reference, not wording.
_CPL_CITE = re.compile(r"\s*\(\s*(?:(?:KU|KK|P|S|CPL)\s*\.?\s*\d{1,2}\s*[,;/]?\s*)+\)?\s*$", re.IGNORECASE)


_CAPTIONS = {
    "week": re.compile(r"^(perte?muan|perte|minggu|mg|week)\b", re.IGNORECASE),
    "sub": re.compile(r"(sub[-\s]?cpmk|kemampuan akhir)", re.IGNORECASE),
    "materi": re.compile(r"^(bahan kajian|materi\s+(pokok|pembelajaran))", re.IGNORECASE),
    "metode": re.compile(r"^(bentuk\s*(&|dan)?\s*metode?|metode(\s+pembelajaran)?)$", re.IGNORECASE),
}
_CELL_LABEL = re.compile(r"^(bentuk|media|aktivitas|tugas|kriteria|penilaian|referensi|waktu|bobot)\b",
                         re.IGNORECASE)
_MG_TAIL = re.compile(r"\(?\s*mg\.?\s*ke\s*-?\s*\d{1,2}\s*\)?", re.IGNORECASE)


def _header_captions(lines: list[dict]) -> dict[str, Any] | None:
    """Locate the weekly-table header row and the x centre of each caption.

    Captions are centred over their column, so their centre, not their left
    edge, is the stable column anchor.
    """
    for page in sorted({line["page"] for line in lines}):
        page_lines = [line for line in lines if line["page"] == page]
        weeks = [line for line in page_lines
                 if _CAPTIONS["week"].search(_norm(line["text"]))]
        if not weeks:
            continue
        top = min(line["rect"][1] for line in weeks)
        band = [line for line in page_lines if top - 25 <= line["rect"][1] <= top + 35]
        found: dict[str, tuple[float, float, dict]] = {}
        for line in band:
            text = _norm(line["text"])
            for key, pattern in _CAPTIONS.items():
                if not pattern.search(text):
                    continue
                width = line["rect"][2] - line["rect"][0]
                if key not in found or width > found[key][1]:
                    found[key] = ((line["rect"][0] + line["rect"][2]) / 2, width, line)
        if len(found) < 3 or "week" not in found:
            continue
        used = [entry[2] for entry in found.values()]
        return {"page": page,
                "bottom": max(line["rect"][3] for line in used) + 2,
                "captions": {key: entry[0] for key, entry in found.items()}}
    return None


def _column_bands(path: str | None, header: dict) -> dict[str, tuple[float, float]]:
    """x-range of each wanted column.

    The document's own table cell edges give exact ranges; when the table is
    borderless the midpoints between caption centres are the fallback.
    """
    anchors = header["captions"]
    edges: list[tuple[float, float]] = []
    if path:
        try:
            import pymupdf
            with pymupdf.open(path) as document:
                page = document[header["page"] - 1]
                cells = [cell for table in page.find_tables().tables
                         for cell in table.rows[0].cells if cell is not None]
            edges = sorted({(cell[0], cell[2]) for cell in cells})
        except Exception:
            edges = []
    if len(edges) < 4:
        ordered = sorted((x, key) for key, x in anchors.items())
        edges = [(-1e9 if i == 0 else (ordered[i - 1][0] + ordered[i][0]) / 2,
                  (ordered[i + 1][0] + ordered[i][0]) / 2 if i + 1 < len(ordered) else 1e9)
                 for i in range(len(ordered))]
    bands: dict[str, tuple[float, float]] = {}
    for low, high in edges:
        for key, centre in anchors.items():
            if key not in bands and low <= centre < high:
                bands[key] = (low, high)
    return bands


def _page_table_bottoms(path: str | None, rows: list[tuple]) -> dict[int, float]:
    """Bottom of the detected table on each page that carries a week row.

    Without it the last row of a page would absorb the page's footer.
    """
    if not path:
        return {}
    bottoms: dict[int, float] = {}
    try:
        import pymupdf
        with pymupdf.open(path) as document:
            for page_number in {row[2]["page"] for row in rows}:
                tops = [row[1] for row in rows if row[2]["page"] == page_number]
                page = document[page_number - 1]
                for table in page.find_tables().tables:
                    top, bottom = table.bbox[1], table.bbox[3]
                    if any(top - 2 <= value <= bottom for value in tops):
                        bottoms[page_number] = max(bottoms.get(page_number, 0), bottom)
    except Exception:
        return {}
    return bottoms


def week_table(blocks: list[dict], path: str | None = None) -> list[dict]:
    """Weekly rows read from the columns the document itself labels.

    Each value is the text of that cell, so it stays traceable; nothing is
    inferred. Rows that a column cannot supply are left empty.
    """
    lines = _ordered(blocks)
    header = _header_captions(lines)
    if header is None:
        return []
    bands = _column_bands(path, header)
    if "week" not in bands:
        return []
    content = [line for line in lines
               if (line["page"], line["rect"][1]) > (header["page"], header["bottom"])]

    def column(line: dict) -> str | None:
        left = line["rect"][0]
        for key, (low, high) in bands.items():
            if low <= left < high:
                return key
        # Between labelled columns lies data this reader does not want.
        return None

    rows: list[tuple[int, float, dict]] = []
    for line in content:
        text = _squash(line["text"])
        if column(line) != "week" or not text.isdigit() or not 1 <= int(text) <= 20:
            continue
        if rows and int(text) <= rows[-1][0]:
            continue
        rows.append((int(text), line["rect"][1], line))

    cells: list[dict] = []
    bottoms = _page_table_bottoms(path, rows) if rows else {}
    for index, (week, top, anchor) in enumerate(rows):
        # Cell text starts a few points above the week digit and the next row's
        # text starts a few points above the next digit; split between them.
        start = top - 3
        follows = index + 1 < len(rows) and rows[index + 1][2]["page"] == anchor["page"]
        stop = rows[index + 1][1] - 2 if follows else bottoms.get(anchor["page"], 1e9)
        band = [line for line in content
                if line["page"] == anchor["page"] and start <= line["rect"][1] < stop]
        collected: dict[str, list[dict]] = {"sub": [], "materi": [], "metode": []}
        for line in band:
            key = column(line)
            if key in collected and _squash(line["text"]):
                collected[key].append(line)
        for key in collected:
            collected[key].sort(key=lambda line: line["rect"][1])
        cells.append({
            "week": week,
            "page": anchor["page"],
            "rect": anchor["rect"],
            "sub": _squash(_MG_TAIL.sub(" ", " ".join(line["text"] for line in collected["sub"]))),
            "materi": _bullets(collected["materi"]),
            "metode": _method_cell(collected["metode"]),
        })
    return cells


def _bullets(lines: list[dict]) -> list[str]:
    """Split a cell into entries; a wrapped line joins the entry above it.

    Bullet glyphs and outline numbers both start a new entry.
    """
    numbered = re.compile(r"^\d{1,2}(?:\.\d{1,2})*\.?\s")
    items: list[str] = []
    for line in lines:
        text = _squash(line["text"])
        starts = re.match(r"^[-•*·]\s*", text)
        if starts or numbered.match(text) or not items:
            items.append(re.sub(r"^[-•*·]\s*", "", text))
        else:
            items[-1] = f"{items[-1]} {text}"
    return [item.strip() for item in items if len(item.strip()) > 2]


def _method_cell(lines: list[dict]) -> list[str]:
    """Method names inside a `Bentuk dan Metode` cell.

    Only the `Metode:` value is read. A wrapped value continues while the
    previous line ended with a list separator; a phrase that does not belong to
    a list (the cell's own topic wording) ends it.
    """
    parts: list[str] = []
    taking = False
    pending = False
    for line in lines:
        text = _squash(line["text"])
        bare = text.lstrip("-•*· ")
        label = _METHOD_LABEL.match(bare)
        if label is not None:
            taking = True
            if label["value"]:
                parts.append(label["value"])
            pending = label["value"].strip().endswith((",", ";"))
            continue
        if _CELL_LABEL.match(bare):
            taking = False
            pending = False
            continue
        if taking and bare:
            parts.append(bare)
            ends = bare.endswith((",", ";"))
            if not (pending or ends):
                taking = False
            pending = ends
    found = []
    for item in re.split(r"[,;]", " ".join(parts)):
        item = _squash(item)
        if 2 < len(item) < 60 and re.search(r"[A-Za-z]{3}", item):
            found.append(item[:1].upper() + item[1:] if item.islower() else item)
    return list(dict.fromkeys(found))


def _ordered(blocks: list[dict]) -> list[dict]:
    return sorted(blocks, key=lambda block: (block["page"], block["rect"][1], block["rect"][0]))


def bahan_kajian(blocks: list[dict]) -> dict[int, dict[str, Any]]:
    """Numbered outline under the Bahan Kajian heading, grouped by topic number."""
    lines = _ordered(blocks)
    start = next((i for i, line in enumerate(lines)
                  if _is_heading(line["text"]) and _BAHAN_SECTION.search(_norm(line["text"]))), None)
    if start is None:
        return {}
    anchor = lines[start]
    # The heading shares its row with other column captions; only ignore those,
    # not a later real heading such as Pustaka.
    end = next((i for i, line in enumerate(lines[start + 1:], start + 1)
                if _is_heading(line["text"]) and (line["page"] > anchor["page"]
                                                  or line["rect"][1] > anchor["rect"][1] + 15)),
               len(lines))
    topics: dict[int, dict[str, Any]] = {}
    last: dict | None = None
    for line in lines[start + 1:end]:
        text = _squash(line["text"])
        item = _ITEM.match(text)
        if item is not None:
            topic = topics.setdefault(int(item["no"].split(".")[0]), {"title": "", "items": []})
            topic["items"].append(f"{item['no']} {item['title']}")
            last = line
            continue
        topic_match = _TOPIC.match(text)
        if topic_match is not None:
            topics.setdefault(int(topic_match["no"]), {"title": topic_match["title"], "items": []})
            last = line
            continue
        # A wrapped line continues whichever list entry it sits under, but only
        # when it is the next line of that same column; a following section in
        # another block must not be swallowed.
        wrapped = (topics and len(text) > 3 and not _is_heading(text) and last is not None
                   and line["page"] == last["page"]
                   and abs(line["rect"][0] - last["rect"][0]) <= 30
                   and 0 <= line["rect"][1] - last["rect"][3] <= 20)
        if not wrapped:
            continue
        tail = topics[max(topics)]
        if tail["items"]:
            tail["items"][-1] = f"{tail['items'][-1]} {text}".strip()
        else:
            # A topic heading is one line; do not absorb the next block.
            continue
        last = line
    return topics


def _continuations(lines: list[dict], line: dict, *, window: float = 24.0) -> list[str]:
    """Lines in the same column just below `line`, i.e. a wrapped cell."""
    picks = [unit for unit in lines
             if unit is not line and unit["page"] == line["page"]
             and abs(unit["rect"][0] - line["rect"][0]) <= 20
             and 0 < unit["rect"][1] - line["rect"][1] <= window]
    picks.sort(key=lambda unit: unit["rect"][1])
    found: list[str] = []
    for unit in picks:
        text = _squash(unit["text"])
        if _METHOD_END.match(text) or ":" in text[:12]:
            break
        # Broken table cells leave two-letter fragments; they are not wording.
        if re.search(r"[A-Za-z]{3}", text):
            found.append(text)
    return found


def method_vocabulary(blocks: list[dict]) -> list[str]:
    """Method names listed after a `Metode:` label, normalized once and deduplicated."""
    lines = _ordered(blocks)
    found: list[str] = []
    for line in lines:
        match = _METHOD.match(_squash(line["text"]))
        if match is None:
            continue
        parts = [match["value"], *_continuations(lines, line)]
        for item in re.split(r"[,;]", " ".join(parts)):
            item = _squash(item)
            if 2 < len(item) < 60:
                found.append(item[:1].upper() + item[1:] if item.islower() else item)
    unique = list(dict.fromkeys(found))
    # A fragmented cell can leave a bare prefix of a full name ("Diskusi" for
    # "Diskusi kelompok/kelas"); the longer wording is the document's own.
    return [item for item in unique
            if not any(other.lower().startswith(item.lower() + " ") for other in unique)]


def _unique(records: list[dict], kind: str) -> list[dict]:
    """One record per code in document order, keeping the longest wording."""
    kept: dict[str, dict] = {}
    for record in records:
        if record["kind"] != kind:
            continue
        previous = kept.get(record["code"])
        if previous is None or len(record["text"]) > len(previous["text"]):
            kept[record["code"]] = record
    return list(kept.values())


def _code_number(code: str) -> str:
    """Trailing numeric token of a code: `CPMK9.1` -> `9.1`, `M2` -> `2`."""
    match = re.search(r"(\d+(?:\.\d+)?)\s*$", code)
    return match.group(1) if match else code


def _parent_numbers(text: str) -> list[str]:
    """Codes cited in a bracketed or trailing citation.

    e.g. `(M1, M2)` or `[CPPS 9, CPMK 9.1 & 9.2]` -> `["1", "2"]` / `["9.1", "9.2"]`.
    """
    numbers: list[str] = []
    for cite in _CITE.finditer(text):
        for token in re.split(r"[,;/&]|\bdan\b", cite["inside"]):
            match = _PARENT_TOKEN.match(_squash(token))
            if match is not None:
                numbers.append(match.group(1) or match.group(2))
    return list(dict.fromkeys(numbers))


def _week_citations(blocks: list[dict]) -> dict[int, list[str]]:
    """CPMK codes the document states for a week, e.g. `... (mg ke 3)`.

    The citation and its week marker can sit on different lines of the same
    capability block, so a short vertical look-back over the same column is used.
    """
    lines = [block for block in _ordered(blocks) if _squash(block["text"])]
    found: dict[int, list[str]] = {}
    for index, line in enumerate(lines):
        marker = re.search(r"mg\.?\s*ke\s*-?\s*(\d{1,2})", line["text"], re.IGNORECASE)
        if marker is None:
            continue
        numbers = _parent_numbers(line["text"])
        if not numbers:
            for previous in reversed(lines[max(0, index - 4):index]):
                if previous["page"] != line["page"]:
                    break
                if abs(previous["rect"][0] - line["rect"][0]) > 12:
                    continue
                numbers = _parent_numbers(previous["text"])
                if numbers:
                    break
        if numbers:
            found.setdefault(int(marker.group(1)), []).extend(numbers)
    return {week: list(dict.fromkeys(values)) for week, values in found.items()}


def _parent_fallback(sub: dict, cpmk: list[dict]) -> str | None:
    """Nearest CPMK line above the Sub-CPMK, as the document itself orders them."""
    for record in reversed(cpmk):
        if (record["page"], record["rect"][1]) < (sub["page"], sub["rect"][1]):
            return _code_number(record["code"])
    return None


def align_topics(subs: list[dict], topics: dict[int, dict[str, Any]]) -> dict[str, int]:
    """Pair Sub-CPMK codes with topic numbers by position, only when counts match."""
    if len(subs) == len(topics) and subs:
        return {sub["code"]: number for sub, number in zip(subs, sorted(topics))}
    return {}


def _materi(topic: dict[str, Any] | None) -> list[str]:
    if topic is None:
        return []
    text = [topic["title"]] if topic["title"] else []
    return [part for part in text + topic["items"] if part]


def _metode(metode: list[str], model_metode: list[str] | None) -> list[str]:
    return list(dict.fromkeys(model_metode or metode))


def _model_links(draft: dict, adapter: Any, payload: dict) -> dict[str, Any]:
    """Ask the model for the semantic links; keep only claims grounded in source text."""
    source = " ".join(_norm(block["text"]) for block in draft["blocks"])
    response = adapter.generate_json("rps_mapping", payload, config={"authorized": True})
    if not isinstance(response, dict):
        return {"align": {}, "materi": {}, "metode": [], "dropped": ["respons bukan objek JSON"]}
    dropped: list[str] = []
    accepted: list[dict] = []

    def grounded(text: Any) -> bool:
        return isinstance(text, str) and _norm(text) in source

    align: dict[str, int] = {}
    for link in response.get("align") or []:
        if not isinstance(link, dict) or not grounded(link.get("quote")):
            dropped.append(f"align {link!r}")
            continue
        try:
            align[str(link["sub_code"])] = int(link["topic_no"])
        except (KeyError, TypeError, ValueError):
            dropped.append(f"align {link!r}")
            continue
        accepted.append({"component": "Sub-CPMK", "code": str(link["sub_code"]),
                         "quote": _squash(link["quote"]),
                         "text": f"topik {link['topic_no']}"})
    materi: dict[int, str] = {}
    for item in response.get("materi") or []:
        if not isinstance(item, dict) or not grounded(item.get("quote")):
            dropped.append(f"materi {item!r}")
            continue
        try:
            materi[int(item["topic_no"])] = _squash(str(item["ringkasan"]))
        except (KeyError, TypeError, ValueError):
            dropped.append(f"materi {item!r}")
            continue
        accepted.append({"component": "Bahan Kajian", "code": str(item["topic_no"]),
                         "quote": _squash(item["quote"]), "text": _squash(str(item["ringkasan"]))})
    metode = response.get("metode")
    metode = [_squash(item) for item in metode if isinstance(item, str)] if isinstance(metode, list) else []
    return {"align": align, "materi": materi, "metode": metode, "dropped": dropped, "accepted": accepted}


def propose(draft: dict[str, Any], *, adapter: Any = None, authorized: bool = False) -> dict[str, Any]:
    """Build a canonical payload plus a review report of every unproven link."""
    if adapter is not None and authorized is not True:
        raise PermissionError("Explicit authorization is required before sending document text to a model")
    base = to_canonical(draft)
    course = base["mata_kuliah"][0]

    cpmk = _unique(draft["records"], "CPMK")
    subs = _unique(draft["records"], "SUB-CPMK")
    rows = week_table(draft["blocks"], draft.get("path"))
    row_by_week = {row["week"]: row for row in rows}
    derived_weeks: dict[str, int] = {}
    if not subs and rows:
        # No coded Sub-CPMK anywhere: the weekly table's capability column is
        # the document's own statement of what each week teaches.
        for row in rows:
            text = row["sub"].strip()
            if len(text) < 8 or not _is_prose(text):
                continue
            code = f"SUB-W{row['week']:02d}"
            subs.append({"kind": "SUB-CPMK", "code": code, "text": text,
                         "page": row["page"], "rect": row["rect"], "evidence": text,
                         "parent": None, "derived": True})
            derived_weeks[code] = row["week"]

    topics = bahan_kajian(draft["blocks"])
    if not topics:
        topics = {week: {"title": "", "items": row["materi"]}
                  for week, row in row_by_week.items() if row["materi"]}
    metode = method_vocabulary(draft["blocks"])
    if not metode and rows:
        metode = list(dict.fromkeys(name for row in rows for name in row["metode"]))
    cpmk_numbers = {_code_number(item["code"]) for item in cpmk}
    week_cites = _week_citations(draft["blocks"]) if derived_weeks else {}
    parents: dict[str, list[str]] = {}
    for sub in subs:
        numbers = _parent_numbers(sub["text"])
        if not numbers and sub["code"] in derived_weeks:
            numbers = week_cites.get(derived_weeks[sub["code"]], [])
        parents[sub["code"]] = [number for number in numbers if number in cpmk_numbers]
    alignment = dict(derived_weeks) if derived_weeks else align_topics(subs, topics)
    model_materi: dict[int, str] = {}
    model_note: list[str] | None = None
    model_error: str | None = None
    model_items: list[dict] = []
    metode_override: list[str] | None = None
    if adapter is not None:
        try:
            links = _model_links(draft, adapter, {
                "sub_cpmk": [{"code": sub["code"], "teks": sub["text"]} for sub in subs],
                "topics": [{"no": number, **topic} for number, topic in sorted(topics.items())],
                "metode": metode,
            })
        except Exception as error:  # the model may only refine; rules stay authoritative
            model_error = f"Model gagal: {type(error).__name__}"
        else:
            alignment = {**alignment, **links["align"]}
            model_materi, model_note = links["materi"], links.get("dropped")
            model_items = links["accepted"]
            metode = _metode(metode, links["metode"])
            metode_override = links["metode"] or None

    sequence = [(_code_number(item["code"]), item) for item in cpmk]
    grouped: dict[str, list[dict]] = {number: [] for number, _ in sequence}
    without_parent: list[str] = []
    from_position: set[str] = set()
    for sub in subs:
        owners = parents[sub["code"]]
        if not owners:
            if sub.get("derived"):
                # A table row carries no citation; its parent is not in the
                # document and must stay unproven rather than be guessed.
                without_parent.append(sub["code"])
                continue
            fallback = _parent_fallback(sub, cpmk) if cpmk else None
            if fallback is None or fallback not in grouped:
                without_parent.append(sub["code"])
                continue
            owners = [fallback]
            from_position.add(sub["code"])
        for owner in dict.fromkeys(owners):
            if owner in grouped:
                grouped[owner].append(sub)

    def teks_of(sub: dict) -> str:
        text = sub["text"]
        if parents[sub["code"]]:
            text = _LEAD_CITE.sub("", _TAIL_PARENS.sub("", text))
        return text.strip()

    def metode_of(sub: dict) -> list[str]:
        if metode_override:
            return metode_override
        if metode:
            return metode
        week = alignment.get(sub["code"])
        row = row_by_week.get(week) if week is not None else None
        return row["metode"] if row and row["metode"] else metode

    def materi_of(sub: dict) -> list[str]:
        week = alignment.get(sub["code"])
        if week in model_materi:
            return [model_materi[week]]
        if sub["code"] in derived_weeks:
            row = row_by_week.get(derived_weeks[sub["code"]])
            return row["materi"] if row else []
        return _materi(topics.get(week))

    payload_cpmk: list[dict] = []
    for number, record in sequence:
        entries = grouped[number]
        payload_cpmk.append({
            "id": f"CPMK-{len(payload_cpmk) + 1:02d}",
            "teks": _CPL_CITE.sub("", record["text"]).strip(),
            "sub_cpmk": [
                {
                    "id": f"CPMK-{len(payload_cpmk) + 1:02d}-SUB-{index:02d}",
                    "teks": teks_of(sub),
                    "materi": materi_of(sub),
                    "metode": metode_of(sub),
                }
                for index, sub in enumerate(entries, 1)
            ],
        })
    course["cpmk"] = payload_cpmk
    from .schema import validate_payload
    validate_payload(base)
    return {
        "canonical": base,
        "model_items": model_items,
        "report": {
            "topics": sorted(topics),
            "weeks": len(rows),
            "sub_cpmk": [sub["code"] for sub in subs],
            "subs_from_table": sorted(derived_weeks),
            "parents_from_document": sorted(code for code, owners in parents.items() if owners),
            "parents_from_position": sorted(from_position),
            "subs_without_parent": without_parent,
            "alignment": ("model" if model_note is not None else
                          "week" if derived_weeks else "ordinal" if alignment else "none"),
            "aligned": len(alignment),
            "metode": metode,
            "model_dropped": model_note or [],
            "model_error": model_error,
        },
    }