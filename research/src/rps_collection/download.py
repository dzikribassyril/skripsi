"""Download public PDF/DOCX documents without following unsafe network targets.

Returns source and final URLs, SHA-256, path, and duplicate status. Network
errors, unsafe URLs, robots denial, and invalid documents raise ValueError or
an OSError. DNS lookup itself is governed by the system resolver timeout.
"""

import hashlib
import http.client
import ipaddress
import os
from pathlib import Path
import socket
import ssl
import threading
import time
from urllib.parse import urljoin, urlsplit, urlunsplit
from urllib.robotparser import RobotFileParser
import zipfile
from io import BytesIO

MAX_BYTES = 20 * 1024 * 1024
MAX_ROBOTS_BYTES = 512 * 1024
TIMEOUT = 15
MAX_REDIRECTS = 5
HOST_DELAY = 1.0
USER_AGENT = "RPSResearchBot/1.0"
_lock = threading.Lock()
_last_request = {}


def _target(url):
    parts = urlsplit(url)
    if (parts.scheme not in ("http", "https") or not parts.hostname
            or parts.username is not None or parts.password is not None):
        raise ValueError("Invalid public HTTP(S) URL")
    try:
        port = parts.port or (443 if parts.scheme == "https" else 80)
        addresses = socket.getaddrinfo(parts.hostname, port, type=socket.SOCK_STREAM)
        if not addresses or any(not ipaddress.ip_address(a[4][0].split('%')[0]).is_global for a in addresses):
            raise ValueError("URL resolves to a non-public address")
    except (OSError, ValueError) as exc:
        raise ValueError("Invalid or unresolvable public URL") from exc
    return parts, port, addresses[0][4][0]


def _request(url, limit):
    parts, port, address = _target(url)
    host = parts.hostname
    with _lock:
        wait = HOST_DELAY - (time.monotonic() - _last_request.get(host.lower(), float('-inf')))
        if wait > 0:
            time.sleep(wait)
        _last_request[host.lower()] = time.monotonic()
    conn = http.client.HTTPConnection(host, port, timeout=TIMEOUT)
    try:
        sock = socket.create_connection((address, port), timeout=TIMEOUT)
        if parts.scheme == "https":
            try:
                sock = ssl.create_default_context().wrap_socket(sock, server_hostname=host)
            except Exception:
                sock.close()
                raise
        conn.sock = sock
        path = urlunsplit(("", "", parts.path or "/", parts.query, ""))
        conn.request("GET", path, headers={"User-Agent": USER_AGENT, "Accept-Encoding": "identity"})
        response = conn.getresponse()
        headers = dict(response.getheaders())
        if 300 <= response.status < 400:
            return response.status, headers, b""
        length = response.getheader("Content-Length")
        if length is not None:
            try:
                if int(length) < 0 or int(length) > limit:
                    raise ValueError("Response exceeds size limit")
            except ValueError as exc:
                raise ValueError("Invalid or oversized Content-Length") from exc
        data = response.read(limit + 1)
        if len(data) > limit:
            raise ValueError("Response exceeds size limit")
        return response.status, headers, data
    finally:
        conn.close()


def _robots_allowed(url):
    parts, _, _ = _target(url)
    robots_url = urlunsplit((parts.scheme, parts.netloc, "/robots.txt", "", ""))
    status, _, data = _request(robots_url, MAX_ROBOTS_BYTES)
    if status != 200:
        raise ValueError("robots.txt unavailable")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("Invalid robots.txt encoding") from exc
    parser = RobotFileParser()
    parser.parse(text.splitlines())
    if not parser.can_fetch(USER_AGENT, url):
        raise ValueError("robots.txt disallows URL")


def _extension(data):
    if data.startswith(b"%PDF-"):
        return ".pdf"
    if data.startswith(b"PK\x03\x04"):
        try:
            with zipfile.ZipFile(BytesIO(data)) as archive:
                names = set(archive.namelist())
                if "[Content_Types].xml" in names and "word/document.xml" in names:
                    return ".docx"
        except (zipfile.BadZipFile, OSError):
            pass
    raise ValueError("Not a PDF or DOCX")


def download(url, dest_dir, existing_dirs=()):
    """Download once; return metadata. Existing directories are read-only.

    Files use their SHA-256 as name; exclusive creation prevents overwrites.
    Redirects are checked independently, including robots.txt on each origin.
    """
    destination = Path(dest_dir).resolve()
    raw = (Path(__file__).resolve().parents[2] / "data" / "raw").resolve()
    if destination == raw or raw in destination.parents:
        raise ValueError("Destination must not be inside raw data")
    current = url
    for hop in range(MAX_REDIRECTS + 1):
        _robots_allowed(current)
        status, headers, data = _request(current, MAX_BYTES)
        if status in (301, 302, 303, 307, 308):
            location = next((v for k, v in headers.items() if k.lower() == "location"), None)
            if not location or hop == MAX_REDIRECTS:
                raise ValueError("Missing redirect location or too many redirects")
            current = urljoin(current, location)
            continue
        if status != 200:
            raise ValueError(f"Download returned HTTP {status}")
        break
    extension = _extension(data)
    digest = hashlib.sha256(data).hexdigest()
    for directory in (*existing_dirs, destination):
        directory = Path(directory)
        if not directory.is_dir():
            continue
        for path in directory.rglob("*"):
            if path.is_file():
                with path.open("rb") as stream:
                    if hashlib.file_digest(stream, "sha256").hexdigest() == digest:
                        return {"url": url, "final_url": current, "sha256": digest,
                                "path": str(path), "duplicate": True}
    destination.mkdir(parents=True, exist_ok=True)
    path = destination / (digest + extension)
    try:
        with path.open("xb") as stream:
            stream.write(data)
    except FileExistsError as exc:
        raise ValueError("Destination already exists") from exc
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return {"url": url, "final_url": current, "sha256": digest,
            "path": str(path), "duplicate": False}
