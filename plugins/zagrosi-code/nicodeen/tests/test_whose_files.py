"""A project's own files are told from those that a tool wrote or that came from elsewhere, and every command asks the same."""
import json

import pytest

from forge_test_helpers import SCRIPT, run_raw
from runtime_support import load_runtime
from test_undo import git, write


@pytest.fixture
def forge():
    return load_runtime(SCRIPT)


def under(folder, *names):
    return [f"{folder}/{name}" for name in names]


KIT = under("vendor", "modules.txt", "example.com/kit/pay.go")
SHOP = under("src", "index.ts", "pay/refund.ts", "pay/refund.test.ts", "render.php", "view.js", "app.css")


@pytest.mark.parametrize("own,others", [
    # Ports and adapters in Java, a module and a route that are called `build`, a seller, and the scripts that build Kubernetes.
    (under("src/main/java/shop", "adapter/out/persistence/OrderStore.java", "application/port/out/LoadOrder.java"), []),
    ([*under("daemon/server/router/build", "build.go", "build_routes.go"), "build/lib/release.sh", "build/common.sh"], KIT),
    (under("src/vendor", "vendor.controller.ts", "vendor.service.ts", "config.rs"), []),
    # What `tsc` leaves, with maps and without, also of a file that is gone, and in one package of several.
    (SHOP, under("build", "index.js", "pay/refund.js", "pay/refund.test.js", "index.d.ts")),
    (SHOP, under("out", "index.js", "index.js.map")),
    (SHOP, under("build", "src/index.js", "src/pay/refund.js")),
    (under("packages/api", "src/index.ts", "src/a.ts", "src/b.ts", "src/c.ts", "build.js"), under("packages/api/build", "index.js", "a.js", "b.js", "c.js", "old.js")),
    # What setuptools and WordPress leave, and a library with its smaller copy.
    (under("shop", "__init__.py", "orders.py"), under("build/lib", "shop/__init__.py", "shop/orders.py")),
    (under("src/shop", "__init__.py", "orders.py"), under("build/lib", "shop/__init__.py", "shop/orders.py")),
    (SHOP, under("build", "index.js", "index.asset.php", "view.js", "view.asset.php", "render.php")),
    (["src/kit.js"], under("build", "kit.js", "kit.min.js")),
    # One name that is the same proves nothing, nor do two in a folder with other scripts, nor scripts in TypeScript, whatever stands beside them.
    ([*SHOP, "build/index.js"], []),
    ([*SHOP, *under("build", "index.js", "view.js", "webpack.config.js")], []),
    ([*SHOP, "src/utils.ts", *under("build", "index.js", "utils.js", "webpack.config.js", "check.js")], []),
    ([*SHOP, *under("build", "index.ts", "index.js", "pay/refund.ts", "pay/refund.js")], []),
    (["utils.py", "config.py", *under("build", "utils.py", "config.py")], []),
    # Wherever they lie.
    (["src/generated.ts", "src/distance/a.ts"], ["package-lock.json", "go.sum", "src/api.gen.ts", "src/__generated__/a.ts", "third_party/zlib/a.c", "dist/a.js", "app/node_modules/a/build/a.js"]),
])
def test_what_is_a_projects_own(forge, own, others):
    found = forge.whose_files.Others([*own, *others])
    assert ([name for name in own if name in found], [name for name in others if name not in found]) == ([], [])


def test_the_names_are_read_only_where_a_folder_leaves_it_open(forge):
    def names():
        raise AssertionError("nobody needs them")
        yield

    found = forge.whose_files.Others(names())
    assert "dist/a.js" in found and "src/a.js" not in found and "src/builder/a.js" not in found
    with pytest.raises(AssertionError):
        assert "src/build/a.js" in found


NOTE = "# As requested, retry three times\n"
PLACES = ["build/steps.py", "shop/adapter/out/store.py", "shop/vendor/pay.py"]


@pytest.fixture
def repo(tmp_path):
    root = (tmp_path / "shop").resolve()
    write(root, {"app.py": "a = 1\n", "vendor/kit/LICENSE": "MIT\n", "vendor/kit/pay.py": "a = 1\n"})
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "first")
    git(root, "switch", "-qc", "side")
    return root


def test_a_pull_request_is_judged_by_all_that_people_wrote(repo):
    word = "Tul1ps" + "4417Rain"
    write(repo, {name: f'{NOTE}password = "{word}"\n' for name in [*PLACES, "vendor/kit/pay.py"]})
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "add pay")
    run = run_raw("pr", "ready", "--target-dir", str(repo))
    report = json.loads(run.stdout)
    assert sorted(problem["where"] for problem in report["problems"] if problem["kind"] == "secret") == [f"{name}:2" for name in PLACES]
    assert sorted({lead["path"] for lead in report["leftovers"]}) == PLACES and report["lines"] == {"code": 6, "generated": 3} and word not in run.stdout


def test_a_copy_of_code_in_such_a_folder_is_found(repo):
    lines = "".join(f"value_{number} = compute(value_{number - 1}, {number})\n" for number in range(1, 12))
    write(repo, {"build/steps.py": lines, "vendor/kit/pay.py": lines})
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "add steps")
    write(repo, {"shop/orders.py": lines})
    found = json.loads(run_raw("leftovers", "--target-dir", str(repo)).stdout)["findings"]
    assert [(lead["path"], lead["text"]) for lead in found] == [("build/steps.py", "lines 1-11 match shop/orders.py:1-11")]


def test_the_routes_in_such_a_folder_are_found(forge, repo):
    route = 'app = FastAPI()\n\n\n@app.get("/{}")\ndef show():\n    return 1\n'
    made = {"src/index.ts": "", "src/server.ts": 'const app = express();\napp.get("/typed", (q, r) => r.end());\n', "out/index.js": "", "out/server.js": 'const app = express();\napp.get("/typed", (q, r) => r.end());\n'}
    write(repo, {"build/server.py": route.format("built"), "shop/adapter/out/api.py": route.format("sent"), "shop/vendor/api.py": route.format("sellers"),
                 "shop/migrations/api.py": route.format("moves"), "vendor/kit/api.py": route.format("kit"), **made})
    report = forge.security_scan.scan(repo)[0]
    assert sorted((row["path"], row["file"]) for row in report["doors"]) == [
        ("/built", "build/server.py"), ("/moves", "shop/migrations/api.py"), ("/sellers", "shop/vendor/api.py"), ("/sent", "shop/adapter/out/api.py"), ("/typed", "src/server.ts")]
