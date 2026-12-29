"""A name that only a private registry knows stays on this computer wherever the project names that registry, and one that is no secret can be asked for."""

import json

import pytest
from forge_test_helpers import SCRIPT
from package_fixtures import KEPT, Desk, made_for_python
from runtime_support import load_runtime
from test_package_sources import (
    INDEX,
    POETRY_LOCK,
    PRIVATE,
    PUBLIC_LINE,
    WORD,
    asking_of,
    lock,
)
from test_undo import git

PNPM = "lockfileVersion: '9.0'\npackages:\n  '@acme/ui@1.0.0': {}\n  gadget@1.0.0: {}\n"
OF_NPM, OF_PIP = {"package.json": '{"dependencies": {"gadget": "1"}}'}, {"requirements.txt": "gadget\nrequests\n"}


@pytest.fixture(scope="module")
def forge():
    return load_runtime(SCRIPT)


@pytest.fixture
def judge(forge, tmp_path):
    return asking_of(forge, tmp_path)


@pytest.mark.parametrize("files,name", [
    ({**OF_PIP, "docker/pip.conf": f"[global]\nindex-url = {INDEX}\n"}, "pypi:gadget"), ({**OF_PIP, "ci/uv.toml": f'index-url = "{INDEX}"\n'}, "pypi:gadget"),
    ({**OF_NPM, "pnpm-lock.yaml": PNPM, "docker/.npmrc": f"@acme:registry={PRIVATE}\n"}, "@acme/ui")])
def test_a_settings_file_in_a_folder_without_a_manifest(judge, files, name):
    """Such as one that an image copies to where its install runs."""
    assert judge(files, name) == {name: "private"}


@pytest.mark.parametrize("folder", ["examples/docker", "tests/data", "fixtures"])
def test_a_settings_file_of_an_example_without_a_manifest(judge, folder):
    assert judge({**OF_PIP, f"{folder}/pip.conf": f"[global]\nindex-url = {INDEX}\n"}, "pypi:gadget") == {"pypi:gadget": "public"}


@pytest.mark.parametrize("address,word", [
    ("https://npm.acme.dev\\@registry.npmjs.org/", "private"), ("https://registry.npmjs.org\\@npm.acme.dev/", "private"),
    ("https://bot:${NOT_SET_ANYWHERE}@registry.npmjs.org/", "public"), ("https://bot:${NOT_SET_ANYWHERE}@npm.acme.dev/", "private")])
def test_where_the_host_of_an_address_begins_and_ends(judge, address, word):
    """npm ends it at a backslash, where Python takes what stands before that for a user's name. A password that this shell lacks changes no host."""
    assert judge({"package.json": "{}", ".npmrc": f"registry={address}\n"}, "gadget") == {"gadget": word}


def repository(root):
    git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "-c", "user.name=a", "-c", "user.email=a@example.com", "commit", "-qm", "one")


@pytest.mark.parametrize("files,name", [
    ({"libs/billing/pyproject.toml": '[project]\nname = "acme-billing"\n', "services/api/requirements.txt": "acme-billing\ngadget\n"}, "pypi:acme-billing"),
    ({"libs/billing/setup.py": 'NAME = "acme-billing"\nsetup(name=NAME)\n', "services/api/requirements.txt": "acme-billing\ngadget\n"}, "pypi:acme-billing"),
    ({"libs/ui/package.json": '{"name": "@acme/ui"}', "services/api/package.json": '{"dependencies": {"@acme/ui": "1", "gadget": "1"}}', "services/api/pnpm-lock.yaml": PNPM}, "npm:@acme/ui")])
def test_what_the_rest_of_the_repository_calls_its_own(judge, files, name):
    """Somebody may stand in a part that has a lockfile of its own."""
    other = f"{name.partition(':')[0]}:gadget"
    judge(files, name)
    repository(judge.root)
    assert judge({}, name, other, folder="services/api") == {name: "private", other: "public"}
    assert judge({}, name, other) == {name: "private", other: "public"}


