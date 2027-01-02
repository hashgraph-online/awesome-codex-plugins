"""What a project uses of a package: imports and the names behind them, commands, settings, and what the list leaves out."""

import os
import sys

import pytest
from forge_test_helpers import SCRIPT
from package_fixtures import Desk, made, npm_lock
from runtime_support import load_runtime
from test_undo import git


@pytest.fixture(scope="module")
def forge():
    return load_runtime(SCRIPT)


@pytest.fixture
def desk(forge, tmp_path, monkeypatch, capsys):
    return Desk(forge, tmp_path, monkeypatch, capsys)


@pytest.fixture
def uses(forge, desk):
    """What the project on the desk uses of a package."""
    def search(ecosystem, name, commands=(), file=""):
        row = forge.package_rows.Wanted(ecosystem, name, "", ecosystem, file or {"npm": "package.json", "pypi": "pyproject.toml"}[ecosystem], "dependencies")
        return forge.package_uses.uses(desk.root, [([row], commands)])
    return search


def test_what_a_project_uses_of_an_npm_package(desk, uses):
    desk.write({
        "app/page.tsx": '// import { gone } from "helper"\nimport React, { useState as state, type FC } from "react";\nimport {\n  one,\n  two as three,\n} from "helper";\nimport "helper/style.css";\n'
                        'import { other } from "helpers";\nconst { four, five: six } = await import("helper/more");\nexport { seven } from "helper";\nReact.forwardRef(); text.React.nothing;\n',
        "lib/a.vue": '<script setup lang="ts">\nimport * as h from "helper"\nh.eight(); vi.mock("helper/more")\n</script>\n<template>helper</template>\n', "helper.config.mjs": "export default {}\n",
        "package.json": {"scripts": {"dev": "help-me --watch", "lint": "eslint ."}}, ".github/workflows/ci.yml": "jobs:\n  a:\n    steps:\n      - run: npx help-me check\n      # help-me too\n",
        ".eslintrc.json": {"extends": ["helper/rules"]}, "node_modules/helper/index.js": 'import "helper"'})
    found = uses("npm", "helper", ["help-me"])
    rows = {row["module"]: row for row in found["modules"]}
    assert found["files"] == 2 and rows["helper"]["names"] == {"eight": 1, "one": 1, "seven": 1, "two": 1} and rows["helper"]["for_example"] == ["app/page.tsx", "lib/a.vue"]
    assert rows["helper/more"]["names"] == {"five": 1, "four": 1} and rows["helper/more"]["files"] == 2 and "names" not in rows["helper/style.css"]
    assert found["commands"] == [".github/workflows/ci.yml:4: - run: npx help-me check", 'package.json: "dev": "help-me --watch"'] and found["settings"] == [".eslintrc.json", "helper.config.mjs"]
    assert uses("npm", "react")["modules"][0]["names"] == {"FC": 1, "default": 1, "forwardRef": 1, "useState": 1}


def test_what_a_project_uses_of_a_python_package(desk, uses):
    desk.write({"app/a.py": "import yaml\nimport requests as r\nfrom requests.adapters import HTTPAdapter\nimport requests.exceptions\n\ndef f():\n    r.get('x').json()\n    raise requests.exceptions.HTTPError\n"
                            "    return yaml.safe_load('')\n", "app/broken.py": "import requests\nprint 'x'\n", "pyproject.toml": "[tool.requests]\nx = 1\n[tool.pyyaml-env]\ny = 1\n"})
    found = uses("pypi", "requests")
    assert {row["module"]: row.get("names") for row in found["modules"]} == {"requests": {"get": 1}, "requests.adapters": {"HTTPAdapter": 1}, "requests.exceptions": {"HTTPError": 1}}
    assert found["gaps"][1:] == ["1 file could not be read"] and "calls on what the package made are not listed" in found["gaps"][0] and found["settings"] == ["pyproject.toml [tool.requests]"]
    assert uses("pypi", "pyyaml")["modules"][0]["names"] == {"safe_load": 1} and not uses("pypi", "pyyaml").get("settings")
    assert "may be another one than the package's" in uses("pypi", "helper")["gaps"][-1]


