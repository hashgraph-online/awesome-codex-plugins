"""Exercise deployment receipt preparation and verification with fixtures."""

import contextlib
import hashlib
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HELPER = Path(__file__).resolve().with_name("verify-deployment.py")


def run_helper(*args, cwd=None):
    return subprocess.run([sys.executable, "-B", str(HELPER), *map(str, args)], check=False, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8", timeout=5)


class Receipts(unittest.TestCase):
    def test_absolute_paths_are_independent_of_cwd_and_relative_paths_are_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            target = base / "helper"
            target.write_text("fixture")
            target.chmod(0o600)
            path = base / "receipt.json"
            row = {"path": str(target), "mode": 0o600, "sha256": hashlib.sha256(target.read_bytes()).hexdigest()}
            for name, expected in ((str(target), 0), ("helper", 2)):
                row["path"] = name
                path.write_text(json.dumps({"version": 1, "files": [row]}))
                result = run_helper("--receipt", path, cwd="/")
                self.assertEqual(result.returncode, expected, result.stderr)

    def test_invalid_shapes_exit_two_without_tracebacks(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "receipt.json"
            for data in ([], None, True, {}, {"version": True, "files": [{}]}, {"version": 1, "files": ["x"]}, {"version": 1, "files": [{"path": "x", "mode": "600", "sha256": "bad"}]}):
                path.write_text(json.dumps(data))
                result = run_helper("--receipt", path)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertNotIn("Traceback", result.stderr)

    def test_candidate_round_trip_preserves_literal_path(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            target = base / "helper"
            target.write_bytes(b"fixture")
            spelled = str(base) + "/./helper"
            candidate = run_helper("--candidate", spelled, cwd="/")
            self.assertEqual(candidate.returncode, 0, candidate.stderr)
            self.assertEqual(json.loads(candidate.stdout)["files"][0]["path"], spelled)

            receipt = base / "receipt.json"
            receipt.write_text(candidate.stdout, encoding="utf-8")
            comparison = run_helper("--receipt", receipt)
            self.assertEqual(comparison.returncode, 0, comparison.stderr)
            self.assertEqual(json.loads(comparison.stdout), {"matches": True, "changed": []})

    def test_candidate_failure_does_not_print_partial_receipt(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            target = base / "helper"
            target.write_bytes(b"fixture")
            result = run_helper("--candidate", target, base / "missing")
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, "")

    def test_receipt_changed_during_verification_does_not_report_success(self):
        spec = importlib.util.spec_from_file_location("receipt_helper", str(HELPER))
        assert spec is not None
        assert spec.loader is not None
        verifier = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(verifier)
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            target = base / "helper"
            target.write_bytes(b"fixture")
            receipt = base / "receipt.json"
            replacement = base / "replacement.json"
            candidate = run_helper("--candidate", target)
            self.assertEqual(candidate.returncode, 0, candidate.stderr)
            receipt.write_text(candidate.stdout, encoding="utf-8")
            replacement.write_text(candidate.stdout, encoding="utf-8")

            def replace_receipt(_entry):
                replacement.replace(receipt)
                return True

            with contextlib.ExitStack() as stack:
                stack.enter_context(mock.patch.object(verifier, "matches_file", replace_receipt))
                stdout = stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
                stack.enter_context(contextlib.redirect_stderr(io.StringIO()))
                failure = stack.enter_context(self.assertRaises(SystemExit))
                verifier.main(["--receipt", str(receipt)])
            self.assertEqual(failure.exception.code, 2)
            self.assertEqual(stdout.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