def test_no_registry_is_asked_for_what_the_rest_of_the_repository_calls_its_own(forge, tmp_path, monkeypatch, capsys):
    desk = Desk(forge, tmp_path, monkeypatch, capsys)
    desk.write({"libs/billing/pyproject.toml": '[project]\nname = "acme-billing"\n', "services/api/requirements.txt": "acme-billing==1.0.0\nhelper==1.0.3\n"})
    repository(desk.root)
    report = desk("outdated", folder="services/api", answers=made_for_python("helper", KEPT))
    assert "acme-billing" not in str(desk.sent) and "helper" in str(desk.sent) and "libs/billing/pyproject.toml" in str(report)


def test_the_name_in_a_setup_script(forge, tmp_path, monkeypatch, capsys):
    """One that stands in a constant is read without running anything, and one that only the code knows is told of."""
    desk = Desk(forge, tmp_path, monkeypatch, capsys)
    code = "from setuptools import setup\nabout = {}\nexec(open('about.py').read(), about)\nsetup(name=about['__title__'])\n"
    desk.write({"requirements.txt": "helper==1.0.3\n", "libs/billing/setup.py": code})
    report = desk("outdated", answers=made_for_python("helper", KEPT))
    assert any("libs/billing/setup.py calls its own package is known only once its code runs" in gap for gap in report["gaps"])


