"""Run the shop check or measure the same work. The demo uses its own local checkout."""
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from contextlib import closing


def workload():
    from app import open_orders

    with closing(sqlite3.connect(":memory:")) as database:
        database.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, paid INTEGER)")
        database.executemany("INSERT INTO orders VALUES (?, ?)", [(i, i % 2) for i in range(100)])
        queries = []
        database.set_trace_callback(queries.append)
        result = open_orders(database)
        return {"workload": "open-orders-100", "result": result, "queries": len(queries)}


def demo(shop, helper):
    # Neither a caller's index nor their Git hooks should affect the disposable repository.
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)

    def run(*argv, expected=0):
        result = subprocess.run(argv, cwd=shop, env=env, capture_output=True, text=True, timeout=60)
        if result.returncode != expected:
            raise RuntimeError(f"{argv} returned {result.returncode}: {result.stdout} {result.stderr}")
        return result.stdout

    def inspect(*args, expected=0):
        return json.loads(run(sys.executable, helper, *args, expected=expected))

    def lookup():
        return inspect("features", "lookup", "work queue")["journey"]

    here = Path(__file__).resolve().parent
    for name in ("driver.py", "app.py"):
        shutil.copyfile(here / name, shop / name)
    (shop / ".nicodeen").mkdir()
    shutil.copyfile(here / "features.json", shop / ".nicodeen/features.json")
    run("git", "init", "-q")
    run("git", "add", ".")
    run("git", "-c", "user.name=Example", "-c", "user.email=shop@example.invalid", "commit", "-qm", "baseline")

    folder = shop / "plan/sections"
    folder.mkdir(parents=True)
    section = "section-01-orders"
    (folder / "index.md").write_text(
        "<!-- PROJECT_CONFIG\nruntime: python\ntest_command: python driver.py open-orders\nEND_PROJECT_CONFIG -->\n"
        f"<!-- SECTION_MANIFEST\n{section}\nEND_MANIFEST -->\n", encoding="utf-8")
    command = [sys.executable, "-B", "driver.py", "open-orders"]
    case = {"id": "open-orders", "requirement": "REQ-001", "actor": "Shopkeeper",
            "starting_state": "100 orders with odd IDs already paid", "action": "List open orders",
            "expected": "Even IDs from 0 to 98, in ascending order", "check": "open-orders", "argv": command}
    (folder / f"{section}.md").write_text(
        "REQ-001 List unpaid orders.\n\n## Acceptance journeys\n\n```json\n" + json.dumps([case]) + "\n```\n",
        encoding="utf-8")

    inspect("features", "check")
    states = [lookup()["status"]]
    verify = ["implement-verify", "--planning-dir", "plan", "--section", section, "--journey", "open-orders",
              "--", *command]
    inspect(*verify)
    passed = lookup()
    if passed.get("observed") != "50 open orders, even IDs in ascending order":
        raise RuntimeError("The journey must report what the shop returned.")
    states.append(passed["status"])
    compare = ["performance", "--base", "HEAD", "--max-queries", "1", "--", sys.executable, "-B", "driver.py",
               "workload"]
    control = inspect(*compare)
    app = shop / "app.py"
    app.write_text(app.read_text(encoding="utf-8").replace("ORDER BY id", "ORDER BY id LIMIT 1"), encoding="utf-8")
    states.append(lookup()["status"])
    cheaper = inspect(*compare, expected=1)
    if cheaper["status"] != "mismatch":
        raise RuntimeError("The shortened result must invalidate the comparison.")
    if states != ["missing", "passed", "stale"]:
        raise RuntimeError(f"Unexpected journey history: {states}")
    inspect(*verify, expected=1)
    failed = lookup()
    if failed["status"] != "failed" or failed.get("cause") != "product":
        raise RuntimeError("The shorter list must fail the check and report a product discrepancy.")
    return {"journeys": states, "performance": control["status"], "shortened": cheaper["status"]}


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "demo":
        with tempfile.TemporaryDirectory(prefix="shop-") as directory:
            print(json.dumps(demo(Path(directory), Path(sys.argv[2]).resolve())))
    elif sys.argv[1:] == ["workload"]:
        print(json.dumps(workload()))
    elif sys.argv[1:] == ["open-orders"]:
        orders = workload()["result"]
        correct = orders == list(range(0, 100, 2))
        observation = {"journey": "open-orders", "observed": "50 open orders, even IDs in ascending order"}
        if not correct:
            observation.update(cause="product", observed=f"The {len(orders)} returned IDs differ from the expected list")
        print("NICODEEN_OBSERVATION " + json.dumps(observation))
        if not correct:
            raise SystemExit("Expected all 50 even order IDs in ascending order.")
    else:
        raise SystemExit("Use driver.py open-orders, workload or demo PATH_TO_HELPER.")
