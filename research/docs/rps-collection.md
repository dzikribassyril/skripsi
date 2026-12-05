# RPS collection prototype

Independent of the analyzer. Finds search queries, records manually discovered URLs, downloads public PDF/DOCX after explicit authorization, and extracts review-only CPMK/Sub-CPMK candidates. Optional LLM extraction sends PDF text to the configured localhost router; it does not infer parent links or provide verified training labels.

## Run (PowerShell, from research/)

```powershell
$env:PYTHONPATH = 'src'
.\.venv\Scripts\python.exe -m rps_collection queries basis-data
.\.venv\Scripts\python.exe -m rps_collection add basis-data 'https://example.org/rps.pdf' --source-page 'https://example.org/' --query 'search terms'
.\.venv\Scripts\python.exe -m rps_collection fetch 'https://example.org/rps.pdf' --authorize-download
.\.venv\Scripts\python.exe -m rps_collection show 'https://example.org/rps.pdf'
```

URLs above are placeholders, not real sources. Run `python -m rps_collection --help` for commands and groups. Discover links via search MCP separately and add each direct URL. Inspect site terms and rights before downloading; `--authorize-download` records user intent, not legal verification. No automatic MCP integration or bulk search exists yet.

Data is stored in `data/collected_rps/` separately from immutable `data/raw/`. The SQLite catalog records source URL, search information, download details, SHA-256 and unknown reuse permission. Existing PDF files are hashed read-only for exact deduplication. Hash does not detect similar content. Extraction JSON records provisional detections and evidence; completeness means detected candidates, not confirmed absence. For DOCX, source locations are omitted because the existing parser uses synthetic page positions. Assembled candidate text may combine or truncate lines; the evidence quote need not cover all text. Review original documents manually.

Downloader refuses non-public addresses and checks every redirect. It requires a successful, permitting robots.txt on every host (including redirects), so some otherwise accessible sites will be skipped. It applies a 20 MiB cap, 15-second socket timeout, and one-second per-host delay within one process. DNS and full download duration have no strict overall deadline. Signature checks do not prove documents are safe or RPS; treat downloaded documents as untrusted. DOC, OCR and semantic duplicate detection are not implemented. LLM outputs are provisional and are not academic validation; router aliases can resolve to different models per request.

## Tests

```powershell
.\.venv\Scripts\python.exe tests\rps_collection\test_catalog_extract.py
.\.venv\Scripts\python.exe tests\rps_collection\test_download.py
```