SECRET, TORCH = "${{ secrets.%s }}", "https://download.pytorch.org/whl/cpu"
LINES = {
    "pypi": {
        "docker/Dockerfile": [f"FROM python:3.12\nENV PIP_EXTRA_INDEX_URL={INDEX}\n", f"RUN pip install --extra-index-url {INDEX} -r requirements.txt\n", f"RUN pip install -i {INDEX} gadget\n",
                              f"RUN pip -q install \\\n    'gadget>=1' \\\n    # Our own.\n    -i {INDEX}\n",
                              'RUN ["pip", "install", "--index-url", "' + INDEX + '", "gadget"]\n', f'RUN ["pip", "install", "-i", "{INDEX}", "gadget"]\n', f"RUN pip --no-cache-dir --timeout 60 install -i {INDEX} gadget\n",
                              f"RUN pip install gadget -i \\\n    {INDEX}\n", f'RUN "$VENV/bin/pip" install -i {INDEX} gadget\n', "ARG PIP_INDEX_URL\nENV PIP_INDEX_URL=$PIP_INDEX_URL\n", "ARG PIP_EXTRA_INDEX_URL\nRUN pip install -r requirements.txt\n",
                              "ENV UV_DEFAULT_INDEX=${NEXUS}/simple\n", "RUN --mount=type=secret,id=pip,env=PIP_EXTRA_INDEX_URL pip install -r requirements.txt\n"],
        "compose.yaml": [f"services:\n  api:\n    environment:\n      - PIP_INDEX_URL={INDEX}\n"], "deploy.yaml": [f"env:\n- name: PIP_INDEX_URL\n  value: {INDEX}\n"],
        ".github/dependabot.yml": [f"registries:\n  acme:\n    type: python-index\n    url: {INDEX}\n"], "azure-pipelines.yml": ["steps:\n- task: PipAuthenticate@1\n  inputs:\n    artifactFeeds: acme\n"],
        "bin/setup": [f"#!/bin/sh\npdm config pypi.url {INDEX}\n", f"pdm config pypi.acme.url {INDEX}\n", "jf pipc --repo-resolve=pypi\n", "jf poetry install\n", "gcloud artifacts print-settings python --repository=own\n",
                      "aws codeartifact login --tool pip --domain acme --repository internal\n", f"OPTIONS=(\n  --default-index {INDEX}\n)\n",
                      f"sed 's/ # x//' a && pip install --index-url {INDEX} gadget\n", "pip install -i $OWN_PIP gadget\n"],
        ".env": [f"PIP_EXTRA_INDEX_URL={INDEX}\n", f'PIP_EXTRA_INDEX_URL="{TORCH} {INDEX}"\n', f'UV_INDEX="torch={TORCH} own={INDEX}"\n'], "setup.ps1": [f"pip install gadget `\n  -i {INDEX}\n"],
        "docker/pip.conf.template": [f"[global]\nindex-url = {INDEX}\n"], "noxfile.py": ['def tests(session):\n    session.install("--extra-index-url", os.environ["NEXUS"], "gadget")\n'],
        "tools/install.py": [f'run(["pip", "install", "--index-url", "{INDEX}", "gadget"])\n'],
        ".github/workflows/ci.yml": [f"env:\n  PIP_INDEX_URL: {INDEX}\n", f"- run: >-\n    pip install gadget\n    -i {INDEX}\n", f"- run: pip install gadget -i\n    {INDEX}\n", f'env:\n  UV_DEFAULT_INDEX: "acme={INDEX}"\n', f"env:\n  PIP_INDEX_URL: {SECRET % 'INDEX'}\n",
                                     f"env:\n  PIP_INDEX_URL: https://{SECRET % 'USER'}:{SECRET % 'PASS'}@pypi.acme.dev/simple\n", f"env:\n  PIP_INDEX_URL: https://{SECRET % 'HOST'}/simple\n"],
        "Makefile": [f"PYPI = {INDEX}\ninstall:\n\tpip install --index-url $(PYPI) gadget\n", f"install:\n\t$(PIP) install -i {INDEX} gadget\n", "install:\n\tpip install --index-url $(NEXUS)/simple gadget\n"], "tox.ini": [f"[testenv]\nsetenv =\n  PIP_INDEX_URL = {INDEX}\n"],
        ".gitlab-ci.yml": ["build:\n  script: pip install --index-url ${CI_API_V4_URL}/groups/12/-/packages/pypi/simple gadget\n"],
        ".pip-tools.toml": [f'[tool.pip-tools]\nextra-index-url = ["{INDEX}"]\n', f'[tool.pip-tools]\nextra-index-url = ["{TORCH}", "{INDEX}"]\n', f'[tool.pip-tools]\nextra-index-url = [\n  "{TORCH}",\n  "{INDEX}",\n]\n'], "pyproject.toml": [f'[tool.pip-tools]\nindex-url = "{INDEX}"\n', f'[tool.pixi.pypi-options]\nextra-index-urls = ["{INDEX}"]\n'],
        ".pre-commit-config.yaml": [f"repos:\n- repo: x\n  hooks:\n  - id: pip-compile\n    args: [--index-url={INDEX}, requirements.in]\n"], "deploy.sh": [f"poetry source add --priority=primary acme {INDEX}\n", f"poetry source add --priority supplemental acme {INDEX}\n"]},
    "npm": {
        ".github/workflows/ci.yml": [f"    with:\n      registry-url: '{PRIVATE}'\n", f"env:\n  NPM_CONFIG_REGISTRY: {PRIVATE}\n", f"env:\n  npm_config_registry: {SECRET % 'REGISTRY'}\n"],
        ".github/dependabot.yml": [f"registries:\n  acme:\n    type: npm-registry\n    url: {PRIVATE}\n"], "renovate.json": ['{"npmrc": "registry=' + PRIVATE + '"}'],
        "azure-pipelines.yml": ["steps:\n- task: Npm@1\n  inputs:\n    customRegistry: 'useFeed'\n    customFeed: own\n"], "docker/npmrc": [f"registry={PRIVATE}\n"], ".npmrc.docker": ["registry=${NEXUS}/npm/\n"], "ci/setup.sh": ["aws codeartifact login --tool npm --domain acme --repository internal\n", "jf npm-config --repo-resolve=npm\n", "jf npm ci\n", "gcloud artifacts print-settings npm\n",
                                                                                                   f"npm set registry {PRIVATE}\n", f"npm config set -g registry {PRIVATE}\n",
                                                                                                   f"npm config --location global set registry={PRIVATE}\n", f"OPTIONS=(\n  --registry {PRIVATE}\n)\n",
                                                                                                   "npm config set registry $OWN_NPM --global\n"],
        "Dockerfile": [f"RUN npm config set registry {PRIVATE}\n", f"RUN npm config set registry \\\n    {PRIVATE}\n", f"RUN npm config set \\\n    registry {PRIVATE}\n",
                       f'RUN ["npm", "config", "set", "registry", "{PRIVATE}"]\n', f"RUN echo registry={PRIVATE} > .npmrc\n", f"RUN npm ci --registry={PRIVATE}\n", f'RUN yarn config set npmRegistryServer "{PRIVATE}"\n'],
        "package.json": ['{"scripts": {"setup": "npm install --registry ' + PRIVATE + '"}}', '{"scripts": {"setup": "npm config set registry \\"' + PRIVATE + '\\""}}']}}


