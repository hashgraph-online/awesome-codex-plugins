"""Check how the bundled example distinguishes proof, counterexample and tool failure."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

TOOL = Path(__file__).resolve().parents[1] / 'skills/repo-contracts-and-boundaries/scripts/formal.py'
NEGATIVE = (12, 'Invariant AtMostOnce is violated.\nState 5:\n/\\ effects = 2\n')
POSITIVE = (0, 'Model checking completed. No error has been found.\n9 distinct states found')
PROOF = (0, "'Retry.exactlyOnce' does not depend on any axioms")


class FormalTest(unittest.TestCase):
    def check_tools(self, negative=NEGATIVE, positive=POSITIVE, proof=PROOF):
        formal = runpy.run_path(str(TOOL))
        runs = [subprocess.CompletedProcess([], code, output)
                for code, output in (negative, positive, proof)]
        with patch('subprocess.run', side_effect=runs) as mocked:
            result = formal['verify'](['java', '-cp', 'trusted.jar', 'tlc2.TLC'], 'lean')
        self.assertEqual(mocked.call_count, 3)
        for command in mocked.call_args_list:
            self.assertFalse(Path(command.kwargs['cwd']).exists())
        return result

    def test_control_and_proof_required(self):
        report = self.check_tools()
        self.assertTrue(report['passed'])
        self.assertEqual(len(report['inputs']), 4)
        self.assertFalse(self.check_tools(negative=POSITIVE)['passed'])
        self.assertFalse(self.check_tools(negative=(1, 'configuration failed'))['passed'])
        self.assertFalse(self.check_tools(positive=NEGATIVE)['passed'])
        self.assertFalse(self.check_tools(positive=(0, ''))['passed'])
        trivial = (0, POSITIVE[1].replace('9 distinct', '1 distinct'))
        self.assertFalse(self.check_tools(positive=trivial)['passed'])

    def test_incomplete_proof_is_not_success(self):
        for proof in [(0, ''), (0, "declaration uses 'sorry'\n" + PROOF[1]),
                      (0, "'Retry.exactlyOnce' depends on axioms: [sorryAx]"),
                      (1, PROOF[1])]:
            self.assertFalse(self.check_tools(proof=proof)['passed'])

    def test_missing_tool_blocks_instead_of_installing(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / 'missing'
            cmd = [sys.executable, str(TOOL), '--lean', str(missing), '--tlc-jar', str(missing)]
            result = subprocess.run(cmd, capture_output=True, text=True, cwd=tmp)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(json.loads(result.stdout)['passed'])
            self.assertEqual(list(Path(tmp).iterdir()), [])
