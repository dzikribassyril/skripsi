import importlib.util
import io
from pathlib import Path
import socket
import tempfile
import unittest
from unittest.mock import patch
import zipfile

MODULE = Path(__file__).resolve().parents[2] / "src" / "rps_collection" / "download.py"
spec = importlib.util.spec_from_file_location("rps_download", MODULE)
downloader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(downloader)


class DownloadTests(unittest.TestCase):
    def test_public_url_validation(self):
        for url in ("file:///etc/passwd", "http://user:pass@example.com/", "http://127.0.0.1/"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                downloader._target(url)
        answers = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("8.8.8.8", 80)),
                   (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.1", 80))]
        with patch.object(downloader.socket, "getaddrinfo", return_value=answers):
            with self.assertRaises(ValueError):
                downloader._target("http://example.com/")

    def test_signatures(self):
        self.assertEqual(downloader._extension(b"%PDF-1.7\n"), ".pdf")
        output = io.BytesIO()
        with zipfile.ZipFile(output, "w") as archive:
            archive.writestr("[Content_Types].xml", "")
            archive.writestr("word/document.xml", "")
        self.assertEqual(downloader._extension(output.getvalue()), ".docx")
        with self.assertRaises(ValueError):
            downloader._extension(b"PK\x03\x04junk")

    def test_robots_fail_closed(self):
        with patch.object(downloader, "_target", return_value=(downloader.urlsplit("https://example.com/a"), 443, "8.8.8.8")):
            with patch.object(downloader, "_request", return_value=(404, {}, b"")):
                with self.assertRaises(ValueError):
                    downloader._robots_allowed("https://example.com/a")
            with patch.object(downloader, "_request", return_value=(200, {}, b"User-agent: *\nDisallow: /private")):
                with self.assertRaises(ValueError):
                    downloader._robots_allowed("https://example.com/private")

    def test_redirect_and_deduplication(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "existing"
            source.mkdir()
            old = source / "original.pdf"
            old.write_bytes(b"%PDF-1.7\n")
            responses = [(302, {"Location": "https://other.example/doc"}, b""),
                         (200, {}, old.read_bytes())]
            with patch.object(downloader, "_robots_allowed") as robots, patch.object(downloader, "_request", side_effect=responses):
                result = downloader.download("https://example.com/start", root / "dest", [source])
            self.assertTrue(result["duplicate"])
            self.assertEqual(Path(result["path"]), old)
            self.assertEqual(result["final_url"], "https://other.example/doc")
            self.assertEqual(robots.call_count, 2)
            self.assertFalse((root / "dest").exists())

    def test_redirect_private_target_rejected(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(downloader, "_request", return_value=(302, {"Location": "http://127.0.0.1/"}, b"")):
            with patch.object(downloader, "_robots_allowed", side_effect=lambda url: downloader._target(url)):
                with patch.object(downloader.socket, "getaddrinfo", side_effect=[[(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("8.8.8.8", 80))], [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 80))]]):
                    with self.assertRaises(ValueError):
                        downloader.download("http://example.com/", tmp)

    def test_raw_destination_rejected(self):
        raw = MODULE.resolve().parents[2] / "data" / "raw"
        with self.assertRaises(ValueError):
            downloader.download("https://example.com", raw / "test")


if __name__ == "__main__":
    unittest.main()