@pytest.mark.parametrize("ecosystem,file,text", [(ecosystem, file, text) for ecosystem, files in LINES.items() for file, texts in files.items() for text in texts])
@pytest.mark.parametrize("known", [True, False], ids=["with Git", "without Git"])
def test_a_registry_that_only_a_command_an_image_or_a_workflow_names(judge, ecosystem, file, text, known):
    """Nobody can tell whether the install of this project goes by it, so only what is no secret is asked for, or what the user calls public."""
    names = {"npm": ("npm:react", "npm:gadget", "pypi:gadget"), "pypi": ("pypi:requests", "pypi:gadget", "npm:gadget")}[ecosystem]
    files = {**(OF_NPM if ecosystem == "npm" else OF_PIP), file: text}
    judge(files, *names)
    if known:
        repository(judge.root)
    assert list(judge({}, *names).values()) == ["public", "unsure", "public"]
    assert judge({}, names[1], public=True) == {names[1]: "public"}
    reason = judge.why({}, names[1])
    assert file in reason and WORD not in reason and ("acme.dev may supply it" in reason or "a registry whose address cannot be read may supply it" in reason)


@pytest.mark.parametrize("ecosystem,file,text", [
    ("pypi", "Dockerfile", "ENV PIP_INDEX_URL=https://pypi.org/simple\n"), ("pypi", "Dockerfile", "RUN pip install --extra-index-url https://download.pytorch.org/whl/cu121 torch\n"),
    ("pypi", "Dockerfile", "RUN pip install --extra-index-url https://pypi.anaconda.org/scientific-python-nightly-wheels/simple numpy\n"),
    ("pypi", "ci.sh", "pip install --no-index --find-links=dist gadget\n"), ("pypi", "ci.sh", "pip install --no-index -f dist gadget; docker build -f $FILE . -i $IMAGE\n"),
    ("npm", "ci.sh", "npm config set fund false && npm set registry https://registry.npmjs.org\n"), ("pypi", "Dockerfile", f"# ENV PIP_INDEX_URL={INDEX}\n"), ("pypi", "tests/Dockerfile", f"ENV PIP_INDEX_URL={INDEX}\n"),
    ("pypi", "Dockerfile", "ARG INDEX=https://pypi.org/simple\nENV PIP_INDEX_URL=${INDEX}\n"), ("pypi", "README.md", f"pip install --index-url {INDEX} gadget\n"), ("pypi", "deploy.yml", "index: 0\nindex_url: search\n"),
    ("npm", "Dockerfile", f"ENV REGISTRY={PRIVATE}\n"), ("npm", ".cargo/config.toml", '[source.acme]\nregistry = "https://cargo.acme.dev/index"\n'), ("npm", "deploy.yml", "with:\n  registry: https://ghcr.io\n"), ("npm", "release.yml", "with:\n  registry-url: https://registry.npmjs.org\n"),
    ("npm", "test.sh", 'LOCAL="http://localhost:4873"\npnpm_config_registry="$LOCAL" pnpm install\nnpm_config_registry=http://127.0.0.1:4873 npm ci\n'), ("npm", "docs.yml", "run: npm ci --registry https://npm.example.com\n"),
    ("npm", "package.json", '{"publishConfig": {"registry": "' + PRIVATE + '"}}'), ("npm", "Makefile", "registry = $(ACCOUNT).dkr.ecr.us-east-1.amazonaws.com\n"), ("npm", "src/run.ts", "const at = process.env.npm_config_registry;\n"),
    ("pypi", ".env", f"PIP_INDEX_URL=https://pypi.org/simple\nAPI_URL={INDEX}\n"), ("npm", "ci.sh", f"npm_config_registry=https://registry.npmjs.org API_URL={PRIVATE} npm ci\n"),
    ("npm", "yarn.lock", f'# yarn lockfile v1\n"@acme:registry {PRIVATE}"\n'), ("pypi", "weather.yaml", "uv_index: 5\n"), ("pypi", "Dockerfile", "RUN poetry source add --priority=supplemental PyPI && poetry install\n"),
    ("pypi", "ci.sh", "aws codeartifact login --tool npm --domain acme --repository internal\n"), ("npm", "ci.sh", "aws codeartifact login --tool twine --domain acme --repository internal\n"),
    ("pypi", "tasks.py", "NAMES = ['PIP_INDEX_URL', 'UV_DEFAULT_INDEX']\n"), ("pypi", ".github/workflows/ci.yml", "env:\n  UV_INDEX_STRATEGY: unsafe-best-match\n  PIP_NO_INDEX: 1\n")])