@pytest.mark.skipif(sys.platform == "win32" or os.geteuid() == 0, reason="needs POSIX permissions that bind the caller")
@pytest.mark.parametrize("tracked", [True, False])
def test_a_closed_folder_costs_no_plan(desk, tracked):
    """Such as that of a database in a container."""
    manifest = {"name": "shop", "dependencies": {"helper": "^1.0.0"}}
    desk.write({"package.json": manifest, "package-lock.json": npm_lock(manifest, {"helper": "1.0.3"}), "app.js": 'import { one } from "helper"\n', "pgdata/base": ""})
    if tracked:
        git(desk.root, "init", "-q")
        git(desk.root, "add", "app.js", "package.json", "package-lock.json")
    (desk.root / "pgdata").chmod(0)
    try:
        report = desk("upgrade", "helper", answers=made())
    finally:
        (desk.root / "pgdata").chmod(0o700)
    assert len(report["steps"]) == 1 and report["uses"]["files"] == tracked
    assert "pgdata" in report["uses"]["gaps"][0] and report["uses"]["gaps"][0].endswith(", so only what Git tracks was searched" if tracked else ", so nothing was searched")


def test_what_a_dynamic_import_takes(desk, uses):
    desk.write({"app/a.tsx": 'const LineChart = dynamic(() => import("helper").then((mod) => mod.LineChart));\nconst Pie = lazy(() => import("helper/pie").then(({ Pie }) => ({ default: Pie })));\n'})
    rows = {row["module"]: row for row in uses("npm", "helper")["modules"]}
    assert rows["helper"]["names"] == {"LineChart": 1} and rows["helper/pie"]["files"] == 1


def test_a_command_of_a_package_is_not_every_word_like_it(desk, uses):
    """`node server.js` runs no package called server, and a scoped package is no command by its last part."""
    desk.write({"package.json": {"scripts": {"start": "node server.js", "ci": "helper-cli run", "cli": "npx @acme/cli build", "dev": "cli --watch"}}})
    assert "commands" not in uses("npm", "server") and uses("npm", "@acme/cli")["commands"] == ['package.json: "cli": "npx @acme/cli build"']
    assert uses("npm", "@acme/cli", ["cli"])["commands"] == ['package.json: "cli": "npx @acme/cli build"', 'package.json: "dev": "cli --watch"']


def test_a_stylesheet_and_settings_name_a_package_too(desk, uses):
    desk.write({"app/globals.css": '@import "tailwindcss";\n@plugin "@tailwindcss/typography";\n', "app/other.scss": '@use "tailwindcss-not/x";\n',
                "shop/settings.py": 'INSTALLED_APPS = ["django.contrib.admin", "rest_framework"]\nMIDDLEWARE = ["corsheaders.middleware.CorsMiddleware"]\n', "shop/urls.py": "x = 'rest_framework.urls'\n",
                "shop/text.py": 'TITLE = "rest_framework"\n'})
    assert uses("npm", "tailwindcss")["modules"][0]["for_example"] == ["app/globals.css"] and uses("npm", "@tailwindcss/typography")["files"] == 1
    found = uses("pypi", "djangorestframework")
    assert [(row["module"], row["names"], row["for_example"]) for row in found["modules"]] == [("rest_framework", {"urls": 1}, ["shop/settings.py", "shop/urls.py"])]
    assert [(row["module"], row["names"]) for row in uses("pypi", "django-cors-headers")["modules"]] == [("corsheaders.middleware", {"CorsMiddleware": 1})]


def test_what_the_list_of_uses_leaves_out_is_said(desk, uses):
    desk.write({"a.ts": 'import { Client } from "helper";\nconst client = new Client();\nclient.query();\n'})
    assert "calls on what the package made are not listed" in uses("npm", "helper")["gaps"][0]
    desk.write({"a.ts": ""})
    assert not any("calls on what" in gap for gap in uses("npm", "helper").get("gaps", []))


@pytest.mark.parametrize("inside", ["lib/python3.12/site-packages", "Lib/site-packages"])
def test_the_environment_says_how_a_python_package_is_imported(desk, uses, inside):
    desk.write({f"api/.venv/{inside}/Some_Helper-1.0.dist-info/RECORD": "helpme/__init__.py,sha256=x,1\nhelpme/sub/__init__.py,,\n_fast.cpython-312-darwin.so,,\nSome_Helper-1.0.dist-info/METADATA,,\n"
                                                                        "tests/__init__.py,,\n../../../bin/helpme,,\n", "api/app/a.py": "import _fast\nfrom helpme.sub import one\n"})
    found = uses("pypi", "some-helper", file="api/app/pyproject.toml")
    assert {row["module"]: row.get("names") for row in found["modules"]} == {"_fast": None, "helpme.sub": {"one": 1}}
