"""A small shop with a history, and the helpers that the tests of `agent-ready` and `where` share."""

import json

import pytest

from forge_test_helpers import load_zagrosi_module, run_raw
from test_undo import git, write

INVOICES = '''"""Invoices: what a customer owes and when to say so."""


def total(invoice):
    return sum(line.price for line in invoice.lines)


def remind(customer, invoice):
    return f"{customer}: invoice {invoice} is due"
'''
STOCK = '''"""Stock: what lies in the warehouse."""


def reserve(item, count):
    return item.free >= count
'''
MAIL = '''"""Letters to customers."""


def send(address, text):
    return address, text
'''


# What a file with a test in it holds at least; NAME is that of the file.
A_TEST = {".py": "def test_it(): ...\n", ".ts": "it('works', () => {});\n", ".js": "test('works', () => {});\n", ".mjs": "test('works', () => {});\n", ".go": "func TestIt(t *testing.T) {}\n",
          ".java": "class NAME {\n    @Test void works() {}\n}\n", ".kt": "class NAME {\n    @Test fun works() {}\n}\n", ".rb": "it 'works' do\nend\n", ".php": "public function testIt() {}\n",
          ".cs": "public class NAME\n{\n    [Fact] public void Works() {}\n}\n", ".rs": "#[test]\nfn works() {}\n", ".swift": "final class NAME: XCTestCase {\n    func testIt() {}\n}\n",
          ".exs": 'test "works" do\nend\n', ".cc": "TEST(Till, Works) {\n}\n", ".cpp": "TEST(Till, Works) {\n}\n"}


@pytest.fixture(scope="module")
def forge():
    return load_zagrosi_module()


def project(root, files):
    write(root, files)
    git(root, "init", "-q")
    git(root, "add", "-A")
    return files


def commit(root, files, message, author="Ada <ada@example.com>"):
    write(root, files)
    git(root, "add", "-A")
    git(root, "commit", "-qm", message, "--author", author)


@pytest.fixture
def shop(tmp_path):
    root = (tmp_path / "shop").resolve()
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    commit(root, {"shop/invoices.py": INVOICES, "shop/stock.py": STOCK, "shop/mail.py": MAIL, "shop/version.py": 'VERSION = "1.0.0"\n',
                  "tests/test_invoices.py": "from shop.invoices import remind, total\n\n\ndef test_total(): ...\n", "README.md": "# Shop\n"}, "Open the shop")
    commit(root, {"shop/invoices.py": INVOICES.replace("is due", "is overdue") + "    # sent again after two weeks\n"}, "Remind customers of overdue invoices")
    commit(root, {"shop/stock.py": STOCK.replace("item.free >= count", "item.free - item.held >= count")}, "fix(warehouse): reserve only free items (#12)")
    commit(root, {"shop/mail.py": MAIL + '\n\nthingamajig = "wholesalers get theirs first"\n'}, "Give wholesalers a faster thingamajig")
    commit(root, {"shop/version.py": 'VERSION = "1.1.0"\n'}, "Release 1.1.0")
    commit(root, {"shop/version.py": 'VERSION = "1.1.1"\n'}, "Pin the version of the shop", "dependabot[bot] <bot@example.com>")
    commit(root, {"README.md": "# Shop\n\nReminders go out twice.\n"}, "Explain how reminders go out")
    return root


def ask(root, *args, code=0):
    run = run_raw("agent-ready", "--target-dir", str(root), *args)
    assert run.returncode == code, run.stdout + run.stderr
    return json.loads(run.stdout)