def test_a_line_that_names_no_other_supplier(judge, ecosystem, file, text):
    judge({**(OF_NPM if ecosystem == "npm" else OF_PIP), file: text}, "gadget")
    repository(judge.root)
    assert judge({}, f"{ecosystem}:gadget") == {f"{ecosystem}:gadget": "public"}


def test_an_environment_file_that_git_ignores(judge):
    """A password stands in it, so nobody commits it, and the same address supplies this very computer."""
    judge({**OF_PIP, "api/requirements.txt": "gadget\n", ".gitignore": ".env\n", "api/.env": f"PIP_EXTRA_INDEX_URL={INDEX.replace('//', '//bot:{WORD}@')}\n"}, "gadget")
    repository(judge.root)
    assert judge({}, "pypi:gadget", "pypi:requests") == {"pypi:gadget": "unsure", "pypi:requests": "public"}
    assert judge.why({}, "pypi:gadget") == "pypi.acme.dev may supply it (api/.env)"


@pytest.mark.parametrize("line", ["npm set @acme:registry URL", "npm config set -g @acme:registry URL", "npm config set @acme:registry=$NEXUS/npm/",
                                  'echo "@acme:registry=${CI_API_V4_URL}/groups/7/-/packages/npm/" >> .npmrc'])
def test_a_command_that_names_a_registry_for_one_scope(judge, line):
    judge({**OF_NPM, ".gitlab-ci.yml": f"build:\n  script:\n    - {line.replace('URL', PRIVATE, 1) if line.endswith('URL') else line}\n"}, "gadget")
    repository(judge.root)
    assert judge({}, "@acme/ui", "@other/ui", "gadget") == {"@acme/ui": "unsure", "@other/ui": "public", "gadget": "public"}


def test_a_registry_named_for_one_scope(judge):
    judge({**OF_NPM, "ci.sh": f'echo "@acme:registry={PRIVATE}" >> .npmrc\n', "release.yml": "with:\n  registry-url: https://npm.pkg.github.com\n"}, "gadget")
    repository(judge.root)
    assert judge({}, "@acme/ui", "@other/ui", "gadget") == {"@acme/ui": "unsure", "@other/ui": "unsure", "gadget": "public"}
    assert judge({"release.yml": ""}, "@acme/ui", "@other/ui", "gadget") == {"@acme/ui": "unsure", "@other/ui": "public", "gadget": "public"}


def test_a_public_line_of_the_project_answers_for_a_registry_that_a_workflow_names(judge):
    """An install on a developer's computer goes by that line, so all names are there."""
    files = {**OF_NPM, "package-lock.json": '{"packages": {}}', "ci.yml": f"env:\n  npm_config_registry: {PRIVATE}\n"}
    assert judge(files, "gadget") == {"gadget": "unsure"}
    assert judge({".npmrc": PUBLIC_LINE}, "gadget") == {"gadget": "public"}


def test_a_public_supplier_in_a_lockfile_outweighs_what_a_command_names(judge):
    files = {**OF_NPM, "package-lock.json": lock(gadget="registry.npmjs.org"), "Dockerfile": f"RUN npm config set registry {PRIVATE}\n"}
    assert judge(files, "gadget", "other") == {"gadget": "public", "other": "unsure"}


def test_a_public_line_says_nothing_about_a_scope(judge):
    files = {**OF_NPM, ".npmrc": PUBLIC_LINE, "package-lock.json": '{"packages": {}}', "ci.sh": f'echo "@acme:registry={PRIVATE}" >> .npmrc\n'}
    assert judge(files, "@acme/ui", "gadget") == {"@acme/ui": "unsure", "gadget": "public"}


