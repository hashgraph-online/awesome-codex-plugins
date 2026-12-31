import gzip
import importlib.util
import io
import json
import os
import tempfile
import unittest
from email.message import Message
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).parents[1] / "scripts" / "fetch_report_document.py"
SPEC = importlib.util.spec_from_file_location("downloader", SCRIPT)
downloader = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(downloader)


def response(body):
    r = io.BytesIO(body)
    r.headers = Message()
    r.status = 200
    r.headers["Content-Length"] = str(len(body))
    return r


class DocumentTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.output = Path(folder.name) / "report.tsv"

    def test_streams_plain_and_gzip_without_returning_rows(self):
        data = "item\tunits\nPRIVATE_VALUE\t1\n".encode()
        for compressed in (False, True):
            r = response(gzip.compress(data) if compressed else data)
            summary = downloader.save(r, self.output)
            self.assertEqual(self.output.read_bytes(), data)
            self.assertEqual(summary["rows_after_header"], 1)
            self.assertEqual(summary["was_gzip"], compressed)
            self.assertNotIn("PRIVATE_VALUE", json.dumps(summary))
            if os.name == "posix":
                self.assertEqual(self.output.stat().st_mode & 0o077, 0)
            self.output.unlink()

    def test_failed_transfers_leave_no_partial_file(self):
        for body in [gzip.compress(b"abc")[:-3], b"short"]:
            r = response(body)
            r.headers.replace_header("Content-Length", "1000")
            with self.assertRaises(EOFError):
                downloader.save(r, self.output)
            self.assertFalse(self.output.exists())

    def test_existing_file_is_untouched(self):
        self.output.write_bytes(b"original")
        with self.assertRaises(FileExistsError):
            downloader.save(response(b"new"), self.output)
        self.assertEqual(self.output.read_bytes(), b"original")

    def test_rejects_non_document_origins(self):
        for value in (
            "http://test.amazonaws.com/path?query=1",
            "https://other.invalid/path?query=1",
            "https://bucket.amazonaws.com.other.invalid/?x=1",
            "https://user@test.amazonaws.com/path?x=1",
        ):
            with self.assertRaises(ValueError):
                downloader.document_url(value)

    def run_main(self, out, failure=None):
        err = io.StringIO()
        with (
            patch.object(downloader.urllib.request, "build_opener") as opener,
            patch("sys.stdin", io.StringIO("https://test.amazonaws.com/path?signature=SECRET")),
            patch("sys.stderr", err),
            patch("sys.argv", ["download", "--out", str(out)]),
        ):
            opener.return_value.open.side_effect = failure
            code = downloader.main()
        self.assertNotIn("SECRET", err.getvalue())
        return code, err.getvalue(), opener.return_value.open.called

    def test_bad_destination_does_not_use_the_link(self):
        code, message, fetched = self.run_main(self.output.parent / "missing" / "report.tsv")
        self.assertEqual((code, fetched), (2, False))
        self.assertIn("Destination folder not found", message)
        self.output.write_bytes(b"original")
        code, message, fetched = self.run_main(self.output)
        self.assertEqual((code, fetched), (2, False))
        self.assertIn("Destination exists", message)

    def test_unreachable_host_is_named_without_the_signature(self):
        failure = downloader.urllib.error.URLError("https://test.amazonaws.com/?signature=SECRET")
        code, message, _ = self.run_main(self.output, failure)
        self.assertEqual(code, 2)
        self.assertIn("Could not reach test.amazonaws.com", message)

    def test_download_uses_private_input_and_redacts_failures(self):
        signed = "https://test.amazonaws.com/path?example=1&amp;signature=SECRET"
        for failure in (False, True):
            out, err = io.StringIO(), io.StringIO()
            with (
                patch.object(downloader.urllib.request, "build_opener") as opener,
                patch("sys.stdin", io.StringIO(signed)),
                patch("sys.stdout", out),
                patch("sys.stderr", err),
                patch("sys.argv", ["download", "--out", str(self.output)]),
            ):
                transfer = opener.return_value.open
                if failure:
                    transfer.side_effect = OSError(signed)
                else:
                    transfer.return_value = response(b'{"private":"sensitive"}')
                self.assertEqual(downloader.main(), 2 if failure else 0)
                self.assertEqual(transfer.call_args.args[0], signed.replace("&amp;", "&"))
                self.assertNotIn("SECRET", out.getvalue() + err.getvalue())
                self.assertNotIn("sensitive", out.getvalue() + err.getvalue())
            self.output.unlink(missing_ok=True)