def test_every_index_in_the_header_of_a_compiled_list_counts(judge):
    header = f"#\n# This file is autogenerated by pip-compile with Python 3.12\n#\n#    pip-compile --index-url=https://pypi.org/simple --extra-index-url={INDEX} --no-emit-index-url requirements.in\n#\n"
    assert judge({"requirements.txt": f"{header}gadget==1.0\n"}, "pypi:gadget", "pypi:requests") == {"pypi:gadget": "unsure", "pypi:requests": "public"}


@pytest.mark.parametrize("hosts", [("npm.acme.dev", "registry.npmjs.org"), ("registry.npmjs.org", "npm.acme.dev")])
def test_a_name_that_one_of_two_lockfiles_has_in_public(judge, hosts):
    """A colleague behind the company's mirror wrote the other one."""
    files = {f"{folder}/package-lock.json": lock(gadget=host) for folder, host in zip("ab", hosts, strict=True)}
    assert judge(files, "gadget") == {"gadget": "public"}


def test_the_projects_own_name_that_the_user_calls_public(judge):
    """JupyterLab: its examples take the published copies of its own packages, in a lockfile that names no registry."""
    berry = '__metadata:\n  version: 8\n\n"gadget@npm:3.0.0":\n  version: 3.0.0\n  resolution: "gadget@npm:3.0.0"\n'
    files = {"package.json": '{"name": "gadget"}', "bench/package.json": '{"dependencies": {"gadget": "3.0.0"}}', "bench/yarn.lock": berry}
    assert judge(files, "gadget") == {"gadget": "private"} and judge({}, "gadget", public=True) == {"gadget": "public"}
    assert judge({"bench/yarn.lock": ""}, "gadget", public=True) == {"gadget": "private"}


@pytest.mark.parametrize("files", [
    {"hatch.toml": f'[envs.default.env-vars]\nPIP_INDEX_URL = "{INDEX}"\n'}, {"pyproject.toml": f'[[tool.rye.sources]]\nname = "default"\nurl = "{INDEX}"\n'},
    {"requirements.txt": f"#\n# This file is autogenerated by pip-compile with Python 3.12\n#\n#    pip-compile --index-url={INDEX} --no-emit-index-url requirements.in\n#\ngadget==1.0\n"}])
def test_an_index_in_the_settings_of_another_tool(judge, files):
    assert judge(files, "pypi:gadget", "react") == {"pypi:gadget": "private", "react": "public"}


def test_an_extra_index_in_the_settings_of_another_tool(judge):
    assert judge({"pyproject.toml": f'[[tool.rye.sources]]\nname = "acme"\nurl = "{INDEX}"\n'}, "pypi:gadget", "pypi:requests") == {"pypi:gadget": "unsure", "pypi:requests": "public"}


def test_a_well_known_package_that_a_mirror_supplied_to_one_colleague(judge):
    """The names in a lockfile from two registries are kept apart because they may be private. A well-known one is no secret."""
    files = {"package-lock.json": lock(lodash="npm.acme.dev", tool="npm.acme.dev", react="registry.npmjs.org")}
    assert judge(files, "lodash", "tool") == {"lodash": "private", "tool": "private"}
    assert judge({}, "lodash", "tool", public=True) == {"lodash": "public", "tool": "private"}


RARE = POETRY_LOCK + '[[package]]\nname = "rare-one"\nversion = "1.0"\n'


@pytest.mark.parametrize("files,env,word", [
    ({"pyproject.toml": f'[[tool.poetry.source]]\nname = "acme"\nurl = "{INDEX}"\npriority = "explicit"\n'}, {}, "public"),
    ({"pyproject.toml": f'[[tool.poetry.source]]\nname = "acme"\nurl = "{INDEX}"\npriority = "supplemental"\n'}, {}, "public"),
    ({"~/.config/pip/pip.conf": f"[global]\nindex-url = {INDEX}\n"}, {}, "public"), ({}, {"POETRY_PYPI_MIRROR_URL": INDEX}, "private"), ({"poetry.toml": f'[plugins.pypi_mirror]\nurl = "{INDEX}"\n'}, {}, "private")])
def test_what_poetry_locks_without_a_source_is_from_pypi(judge, files, env, word):
    assert judge({"poetry.lock": RARE, **files}, "pypi:rare-one", "pypi:acme-core", env=env) == {"pypi:rare-one": word, "pypi:acme-core": "private"}


@pytest.mark.parametrize("sources,word", [([("pypi", "https://pypi.org/simple"), ("acme", INDEX)], "public"), ([("acme", INDEX), ("pypi", "https://pypi.org/simple")], "private")])
def test_what_pipenv_locks_without_an_index_is_from_the_first_source(judge, sources, word):
    listed = [{"name": name, "url": url} for name, url in sources]
    files = {"Pipfile": "".join(f'[[source]]\nname = "{name}"\nurl = "{url}"\n' for name, url in sources),
             "Pipfile.lock": json.dumps({"_meta": {"sources": listed}, "default": {"rare-one": {"version": "==1.0"}, "acme-core": {"version": "==1.0", "index": "acme"}}})}
    assert judge(files, "pypi:rare-one", "pypi:acme-core") == {"pypi:rare-one": word, "pypi:acme-core": "private"}


def test_a_requirements_file_from_above_the_part_that_somebody_stands_in(judge):
    files = {"services/api/requirements.txt": "-r ../common.txt\n-c ../../constraints.txt\ngadget\n", "services/common.txt": "requests\n", "constraints.txt": "requests<3\n"}
    judge(files, "pypi:gadget")
    repository(judge.root)
    assert judge({}, "pypi:gadget", "pypi:requests", folder="services/api") == {"pypi:gadget": "public", "pypi:requests": "public"}
    assert judge({"services/common.txt": f"--index-url {INDEX}\nrequests\n"}, "pypi:gadget", folder="services/api") == {"pypi:gadget": "private"}
    assert judge({"services/api/requirements.txt": "-r ../../../common.txt\n"}, "pypi:requests", folder="services/api") == {"pypi:requests": "private"}


def test_a_list_of_versions_from_an_address(judge):
    """Airflow tells people to take its list like this. It may name an index too, so a name that is no secret alone is asked for."""
    files = {"requirements.txt": '--constraint "https://raw.githubusercontent.com/apache/airflow/constraints-2.10.3/constraints-3.11.txt"\npandas\nacme-billing\n'}
    assert judge(files, "pypi:pandas", "pypi:acme-billing") == {"pypi:pandas": "public", "pypi:acme-billing": "unsure"}
    assert judge.why({}, "pypi:acme-billing") == "a registry whose address cannot be read may supply it (requirements.txt)"


def test_a_package_that_uses_an_older_copy_of_itself(judge):
    """A benchmark, or a formatter that formats its own code. What a public registry supplied is no secret of this project's."""
    files = {"package.json": '{"name": "gadget"}', "bench/package.json": '{"dependencies": {"gadget": "^3"}}', "bench/package-lock.json": lock(gadget="registry.npmjs.org")}
    assert judge({name: text for name, text in files.items() if "lock" not in name}, "gadget") == {"gadget": "private"}
    assert judge(files, "gadget") == {"gadget": "public"}
    assert judge({"package.json": '{"name": "prettier"}', "yarn.lock": '__metadata:\n  version: 8\n\n"prettier@npm:3.0.0":\n  version: 3.0.0\n  resolution: "prettier@npm:3.0.0"\n'}, "prettier") == {"prettier": "public"}


def test_the_settings_of_rush(judge):
    """Rush runs its installs in a folder of its own, by the settings that it keeps beside the lockfile."""
    held = PNPM.replace("packages:", "importers:\n  ../../apps/web:\n    dependencies:\n      gadget:\n        specifier: '1'\n        version: 1.0.0\npackages:")
    files = {"rush.json": "{}", "common/config/rush/pnpm-lock.yaml": held, "common/config/rush/.npmrc": PUBLIC_LINE, "~/.npmrc": f"registry={PRIVATE}\n",
             "apps/web/package.json": '{"dependencies": {"gadget": "1"}}'}
    assert judge(files, "gadget") == {"gadget": "public"}
