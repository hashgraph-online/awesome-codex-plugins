"""What an install command gets from other files than its own: a variable that one sets for it, the words that it is called with, and a list that it reads."""

import json
import re

import pytest
from forge_test_helpers import SCRIPT
from package_fixtures import Desk, said, step_of
from runtime_support import load_runtime
from test_package_followed import SHOP


@pytest.fixture(scope="module")
def forge():
    return load_runtime(SCRIPT)


@pytest.fixture
def step(forge, tmp_path, monkeypatch, capsys):
    return step_of(Desk(forge, tmp_path, monkeypatch, capsys))


IMAGE = "FROM python:3.13\nARG TOOLS\nRUN pip install $TOOLS\n"
SCRIPTED = "set -e\npip install $TOOLS\n"
CI, ACTION, SHARED = ".github/workflows/ci.yml", ".github/actions/setup/action.yml", ".github/workflows/build.yml"
CALLED = "on:\n  workflow_call:\n    inputs:\n      tools:\n        default: ruff\njobs:\n  a:\n    steps:\n    - run: pip install ${{ inputs.tools }}\n"
PASSED = {  # The files that stay, the one that changes with a gap for the news, the place in it, with the name of a value that surely gets there, and the command that installs by it.
    "a build argument of compose": ({"Dockerfile": IMAGE}, "compose.yml", "services:\n  app:\n    build:\n      context: .\n      args:\n        TOOLS: ruff%s\n", "compose.yml:6", "Dockerfile:3"),
    "a build argument in a list": ({"api/Dockerfile": IMAGE}, "docker-compose.yml", "services:\n  app:\n    build:\n      context: ./api\n      args:\n      - TOOLS=ruff%s\n",
                                   "docker-compose.yml:6", "api/Dockerfile:3"),
    "build arguments that an alias stands for": ({"Dockerfile": IMAGE}, "compose.yml", "x-args: &common\n  TOOLS: ruff%s\nservices:\n  app:\n    build:\n      context: .\n      args:\n        <<: *common\n        PORT: 80\n",
                                                 "compose.yml:2", "Dockerfile:3"),
    "a build argument that compose takes from around": ({"Dockerfile": IMAGE, "compose.yml": "services:\n  app:\n    build:\n      context: .\n      args:\n        TOOLS:\n        PORT: 80\n"}, ".env", "TOOLS=ruff%s\n", ".env:1", "Dockerfile:3"),
    "the environment of a container": ({"Dockerfile": "FROM python:3.13\nCOPY start.sh /\nENTRYPOINT [\"/start.sh\"]\n", "start.sh": SCRIPTED}, "compose.yml", "services:\n  app:\n    build: .\n    environment:\n      TOOLS: ruff%s\n",
                                       "compose.yml:5", "start.sh:2"),
    "a build argument in a script": ({"docker/app.Dockerfile": IMAGE}, "ci/build.sh", 'set -e\ndocker build -f docker/app.Dockerfile \\\n  --build-arg TOOLS="ruff%s" .\n',
                                     "ci/build.sh:3", "docker/app.Dockerfile:3"),
    "a build argument of a workflow": ({"Dockerfile": IMAGE}, CI, "steps:\n- uses: docker/build-push-action@v6\n  with:\n    context: .\n    build-args: |\n      TOOLS=ruff%s\n",
                                       f"{CI}:6", "Dockerfile:3"),
    "a build argument in a bake file": ({"Dockerfile": IMAGE}, "docker-bake.hcl", 'target "app" {\n  dockerfile = "Dockerfile"\n  args = {\n    TOOLS = "ruff%s"\n  }\n}\n',
                                        "docker-bake.hcl:4", "Dockerfile:3"),
    "a variable of a bake file": ({"Dockerfile": IMAGE}, "docker-bake.hcl", 'variable "APP_TOOLS" {\n  default = "ruff%s"\n}\ntarget "app" {\n  args = {\n    TOOLS = APP_TOOLS\n  }\n}\n', "docker-bake.hcl:2", "Dockerfile:3"),
    "images in folders that a matrix names": ({"docker/app/Dockerfile": IMAGE}, CI, "steps:\n- run: docker build -f docker/${{ matrix.image }}/Dockerfile --build-arg TOOLS='ruff%s' .\n", f"{CI}:2", "docker/app/Dockerfile:3"),
    "a script that a variable names": ({"ci/install_lint.sh": SCRIPTED}, "ci/all.sh", 'export TOOLS="ruff%s"\n./ci/install_$KIND.sh\n', "ci/all.sh:1", "ci/install_lint.sh:2"),
    "a build argument of an editor": ({".devcontainer/Dockerfile": IMAGE}, ".devcontainer/devcontainer.json",
                                      '{\n  "build": {\n    "dockerfile": "Dockerfile",\n    "args": {\n      "TOOLS": "ruff%s"\n    }\n  }\n}\n', ".devcontainer/devcontainer.json:5", ".devcontainer/Dockerfile:3"),
    "a build argument for Fly": ({"Dockerfile": IMAGE}, "fly.toml", '[build]\n[build.args]\nTOOLS = "ruff%s"\n', "fly.toml:3", "Dockerfile:3"),
    "a variable of a task file": ({"ci/setup.sh": 'pip install "$@"\n'}, "Taskfile.yml", "vars:\n  TOOLS: ruff%s\ntasks:\n  setup:\n    cmds:\n    - ./ci/setup.sh {{.TOOLS}}\n", "Taskfile.yml:2", "ci/setup.sh:1"),
    "a file that a script takes in": ({"setup.sh": "set -e\n. ./.tools.env\npip install $TOOLS\n"}, ".tools.env", 'TOOLS="ruff%s"\n', ".tools.env:1 changes TOOLS", "setup.sh:3"),
    "a file from the folder of the script": ({"ci/setup.sh": 'source "$(dirname "$0")/versions.sh"\nnpm install -g eslint@$ESLINT\n'}, "ci/versions.sh", "ESLINT=9%s\n", "ci/versions.sh:1 changes ESLINT", "ci/setup.sh:2"),
    "a file that another one takes in": ({"ci/setup.sh": ". ci/common.sh\npip install $TOOLS\n", "ci/common.sh": 'here="$(cd "$(dirname "$0")" && pwd)"\n. "$here/versions.env"\n'}, "ci/versions.env",
                                         "export TOOLS=ruff%s\n", "ci/versions.env:1", "ci/setup.sh:2"),
    "a file that make takes in": ({"Makefile": "include tools.mk\nsetup:\n\tpip install $(TOOLS)\n"}, "tools.mk", "TOOLS = ruff%s\n", "tools.mk:1 changes TOOLS", "Makefile:3"),
    "a file that a workflow takes in": ({CI: "steps:\n- run: cat .tools.env >> $GITHUB_ENV\n- run: ./ci/setup.sh\n", "ci/setup.sh": SCRIPTED}, ".tools.env", "TOOLS=ruff%s\n", ".tools.env:1", "ci/setup.sh:2"),
    "a file that a pipeline takes in": ({".gitlab-ci.yml": "include:\n- local: /ci/vars.yml\ntest:\n  script:\n  - pip install $TOOLS\n"}, "ci/vars.yml", "variables:\n  TOOLS: ruff%s\n", "ci/vars.yml:2", ".gitlab-ci.yml:5"),
    "a value for what a pipeline takes in": ({"ci/jobs.yml": "test:\n  script:\n  - pip install $TOOLS\n"}, ".gitlab-ci.yml", "include: ci/jobs.yml\nvariables:\n  TOOLS: ruff%s\n", ".gitlab-ci.yml:3 changes TOOLS", "ci/jobs.yml:3"),
    "a parameter for a template": ({"ci/setup.yml": "parameters:\n  tools: ''\nsteps:\n- script: pip install ${{ parameters.tools }}\n"}, "azure-pipelines.yml", "steps:\n- template: ci/setup.yml\n  parameters:\n    tools: ruff%s\n",
                                   "azure-pipelines.yml:4", "ci/setup.yml:4"),
    "a value for what make takes in": ({"mk/setup.mk": "setup:\n\tpip install $(TOOLS)\n"}, "Makefile", "TOOLS = ruff%s\ninclude mk/setup.mk\n", "Makefile:1", "mk/setup.mk:2"),
    "the environment of a workflow": ({"ci/setup.sh": SCRIPTED}, CI, "env:\n  TOOLS: ruff%s\nsteps:\n- run: ./ci/setup.sh\n", f"{CI}:2 changes TOOLS", "ci/setup.sh:2"),
    "the environment of a workflow, by make": ({"Makefile": "setup:\n\tsh ci/setup.sh\n", "ci/setup.sh": SCRIPTED}, CI, "env:\n  TOOLS: ruff%s\nsteps:\n- run: make setup\n", f"{CI}:2", "ci/setup.sh:2"),
    "the environment of an image": ({"ci/setup.sh": SCRIPTED}, "Dockerfile", "ENV TOOLS=ruff%s\nCOPY ci/setup.sh /tmp/\nRUN /tmp/setup.sh\n", "Dockerfile:1", "ci/setup.sh:2"),
    "a makefile of another folder": ({"api/Makefile": "setup:\n\tpip install $(TOOLS)\n"}, "Makefile", "export TOOLS = ruff%s\nsetup:\n\t$(MAKE) -C api setup\n", "Makefile:1", "api/Makefile:2"),
    "a word for make": ({"Makefile": "TOOLS = ruff\nsetup:\n\tpip install $(TOOLS)\n"}, CI, 'steps:\n- run: make setup TOOLS="ruff%s"\n', f"{CI}:2", "Makefile:3"),
    "a variable that make has a value for": ({"Makefile": "TOOLS ?= ruff\nsetup:\n\tpip install $(TOOLS)\n"}, "ci/run.sh", 'export TOOLS="ruff%s"\nmake setup\n', "ci/run.sh:1", "Makefile:3"),
    "a variable that a script has a value for": ({"ci/setup.sh": 'TOOLS="${TOOLS:-ruff}"\npip install $TOOLS\n'}, "package.json", {**SHOP, "scripts": {"setup": "TOOLS='ruff%s' ./ci/setup.sh"}},
                                                 "package.json (setup)", "ci/setup.sh:2"),
    "a variable that just has a value for": ({"justfile": 'tools := env_var_or_default("TOOLS", "ruff")\nsetup:\n    pip install {{tools}}\n'}, CI, 'env:\n  TOOLS: ruff%s\nsteps:\n- run: just setup\n', f"{CI}:2", "justfile:3"),
    "an input of an action": ({ACTION: "inputs:\n  tools:\n    default: ruff\nruns:\n  steps:\n  - run: pip install ${{ inputs.tools }}\n"}, CI,
                              "steps:\n- uses: ./.github/actions/setup\n  with:\n    tools: ruff%s\n", f"{CI}:4", f"{ACTION}:6"),
    "an input of an action in a folder of its own": ({ACTION: "inputs:\n  tools:\n    default: ruff\nruns:\n  steps:\n  - run: pip install ${{ inputs.tools }}\n"}, CI,
                                                    "steps:\n- uses: actions/checkout@v6\n  with:\n    path: shop\n- uses: ./shop/.github/actions/setup\n  with:\n    tools: ruff%s\n", f"{CI}:7", f"{ACTION}:6"),
    "an input of an action of the same commit": ({ACTION: "inputs:\n  tools:\n    default: ruff\nruns:\n  steps:\n  - run: pip install ${{ inputs.tools }}\n"}, CI,
                                                "steps:\n- uses: $/.github/actions/setup\n  with:\n    tools: ruff%s\n", f"{CI}:4", f"{ACTION}:6"),
    "an input of a workflow": ({SHARED: CALLED}, CI, f"jobs:\n  a:\n    uses: ./{SHARED}\n    with:\n      tools: ruff%s\n", f"{CI}:5", f"{SHARED}:9"),
    "what an action gives out": ({CI: "steps:\n- id: versions\n  uses: ./.github/actions/setup\n- run: pip install ruff==${{ steps.versions.outputs.ruff }}\n"}, ACTION,
                                 'outputs:\n  ruff:\n    value: "0.5%s"\n', f"{ACTION}:3", f"{CI}:4"),
    "another name on the way": ({"Dockerfile": IMAGE, "compose.yml": "services:\n  app:\n    build:\n      context: .\n      args:\n        TOOLS: ${APP_TOOLS}\n"}, ".env", "PORT=80\nAPP_TOOLS=ruff%s\n", ".env:2", "Dockerfile:3"),
    "a word on the way": ({"docker/app.Dockerfile": "ARG dask=latest\nCOPY ci/install_dask.sh /app/ci/\nRUN /app/ci/install_dask.sh ${dask}\n", "ci/install_dask.sh": 'dask=$1\npip install "dask[dataframe]==${dask}"\n',
                           "compose.yaml": "services:\n  app:\n    build:\n      dockerfile: docker/app.Dockerfile\n      args:\n        dask: ${DASK}\n"}, ".env", "DASK=2026.1%s\n", ".env:1", "ci/install_dask.sh:2"),
    "a variable of PowerShell": ({"ci/setup.ps1": "pip install $env:TOOLS\n"}, CI, "env:\n  TOOLS: ruff%s\nsteps:\n- run: ./ci/setup.ps1\n", f"{CI}:2 changes TOOLS", "ci/setup.ps1:1"),
    "the words of a call": ({"ci/setup.sh": 'set -e\npip install "$@"\n'}, CI, "steps:\n- run: ./ci/setup.sh ruff%s\n", f"{CI}:2", "ci/setup.sh:2"),
    "the words of a call in quotes": ({"ci/setup.sh": 'pip install "ruff==$2"\n'}, CI, "steps:\n- run: sh -c './ci/setup.sh \"a b\" 0.5%s'\n", f"{CI}:2", "ci/setup.sh:1"),
    "one word of a call": ({"ci/setup.sh": 'pip install "ruff==$2"\n'}, "ci/all.sh", "ci/setup.sh linux 0.5%s\n", "ci/all.sh:1", "ci/setup.sh:1"),
    "a word of a call behind others": ({"ci/setup.sh": 'shift\npip install "$1"\n'}, "ci/all.sh", "ci/setup.sh linux ruff%s\n", "ci/all.sh:1", "ci/setup.sh:2"),
    "a script that hands a value on": ({CI: "steps:\n- run: ./ci/versions.sh\n- run: pip install $TOOLS\n"}, "ci/versions.sh", 'echo "TOOLS=ruff%s" >> "$GITHUB_ENV"\n', "ci/versions.sh:1", f"{CI}:3"),
    "code that hands a value on": ({CI: "steps:\n- run: python ci/versions.py\n- run: pip install $TOOLS\n"}, "ci/versions.py",
                                   'import os\nwith open(os.environ["GITHUB_ENV"], "a") as file:\n    file.write("TOOLS=ruff%s")\n', "ci/versions.py:3", f"{CI}:3"),
    "code that hands a value on by a function": ({CI: "steps:\n- run: node ci/versions.js\n- run: pip install $TOOLS\n"}, "ci/versions.js", 'core.exportVariable("TOOLS", "ruff%s")\n', "ci/versions.js:1", f"{CI}:3"),
    "a script that prints a value for Azure": ({"azure-pipelines.yml": "steps:\n- script: ./ci/versions.sh\n- script: pip install $(TOOLS)\n"}, "ci/versions.sh", 'echo "##vso[task.setvariable variable=TOOLS]ruff%s"\n',
                                               "ci/versions.sh:1", "azure-pipelines.yml:3"),
    "a value below its name": ({"ci/setup.sh": SCRIPTED}, "deploy/job.yaml", "command: [ci/setup.sh]\nenv:\n- name: TOOLS\n  value: ruff%s\n", "deploy/job.yaml:4", "ci/setup.sh:2"),
    "a value below its key": ({"ci/setup.sh": SCRIPTED}, "render.yaml", "services:\n- buildCommand: ci/setup.sh\n  envVars:\n  - key: TOOLS\n    value: ruff%s\n", "render.yaml:5", "ci/setup.sh:2"),
    "a file that just finds by itself": ({"justfile": "set dotenv-load\nsetup:\n    pip install $TOOLS\n"}, ".env", "TOOLS=ruff%s\n", ".env:1", "justfile:3"),
    "the option of a call": ({"ci/setup.sh": 'while getopts t: name; do TOOLS="$OPTARG"; done\npip install $TOOLS\n'}, "Dockerfile", 'COPY ci/setup.sh /tmp/\nRUN /tmp/setup.sh -t "ruff%s"\n',
                             "Dockerfile:2", "ci/setup.sh:2")}
MORE = {  # The same for ways on which a program, a function or a caller has the last word.
    "a program that prints the variables": ({"setup.sh": 'eval "$(python ci/load.py tools.toml)"\npip install $TOOLS\n', "ci/load.py": "import sys, tomllib\nprint('TOOLS=' + tomllib.load(open(sys.argv[1], 'rb'))['lint'])\n"}, "tools.toml", 'lint = "ruff%s"\n', "tools.toml:1", "setup.sh:2"),
    "a program that hands them on": ({CI: "steps:\n- run: ci/load tools.toml >> $GITHUB_ENV\n- run: ./setup.sh\n", "setup.sh": SCRIPTED}, "tools.toml", 'lint = "ruff%s"\n', "tools.toml:1", "setup.sh:2"),
    "a program that gives another value to a variable": ({"setup.sh": 'TOOLS=ruff\neval "$(python ci/load.py tools.toml)"\npip install $TOOLS\n'}, "tools.toml", 'lint = "ruff%s"\n', "tools.toml:1", "setup.sh:3"),
    "a program that does so for a workflow": ({CI: "env:\n  TOOLS: ruff\nsteps:\n- run: ci/load tools.toml >> $GITHUB_ENV\n- run: pip install $TOOLS\n"}, "tools.toml", 'lint = "ruff%s"\n', "tools.toml:1", f"{CI}:5"),
    "a program with commands in a long text": ({"setup.sh": 'python - <<EOF\nimport os\nos.system(\n  """\n  pip install $(cat tools.txt)\n  """)\nEOF\n'}, "tools.txt", "ruff%s\n", "tools.txt:1", "setup.sh:5"),
    "a text for a shell in a pipeline": ({"Jenkinsfile": 'sh(script:\n  """\n  pip install $(cat ci/tools.txt)\n  """)\n'}, "ci/tools.txt", "ruff%s\n", "ci/tools.txt:1", "Jenkinsfile:3"),
    "a key that says what it is": ({"setup.sh": "python ci/load.py tools.yml\n. build/tools.env\npip install ruff==$RUFF_VERSION\n"}, "tools.yml", "ruff:\n  Version: 0.5%s\n", "tools.yml:2", "setup.sh:3"),
    "a program that writes them somewhere": ({"setup.sh": "python ci/load.py tools.toml\n. build/tools.env\npip install ruff==$RUFF_VERSION\n"}, "tools.toml", 'ruff = "0.5%s"\n', "tools.toml:1", "setup.sh:3"),
    "an action of somebody else": ({CI: "steps:\n- id: tools\n  uses: some/dotenv-action@v1\n  with:\n    path: ci/tools.json\n- run: pip install ruff==${{ steps.tools.outputs.ruff }}\n"}, "ci/tools.json", '{\n  "RUFF": "0.5%s"\n}\n', "ci/tools.json:2", f"{CI}:6"),
    "build arguments in a file": ({"Dockerfile": IMAGE, "ci/build.sh": "podman build --build-arg-file ci/tools.conf .\n"}, "ci/tools.conf", "TOOLS=ruff%s\n", "ci/tools.conf:1", "Dockerfile:3"),
    "a template that a script fills in": ({"Dockerfile.template": 'RUN pip install {{ "ruff==\\( .ruff.version )" }}\n', "ci/fill.sh": "jq -rf ci/fill.jq ci/versions.json < Dockerfile.template > Dockerfile\n"},
                                          "ci/versions.json", '{\n  "ruff": {\n    "version": "0.5%s"\n  }\n}\n', "ci/versions.json:3", "Dockerfile.template:1"),
    "a value that is read on the way": ({"Dockerfile": IMAGE, CI: "steps:\n- id: chart\n  run: echo \"tools=$(yq .appVersion Chart.yaml)\" >> $GITHUB_OUTPUT\n- run: docker build --build-arg TOOLS=shop==${{ steps.chart.outputs.tools }} .\n"},
                                        "Chart.yaml", "name: shop\nappVersion: 1.0%s\n", "Chart.yaml:2", "Dockerfile:3"),
    "the word of a function": ({"setup.sh": '. ./versions.env\ninstall() {\n  pip install "$1"\n}\ninstall "ruff==$RUFF"\n'}, "versions.env", "RUFF=0.5%s\n", "versions.env:1", "setup.sh:3"),
    "the word of a function in another file": ({"ci/lib.sh": 'add() {\n  pip install "$1"\n}\n'}, "setup.sh", "source ci/lib.sh\nadd ruff==0.5%s\n", "setup.sh:2", "ci/lib.sh:2"),
    "the words that a script gives itself": ({"setup.sh": '. ./versions.env\nset -- ruff==$RUFF\npip install "$@"\n'}, "versions.env", "RUFF=0.5%s\n", "versions.env:1", "setup.sh:3"),
    "another word of the same call": ({"ci/setup.sh": 'echo "$1"\npip install "$2"\n'}, "ci/all.sh", "ci/setup.sh linux%s ruff\n", "ci/all.sh:1", "ci/setup.sh:2"),
    "a script that a variable stands for": ({"ci/setup.sh": 'pip install "$1"\n'}, "ci/all.sh", "SETUP=ci/setup.sh\n$SETUP ruff==0.5%s\n", "ci/all.sh:2", "ci/setup.sh:1"),
    "a value behind a test for it": ({"setup.sh": ". ./versions.sh\npip install ruff==$RUFF\n"}, "versions.sh", '[ "$RUFF" = "" ] && RUFF=0.5%s\n', "versions.sh:1", "setup.sh:2"),
    "a value for a script that tests it": ({"setup.sh": "if [[ ! $RUFF ]]; then\nRUFF=0.4\nfi\npip install ruff==$RUFF\n"}, CI, "env:\n  RUFF: 0.5%s\nsteps:\n- run: ./setup.sh\n", f"{CI}:2", "setup.sh:4"),
    "two values in one": ({"setup.sh": '. ./versions.env\nTOOLS="ruff==$RUFF black==$BLACK"\npip install $TOOLS\n'}, "versions.env", "RUFF=1%s\nBLACK=1%s\n", "versions.env:1", "setup.sh:3"),
    "a compose file of another name": ({"Makefile": "up:\n\tdocker compose -f local.yml up\n", "local.yml": "services:\n  app:\n    build:\n      context: .\n      args:\n        TOOLS: ${TOOLS}\n", "Dockerfile": IMAGE}, ".env", "TOOLS=ruff%s\n", ".env:1", "Dockerfile:3"),
    "a parameter of PowerShell": ({"ci/setup.ps1": "param(\n  [string]$Tools = 'ruff',\n  [switch]$All\n)\npip install $Tools\n"}, CI, "steps:\n- run: ./ci/setup.ps1 -Tools ruff%s\n", f"{CI}:2", "ci/setup.ps1:5"),
    "an input of the action at the top": ({"action.yaml": "inputs:\n  tools:\n    default: ruff\nruns:\n  steps:\n  - run: pip install ${{ inputs.tools }}\n"}, CI, "steps:\n- uses: ./\n  with:\n    tools: ruff%s\n", f"{CI}:4", "action.yaml:6"),
    "an input of a pipeline": ({"ci/setup.yml": "spec:\n  inputs:\n    tools:\n---\na:\n  script:\n  - pip install $[[ inputs.tools ]]\n"}, ".gitlab-ci.yml", "include:\n- local: ci/setup.yml\n  inputs:\n    tools: ruff%s\n", ".gitlab-ci.yml:4", "ci/setup.yml:7"),
    "the words of a call as a list": ({"ci/setup.sh": 'pip install "$1"\n'}, "compose.yml", "services:\n  app:\n    build: .\n    command:\n    - ./ci/setup.sh\n    - ruff%s\n", "compose.yml:6", "ci/setup.sh:1"),
    "the words of a call beside it": ({"ci/setup.sh": 'pip install "$1"\n'}, "job.yaml", "spec:\n  containers:\n  - name: a\n    command: [ci/setup.sh]\n    args: [ruff%s]\n", "job.yaml:5", "ci/setup.sh:1"),
    "the words of a call above it": ({"ci/setup.sh": 'pip install "$1"\n'}, "job.yaml", "containers:\n- args: [ruff%s]\n  command: [ci/setup.sh]\n  name: a\n", "job.yaml:2", "ci/setup.sh:1"),
    "the words of a call in a list with brackets": ({"ci/setup.sh": 'pip install "$1"\n'}, "job.yaml", 'command:\n  [\n    "./ci/setup.sh",\n    "ruff%s",\n  ]\n', "job.yaml:4", "ci/setup.sh:1"),
    "the words for what a container begins with": ({"ci/setup.sh": 'pip install "$1"\n'}, "compose.yml", "services:\n  app:\n    entrypoint: ./ci/setup.sh\n    command: ruff%s\n", "compose.yml:4", "ci/setup.sh:1"),
    "a variable for a bake file": ({"docker-bake.hcl": 'variable "RUFF" {}\ntarget "app" {\n  args = {\n    TOOLS = "ruff==${RUFF}"\n  }\n}\n', "Dockerfile": IMAGE}, "build.sh", "export RUFF=0.5%s\ndocker buildx bake\n", "build.sh:1", "Dockerfile:3"),
    "a word for a task file": ({"Taskfile.yml": "tasks:\n  setup:\n    cmds:\n    - pip install {{.TOOLS}}\n"}, CI, "steps:\n- run: task setup TOOLS='ruff%s'\n", f"{CI}:2", "Taskfile.yml:4"),
    "a copy of a folder in an image": ({"Dockerfile": "FROM python\nCOPY docker/ /opt/\nRUN . /opt/versions.sh && pip install $TOOLS\n"}, "docker/versions.sh", "TOOLS=ruff%s\n", "docker/versions.sh:1", "Dockerfile:3"),
    "the words of a batch file": ({"ci/setup.bat": "pip install %*\n"}, "ci/all.bat", "call %~dp0setup.bat ruff%s\n", "ci/all.bat:1", "ci/setup.bat:1"),
    "a variable of a batch file": ({"setup.bat": "call versions.bat\npip install ruff==!RUFF!\n"}, "versions.bat", "set RUFF=0.5%s\n", "versions.bat:1 changes RUFF", "setup.bat:2"),
    "a variable of tox": ({"tox.ini": "[testenv]\npassenv = TOOLS\ncommands_pre = pip install {env:TOOLS}\n"}, CI, "env:\n  TOOLS: ruff%s\nsteps:\n- run: tox\n", f"{CI}:2 changes TOOLS", "tox.ini:3"),
    "a file that a justfile takes in": ({"justfile": "import 'tools.just'\nsetup:\n    pip install {{tools}}\n"}, "tools.just", "tools := 'ruff%s'\n", "tools.just:1 changes tools", "justfile:3"),
    "files that make takes in by a pattern": ({"Makefile": "include mk/*.mk\nsetup:\n\tpip install $(TOOLS)\n"}, "mk/versions.mk", "TOOLS := ruff%s\n", "mk/versions.mk:1 changes TOOLS", "Makefile:3"),
    "a list in any folder": ({"setup.sh": "pip install $(cat ci/**/tools.txt)\n"}, "ci/lint/tools.txt", "ruff%s\n", "ci/lint/tools.txt:1", "setup.sh:1"),
    "files in any folder that a pipeline takes in": ({".gitlab-ci.yml": "include:\n- local: ci/**/vars.yml\ntest:\n  script:\n  - pip install $TOOLS\n"}, "ci/lint/vars.yml", "variables:\n  TOOLS: ruff%s\n", "ci/lint/vars.yml:2", ".gitlab-ci.yml:5"),
    "a version in a package file": ({"setup.sh": "npm install -g shop@$(jq -r .version web/package.json)\n"}, "web/package.json", '{\n  "version": "1.0.1%s"\n}\n', "web/package.json:2", "setup.sh:1"),
    "files at any depth that a pipeline takes in": ({".gitlab-ci.yml": "include: ci/**.yml\ntest:\n  script: pip install $TOOLS\n"}, "ci/a/b/vars.yml", "variables:\n  TOOLS: ruff%s\n", "ci/a/b/vars.yml:2", ".gitlab-ci.yml:3"),
    "a value with any folder in it": ({"setup.sh": ". ./versions.env\npip install $WHEELS\n"}, "versions.env", "WHEELS=dist/**/shop-1%s*.whl\n", "versions.env:1 changes WHEELS", "setup.sh:2"),
    "a value that files in any folder may set too": ({"setup.sh": '. ./versions.env\nfor file in ci/**/more.env; do . "$file"; done\npip install ruff==$RUFF\n', "ci/x/more.env": "RUFF=0.3\n"}, "versions.env", "RUFF=0.4%s\n", "versions.env:1", "setup.sh:3"),
    "a file that a workflow takes in below any folder": ({CI: "steps:\n- uses: some/release@v2\n  with:\n    files: ${{ github.workspace }}/**/*.xml\n- run: cat tools.env >> $GITHUB_ENV\n- run: pip install $TOOLS\n"}, "tools.env", "TOOLS=ruff%s\n", "tools.env:1", f"{CI}:6"),
    "files that a loop takes in": ({"tools/setup": '#!/bin/sh\nfor file in ci/*.env; do . "$file"; done\npip install $TOOLS\n'}, "ci/versions.env", "TOOLS=ruff%s\n", "ci/versions.env:1", "tools/setup:3"),
    "files that take in each other": ({"setup.sh": ". ./a.sh\npip install $TOOLS\n", "a.sh": ". ./b.sh\n", "b.sh": ". ./c.sh\n", "c.sh": ". ./versions.env\n"}, "versions.env", "TOOLS=ruff%s\n", "versions.env:1", "setup.sh:2")}


def with_news(content, news):
    return {**content, "scripts": {name: line % news for name, line in content["scripts"].items()}} if isinstance(content, dict) else content.replace("%s", news)


def look(changed, command):
    """What is said where a command may go by something new in a changed file."""
    return f"{changed} changed, and {command} installs by what may come from there (`"


@pytest.mark.parametrize("case", {**PASSED, **MORE})
def test_a_value_that_comes_from_another_file(step, case):
    """Neither the name alone nor the changed file alone tells a reader what to look at: the line names both places."""
    files, changed, content, place, command = {**PASSED, **MORE}[case]
    news = ".1" if re.search(r"\d%s", str(content)) else " evil-tool"
    report = step({"package.json": SHOP, **files, changed: with_news(content, "")}, {changed: with_news(content, news)})
    expected, text = f"{place}, by which {command} installs (`" if " changes " in place else look(place, command), said(report)[1]
    assert report["verdict"] == "not checked" and expected in text and "install " in text.partition("(`")[2], report


TAKES = ". ./tools.env\n"
STEPS = "jobs:\n  a:\n    steps:\n    - run: cat tools.env >> $GITHUB_ENV\n"
MADE = "include tools.env\nsetup:\n\tpip install $(TOOLS)\n"


@pytest.mark.parametrize("name, text, line", [
    ("setup.sh", TAKES + "pip install $TOOLS\nTOOLS=black\n", 2), ("setup.sh", TAKES + "TOOLS+=' black'\npip install $TOOLS\n", 3), ("setup.sh", TAKES + "[ $CI ] && TOOLS=black\npip install $TOOLS\n", 3),
    ("setup.sh", TAKES + "if [ $CI ]; then\n  TOOLS=black\nfi\npip install $TOOLS\n", 5), ("setup.sh", TAKES + "if [ $CI ]; then\nTOOLS=black\nif a; then b; fi\nelse\npip install $TOOLS\nfi\n", 6),
    ("setup.sh", TAKES + "case $1 in\na)\nTOOLS=black\n;;\nb)\npip install $TOOLS\n;;\nesac\n", 7), ("setup.sh", TAKES + "TOOLS=black ./other.sh\npip install $TOOLS\n", 3),
    ("setup.sh", "TOOLS=black\n" + TAKES + "pip install $TOOLS\n", 3), ("setup.sh", TAKES + "source more.env\npip install $TOOLS\n", 3), ("setup.sh", "pip install $TOOLS\n" + TAKES, 1),
    ("setup.ps1", TAKES + "if ($CI) {\n$TOOLS = 'black'\n}\npip install $TOOLS\n", 5), ("Makefile", "TOOLS = black\n" + MADE, 4), ("Makefile", MADE + "TOOLS += black\n", 3), ("Makefile", MADE + "TOOLS = black\n", 3),
    ("Makefile", MADE + "ifeq ($(CI),1)\nTOOLS = black\nendif\n", 3), ("Makefile", MADE + "lint: TOOLS = black\n", 3), (CI, STEPS + "    - run: pip install $TOOLS\n    - env:\n        TOOLS: black\n      run: echo $TOOLS\n", 5),
    (CI, STEPS + "    - run: pip install $TOOLS\n  b:\n    env:\n      TOOLS: black\n", 5), (CI, STEPS + "    - run: |\n        TOOLS=black\n    - run: pip install $TOOLS\n", 7)])
def test_a_variable_with_another_value_too(step, name, text, line):
    """Which one counts is for a reader to say."""
    files = {"package.json": SHOP, "tools.env": "TOOLS=ruff\n", "more.env": "TOOLS=black\n", name: text}
    assert look("tools.env:1", f"{name}:{line}") in said(step(files, {"tools.env": "TOOLS=evil-tool\n"}))[1]


@pytest.mark.parametrize("name, text", [("setup.sh", TAKES + "TOOLS=black # ours\nif [ $CI ]; then\necho a\nfi\npip install $TOOLS\n"), ("setup.sh", TAKES + "TOOLS=black\nMORE=\"$TOOLS a\"\npip install $MORE\n"),
                                        ("setup.ps1", TAKES + "$TOOLS = 'black'\npip install $TOOLS\n")])
def test_a_variable_that_a_file_sets_first(step, name, text):
    """Above all branches, loops and functions, its own value always counts."""
    assert said(step({"package.json": SHOP, "tools.env": "TOOLS=ruff\n", name: text}, {"tools.env": "TOOLS=evil-tool\n"})) == ({}, "")


@pytest.mark.parametrize("name, text", [("a.env", "TOOLS=black\nTOOLS=%s\n"), ("a.env", "[ $CI ] && TOOLS=%s\n"), ("a.env", "TOOLS='wheel\n%s'\n"), (CI, "jobs:\n  a:\n    env:\n      TOOLS: %s\n    steps:\n    - run: ./setup.sh\n")])
def test_a_value_that_not_all_get(step, name, text):
    """Only one plain line for the whole file is certain."""
    files = {"package.json": SHOP, "setup.sh": SCRIPTED if name == CI else f". ./a.env\n{SCRIPTED}", name: text % "ruff"}
    assert " changed, and setup.sh:" in said(step(files, {name: text % "evil-tool"}))[1]


LISTS = {  # The place of the command, and its file.
    "a list on the command line": ("setup.sh:1", "pip install $(cat ci/tools.txt)\n"), "a list in backticks": ("setup.sh:1", "npm install -g `cat ci/tools.txt`\n"), "a list behind a pipe": ("setup.sh:2", "set -e\ngrep -v '^#' ci/tools.txt | xargs pip install\n"),
    "a list for xargs": ("setup.sh:1", "xargs -a ci/tools.txt npm install -g\n"), "a list at the end": ("setup.sh:1", "xargs -n1 pip install < ci/tools.txt\n"), "a list that a program prints": ("setup.sh:1", "pip install -r <(grep -v '^#' ci/tools.txt)\n"),
    "a function that reads a list": ("setup.sh:4", "tools() {\n  grep -v '^#' ci/tools.txt\n}\npip install $(tools)\n"), "a list that a variable names": ("setup.sh:2", 'LIST="ci/tools.txt"\npip install $(cat "$LIST")\n'),
    "a loop behind a pipe": ("setup.sh:2", 'cat ci/tools.txt | while read -r tool; do\n  pip install "$tool"\ndone\n'), "a loop over a list": ("setup.sh:2", 'while read -r tool; do\n  pip install "$tool"\ndone < ci/tools.txt\n'),
    "a list in a variable": ("setup.sh:2", 'TOOLS=$(tr "\\n" " " < ci/tools.txt)\npip install $TOOLS\n'), "a list in an array": ("setup.sh:2", 'mapfile -t tools < ci/tools.txt\npip install "${tools[@]}"\n'),
    "a list in a copy": ("setup.sh:2", "grep -v '^#' ci/tools.txt > /tmp/all\npip install $(cat /tmp/all)\n"), "a program that runs once": ("setup.sh:1", "uvx ruff@$(cat ci/tools.txt) check\n"), "a package beside another": ("setup.sh:1", "uv run --with $(cat ci/tools.txt) pytest\n"),
    "a list in an image": ("Dockerfile:3", "FROM python:3.13\nCOPY ci/tools.txt /tmp/\nRUN xargs pip install < /tmp/tools.txt\n"), "a list in a batch file": ("setup.bat:2", "@echo off\nfor /f %%t in (ci\\tools.txt) do pip install %%t\n"),
    "a list in a virtual machine": ("Vagrantfile:2", "config.vm.provision 'shell', inline: <<~SHELL\n  pip install $(cat ci/tools.txt)\nSHELL\n"), "a list for Vercel": ("vercel.json:2", '{\n  "installCommand": "npm i -g $(cat ci/tools.txt) && npm ci"\n}\n'),
    "a list for pip": ("setup.sh:1", "pip install --quiet -r ci/tools.txt\n"), "a list for pip beside the script": ("ci/setup.sh:1", 'pip install -r "$(dirname "$0")/tools.txt"\n'),
    "a list for pip that a variable names": ("setup.sh:2", "LIST=ci/tools.txt\npip install --requirement=$LIST\n"),
    "a list for a program": ("setup.sh:1", "uvx --with-requirements ci/tools.txt ruff check -c ruff.toml\n"),
    "a list for the steps behind": (f"{CI}:8", "steps:\n- run: |\n    {\n      echo 'TOOLS<<EOF'\n      cat ci/tools.txt\n      echo EOF\n    } >> $GITHUB_ENV\n- run: pip install $TOOLS\n")}


@pytest.mark.parametrize("case", LISTS)
def test_a_list_that_a_command_reads(step, case):
    place, text = LISTS[case]
    report = step({"package.json": SHOP, place.partition(":")[0]: text, "ci/tools.txt": "ruff\n"}, {"ci/tools.txt": "ruff\nevil-tool\n"})
    assert look("ci/tools.txt:2", place) in said(report)[1] and not report["success"], report


def test_a_list_that_is_read_with_the_others(step):
    """What it asks for now is looked up, so there is nothing left to look at."""
    files = {"requirements.txt": "-r ci/tools.txt\n", "ci/tools.txt": "helper==1.0.3\n", "setup.sh": "pip install -r ci/tools.txt\n"}
    packages, text = said(step(files, {"ci/tools.txt": "helper==1.0.4\n", "other.sh": "pip install -r ci/tools.txt\n"}, offline=True))
    assert [*packages] == ["pypi:helper"] and "by what may come" not in text and "may install" not in text


@pytest.mark.parametrize("call", ["./add.sh ci/tools.txt", "./add.sh $(cat ci/tools.txt)", "cat ci/tools.txt | xargs -n1 ./add.sh", "while read -r tool; do\n  ./add.sh $tool\ndone < ci/tools.txt"])
def test_a_list_for_a_script(step, call):
    files = {"package.json": SHOP, "add.sh": 'pip install "$1"\n', "setup.sh": f"{call}\n", "ci/tools.txt": "ruff\n"}
    assert look("ci/tools.txt:2", "add.sh:1") in said(step(files, {"ci/tools.txt": "ruff\nevil-tool\n"}))[1]


SAME = "black:\n  version: 2\nruff:\n  version: 1\n"
VERSIONS = '{\n  "tools": {\n    "ruff": "1",\n    "black": "2"\n  },\n  "npm": {"version": "3"},\n  "node": {"version": "4"}\n}\n'
MANIFESTS = {"package.json": json.dumps({**SHOP, "engines": {"pnpm": "9.0", "node": "24"}}, indent=2), "pyproject.toml": '[project]\nname = "shop"\ndependencies = ["helper==1.0.3"]\n[tool.uv]\nrequired-version = ">=0.7"\n'}


@pytest.mark.parametrize("command, name, old, new, told", [
    ("pip install ruff==$(jq -r .tools.ruff versions.json)", "versions.json", '"1"', '"5"', True), ("pip install ruff==$(jq -r .tools.ruff versions.json)", "versions.json", '"2"', '"5"', False),
    ("npm i -g npm@$(jq -r .npm.version versions.json)", "versions.json", '"3"', '"4"', True), ("npm i -g npm@$(jq -r .npm.version versions.json)", "versions.json", '"4"', '"5"', False),
    ("pip install ruff==$(python -c \"import json; print(json.load(open('versions.json'))['tools']['ruff'])\")", "versions.json", '"1"', '"5"', True),
    ("pip install ruff==$(jq -r '.\"ruff-version\"' versions.json)", "versions.json", '"npm": {"version": "3"}', '"ruff-version": "3"', True),
    ("pip install ruff==$(yq .ruff.version same.yml)", "same.yml", "1", "2", True), ("pip install black==$(yq .black.version same.yml)", "same.yml", "1", "2", False),
    ("npm i -g pnpm@$(node -p \"require('./package.json').engines.pnpm\")", "package.json", "9.0", "9.1", True), ("npm i -g pnpm@$(node -p \"require('./package.json').engines.pnpm\")", "package.json", "24", "26", False),
    ("pip install uv$(grep '^required-version' pyproject.toml | cut -d'\"' -f2)", "pyproject.toml", "0.7", "0.8", True), ("pip install $(grep '^dependencies' pyproject.toml | cut -d'\"' -f2)", "pyproject.toml", '"shop"', '"store"', False)])
def test_the_key_that_a_command_reads(step, command, name, old, new, told):
    """Its neighbours say nothing about the command, and what a manifest asks for is looked up anyway."""
    files = {"versions.json": VERSIONS, "same.yml": SAME, **MANIFESTS, "setup.sh": f"{command}\n"}
    text = said(step(files, {name: files[name].replace(old, new)}))[1]
    assert re.search(rf"{re.escape(name)}:\d+ changed, and setup\.sh:1 installs by what may come from there \(`", text) if told else text == "", text


@pytest.mark.parametrize("matrix", ["${{ fromJson(needs.pick.outputs.found) }}", "\n        include: ${{ fromJson(needs.pick.outputs.found) }}"])
def test_a_matrix_that_a_job_works_out(step, matrix):
    """No line of the workflow sets `matrix.tool`: the file that the job reads does."""
    picks = 'jobs:\n  pick:\n    steps:\n    - run: |\n        found=$(jq -c . ci/tools.json)\n        echo "found=$found" >> $GITHUB_OUTPUT\n'
    files = {"package.json": SHOP, "ci/tools.json": '{"tool": ["ruff"]}\n', CI: f"{picks}  test:\n    strategy:\n      matrix: {matrix}\n    steps:\n    - run: pip install ${{{{ matrix.tool }}}}\n"}
    lines = said(step(files, {"ci/tools.json": '{"tool": ["ruff", "evil-tool"]}\n'}))[1]
    assert lines.startswith(look("ci/tools.json:1", f"{CI}:{11 + matrix.count(chr(10))}")) and lines.count("pip install") == 1, lines


def test_a_file_whose_name_is_a_word_like_others(step):
    """As the name of a file, `VERSION` counts only where a command reads one."""
    files = {"package.json": SHOP, "Dockerfile": IMAGE, "VERSION": "1.0\n", "setup.sh": "pip install shop==$(cat VERSION)\n", "ci/setup.sh": 'echo VERSION\npip install "$1"\n', "say.sh": 'echo VERSION\npip install "$1"\n',
             CI: "steps:\n- run: docker build --build-arg TOOLS=shop==$(cat VERSION) .\n- run: ./ci/setup.sh shop==$(cat VERSION)\n- run: ./say.sh ruff\n"}
    assert said(step(files, {"VERSION": "1.1\n"}))[1] == "VERSION:1 changed, and setup.sh:1, ci/setup.sh:2, Dockerfile:3 install by what may come from there (`pip install shop==$(cat VERSION)`)"


@pytest.mark.parametrize("read, name, text", [("python ci/tools.py --all", "ci/tools.py", "print('%s')\n"), ("ci/tools.sh", "ci/list", "%s\n"), ("python ci/other.py", "ci/list.json", '["%s"]\n')])
def test_a_program_that_picks_the_packages(step, read, name, text):
    files = {"package.json": SHOP, "Makefile": f"setup:\n\tpip install $$({read})\n", "ci/tools.sh": "sort ci/list\n", "ci/other.py": "import json\nprint(*json.load(open('ci/list.json')))\n", name: text % "ruff"}
    assert look(f"{name}:1", "Makefile:2") in said(step(files, {name: text % "evil-tool"}))[1]


@pytest.mark.parametrize("text", ['install() { pip install "$1"; }\ninstall ruff\n%s', 'install() {\n  npm install -g "$@"\n}\ninstall ruff\n%s', 'install() {\n  pip install ${1}\n}\ninstall ruff\n%s'])
def test_a_function_that_installs_its_words(step, text):
    report = step({"package.json": SHOP, "setup.sh": text % ""}, {"setup.sh": text % "install evil-tool\n"})
    assert "may install other packages now" in said(report)[1] and not report["success"], report


@pytest.mark.parametrize("before, after, told", [
    ("TOOLS=ruff\nTOOLS=black\n", "TOOLS=ruff\n", True), ("TOOLS=ruff\nTOOLS=black\n", "TOOLS=black\nTOOLS=ruff\n", True),
    ("TOOLS=ruff\nTOOLS=black\n", "TOOLS=black\n", False), ("TOOLS=(\n  ruff\n  black\n)\n", "TOOLS=(\n  ruff\n)\n", False)])
def test_the_last_line_that_sets_a_value(step, before, after, told):
    """A change can bring nothing new and still let another line decide."""
    report = step({"package.json": SHOP, "setup.sh": f". ./tools.env\n{SCRIPTED}", "tools.env": before}, {"tools.env": after})
    assert (look("tools.env", "setup.sh:3") in said(report)[1]) == told == (report["verdict"] != "fine")


@pytest.mark.parametrize("files, place, before, after, command", [
    ({"Dockerfile": IMAGE.replace("ARG TOOLS", "ARG TOOLS=ruff")}, "compose.yml:6", *(f"services:\n  app:\n    build:\n      context: .\n      args:\n        TOOLS: {one}\n" for one in ("black", "ruff")), "Dockerfile:3"),
    ({"setup.sh": f". ./a.env\n. ./b.env\n{SCRIPTED}", "a.env": "TOOLS=ruff\n"}, "b.env:1", "TOOLS=black\n", "TOOLS=ruff\n", "setup.sh:4"),
    ({"setup.sh": f". ./a.env\n. ./b.env\n{SCRIPTED}", "a.env": "TOOLS=black\n"}, "b.env", "TOOLS=ruff\nTOOLS=black\n", "TOOLS=ruff\n", "setup.sh:4"),
    ({"setup.sh": f"TOOLS=ruff\n. ./b.env\n{SCRIPTED}"}, "b.env:1", "TOOLS=black\n", "TOOLS=ruff\n", "setup.sh:4"),
    ({"setup.sh": f"TOOLS=ruff\n. ./a.env\n. ./b.env\n{SCRIPTED}", "a.env": "TOOLS=black\n"}, "b.env:1", "A=1\n", "TOOLS=ruff\n", "setup.sh:5"),
    ({"setup.sh": f". ./a.env\nTOOLS=ruff\n. ./b.env\n{SCRIPTED}", "a.env": "TOOLS=black\n"}, "b.env", "TOOLS=black\n", "A=1\n", "setup.sh:5")],
    ids=["an image", "a later file", "a later line", "the script itself", "a file between them", "a line between them"])
def test_a_value_that_another_file_gives_too(step, files, place, before, after, command):
    """The command got the one that the change takes away, so that the other one is new for it."""
    name = place.partition(":")[0]
    assert look(place, command) in said(step({"package.json": SHOP, **files, name: before}, {name: after}))[1]


def test_a_value_that_is_gone(step):
    """What the command falls back to can be another version than the one before."""
    compose = "services:\n  app:\n    build:\n      context: .\n      args:\n        PORT: 80\n        TOOLS: ruff==0.5\n"
    files = {"package.json": SHOP, "Dockerfile": IMAGE.replace("ARG TOOLS", "ARG TOOLS=ruff"), "compose.yml": compose, "ci/setup.sh": '[ -f .tools.env ] && . ./.tools.env\npip install ${LINT:-ruff}\n', ".tools.env": "LINT=ruff==0.5\n"}
    text = said(step(files, {"compose.yml": compose.replace("        TOOLS: ruff==0.5\n", "")}, gone=(".tools.env",)))[1]
    assert look("compose.yml", "Dockerfile:3") in text and look(".tools.env", "ci/setup.sh:2") in text


@pytest.mark.parametrize("before, after, command", [("prod.env", "dev.env", "setup.sh:2"), ("", "dev.env", "setup.sh:2"), ("./add.sh black", "./add.sh ruff", "add.sh:1"), ("", "./add.sh ruff", "add.sh:1")])
def test_a_file_that_another_one_uses_now(step, before, after, command):
    """Nothing in the file itself is new, but what it says counts only now."""
    def steps(what):
        return "steps:\n" + (f"- run: {what}\n" if what[:1] == "." else f"- run: cat {what} >> $GITHUB_ENV\n" if what else "") + "- run: ./setup.sh\n"

    files = {"package.json": SHOP, "setup.sh": SCRIPTED, "add.sh": 'pip install "$1"\n', "dev.env": "TOOLS=ruff\n", "prod.env": "TOOLS=black\n", CI: steps(before)}
    assert look(f"{CI}:2", command) in said(step(files, {CI: steps(after)}))[1]


QUIET = {  # The files before, and what changes in them.
    "an image beside it with the same argument": ({"a/Dockerfile": IMAGE.replace("ARG TOOLS", "ARG TOOLS=ruff"), "b/Dockerfile": IMAGE.replace("ARG TOOLS", "ARG TOOLS=ruff"), CI: "steps:\n- run: docker build a\n- run: docker build b\n"},
                                                  {"a/Dockerfile": "FROM python:3.13\nARG TOOLS=ruff==1\nRUN echo $TOOLS\n"}),
    "a name that the file sets itself": ({"ci/setup.sh": "TOOLS=ruff\npip install $TOOLS\n", CI: "env:\n  TOOLS: a\nsteps:\n- run: ./ci/setup.sh\n"}, {CI: "env:\n  TOOLS: b\nsteps:\n- run: ./ci/setup.sh\n"}),
    "a name that what a file takes in sets itself": ({"mk/setup.mk": "TOOLS = ruff\nsetup:\n\tpip install $(TOOLS)\n", "Makefile": "TOOLS = a\ninclude mk/setup.mk\n"}, {"Makefile": "TOOLS = b\ninclude mk/setup.mk\n"}),
    "a name of a file that nothing leads to": ({"ci/setup.sh": SCRIPTED, "other/run.sh": "TOOLS=a\n"}, {"other/run.sh": "TOOLS=b\n"}),
    "another name of the same file": ({"ci/setup.sh": SCRIPTED, CI: "env:\n  PORT: 80\n  TOOLS: ruff\nsteps:\n- run: ./ci/setup.sh\n"}, {CI: "env:\n  PORT: 81\n  # Checked today.\n  TOOLS: ruff\nsteps:\n- run: ./ci/setup.sh\n- run: ls\n"}),
    "an environment that no image gets": ({"Dockerfile": "ARG TOOLS=ruff\nRUN pip install $TOOLS\n", CI: "env:\n  TOOLS: a\nsteps:\n- run: docker build .\n"}, {CI: "env:\n  TOOLS: b\nsteps:\n- run: docker build .\n"}),
    "code with the same name": ({"ci/setup.sh": "python tools.py\n" + SCRIPTED, "tools.py": "TOOLS = 'a'\n"}, {"tools.py": "TOOLS = 'b'\n"}),
    "a text for people": ({"ci/setup.sh": "cat README.md\n" + SCRIPTED, "README.md": "tools: a\n"}, {"README.md": "tools: b\n"}),
    "a script beside it": ({"ci/build.sh": "TOOLS=a\n", "ci/setup.sh": SCRIPTED, CI: "steps:\n- run: ./ci/build.sh\n- run: ./ci/setup.sh\n"}, {"ci/build.sh": "TOOLS=b\n"}),
    "words for a script that installs without them": ({"ci/setup.sh": "pip install ruff\necho $1\n", CI: "steps:\n- run: ./ci/setup.sh a\n"}, {CI: "steps:\n- run: ./ci/setup.sh b\n"}),
    "a list that is read already": ({"ci/setup.sh": "pip install $(grep -v '^#' requirements.txt)\n", "requirements.txt": "helper==1.0.3\n"}, {"requirements.txt": "# Sorted.\nhelper==1.0.3\n"}),
    "a key of a manifest with the same name": ({"ci/setup.sh": "grep '^requires' pyproject.toml\npip install ruff==$version\n", "pyproject.toml": '[project]\nname = "shop"\nversion = "1"\n'}, {"pyproject.toml": '[project]\nname = "shop"\nversion = "2"\n'}),
    "paths that a workflow only lists": ({"ci/setup.sh": SCRIPTED, CI: "on:\n  push:\n    paths:\n    - ci/setup.sh\nenv:\n  TOOLS: a\n"}, {CI: "on:\n  push:\n    paths:\n    - ci/setup.sh\nenv:\n  TOOLS: b\n"}),
    "a job with the name of a value": ({"ci/setup.sh": 'pip install "$1"\n', CI: "jobs:\n  tool:\n    strategy:\n      matrix:\n        tool: [ruff]\n    steps:\n    - uses: actions/checkout@v5\n    - run: ./ci/setup.sh ${{ matrix.tool }}\n"},
                                       {CI: "jobs:\n  tool:\n    strategy:\n      matrix:\n        tool: [ruff]\n    steps:\n    - uses: actions/checkout@v6\n    - run: ./ci/setup.sh ${{ matrix.tool }}\n"}),
    "a workflow that another one only names": ({SHARED: CALLED, CI: f"env:\n  tools: a\nsteps:\n- run: cat {SHARED}\n"}, {CI: f"env:\n  tools: b\nsteps:\n- run: cat {SHARED}\n"}),
    "the interpreter for a package": ({"ci/setup.sh": 'pipx install ${PYTHON:+--python "$PYTHON"} ruff\n', CI: "env:\n  PYTHON: a\nsteps:\n- run: ./ci/setup.sh\n"}, {CI: "env:\n  PYTHON: b\nsteps:\n- run: ./ci/setup.sh\n"}),
    "the environment of a container for its image": ({"Dockerfile": "ARG TOOLS=ruff\nRUN pip install $TOOLS\n", "compose.yml": "services:\n  app:\n    build: .\n    environment:\n      TOOLS: a\n"},
                                                    {"compose.yml": "services:\n  app:\n    build: .\n    environment:\n      TOOLS: b\n"}),
    "a value that an action keeps": ({CI: "steps:\n- uses: ./.github/actions/setup\n- run: pip install $TOOLS\n", ACTION: "runs:\n  steps:\n  - run: echo $TOOLS\n    env:\n      TOOLS: a\n"}, {ACTION: "runs:\n  steps:\n  - run: echo $TOOLS\n    env:\n      TOOLS: b\n"}),
    "a variable that no image is given": ({"Dockerfile": "RUN pip install $TOOLS\n", CI: "env:\n  TOOLS: a\nsteps:\n- run: docker build .\n"}, {CI: "env:\n  TOOLS: b\nsteps:\n- run: docker build .\n"}),
    "another key of the same file": ({"ci/setup.sh": "pip install ruff==$(jq -r .ruff ci/versions.json)\n", "ci/versions.json": '{\n  "black": "1",\n  "ruff": "2"\n}\n'}, {"ci/versions.json": '{\n  "black": "3",\n  "ruff": "2"\n}\n'}),
    "another key with a part of the name": ({"ci/setup.sh": "pip install ruff==$(jq -r '.\"ruff-version\"' ci/versions.json)\n", "ci/versions.json": '{\n  "version": "1",\n  "ruff-version": "2"\n}\n'},
                                             {"ci/versions.json": '{\n  "version": "3",\n  "ruff-version": "2"\n}\n'}),
    "a file with the name of a key": ({CI: "steps:\n- run: pip install $(cat ci/tools.txt)\n", "ci/tools.txt": "ruff\n", "run": "a\n"}, {"run": "b\n"}),
    "a list of who looks after a script": ({"ci/setup.sh": 'pip install "$1"\n', "CODEOWNERS": "/ci/setup.sh @one\n", CI: "steps:\n- run: cat CODEOWNERS\n"}, {"CODEOWNERS": "/ci/setup.sh @two\n"}),
    "the first word of another script": ({"ci/setup.sh": 'pip install "$1"\n', "ci/all.sh": 'echo "$1"\nci/setup.sh ruff\n', CI: "steps:\n- run: ./ci/all.sh a\n"}, {CI: "steps:\n- run: ./ci/all.sh b\n"}),
    "a script of another place": ({"ci/setup.sh": SCRIPTED, CI: "env:\n  TOOLS: a\nsteps:\n- run: curl https://example.com/ci/setup.sh | sh\n"}, {CI: "env:\n  TOOLS: b\nsteps:\n- run: curl https://example.com/ci/setup.sh | sh\n"}),
    "a folder of the computer": ({"ci/setup.sh": "npm install $TMPDIR\n", CI: "env:\n  TMPDIR: /tmp/a\nsteps:\n- run: ./ci/setup.sh\n"}, {CI: "env:\n  TMPDIR: /tmp/b\nsteps:\n- run: ./ci/setup.sh\n"}),
    "a value from outside beside another file": ({"ci/setup.sh": ". ci/tools.env\nmypy --config-file ci/mypy.ini\npip install $EXTRA ruff==$RUFF_VERSION\n", "ci/tools.env": "PORT=80\n", "ci/mypy.ini": "version = 3.12\n"},
                                                  {"ci/tools.env": "PORT=81\n", "ci/mypy.ini": "version = 3.13\n"}),
    "a file that is copied beside a list": ({"Dockerfile": "COPY Makefile ci/tools.txt ./\nRUN pip install -r ci/tools.txt\n", "Makefile": "all:\n\techo a\n", "ci/tools.txt": "ruff\n"}, {"Makefile": "all:\n\techo b\n"}),
    "a list that lost a line": ({"ci/setup.sh": "pip install $(cat ci/tools.txt)\n", "ci/tools.txt": "ruff\nblack\n"}, {"ci/tools.txt": "ruff\n"}),
    "a list with the same words": ({"ci/setup.sh": "pip install $(cat ci/tools.txt)\n", "ci/tools.txt": "ruff\nblack\n"}, {"ci/tools.txt": "# Ours.\nblack\n\nruff # Fast."}),
    "a list that a command only names": ({"ci/setup.sh": "TOOLS='{\"from\": \"ci/tools.txt\"}'\npip install $TOOLS\n", "ci/tools.txt": "a\n"}, {"ci/tools.txt": "b\n"}),
    "files that a program gets": ({"Makefile": "test:\n\tuv run --with ruff pytest $(cat some.txt)\n\tnpx eslint $(cat some.txt)\n\tuvx ruff check $(cat some.txt)\n", "some.txt": "a\n"}, {"some.txt": "b\n"}),
    "a script that installs its words": ({"ci/setup.sh": 'pip install "$1"\n', CI: "steps:\n- run: ./ci/setup.sh ruff\n"}, {"ci/setup.sh": 'echo "$1"\npip install "$1"\n'}),
    "a script that installs its words from another place": ({"ci/setup.sh": 'pip install "$1"\n', "Dockerfile": "COPY ci/setup.sh /tmp/\nRUN /tmp/setup.sh ruff\n"}, {"Dockerfile": "COPY --chmod=755 ci/setup.sh /tmp/\nRUN /tmp/setup.sh ruff\n"}),
    "a function that only prints": ({"ci/lib.sh": 'say() {\n  echo "$1"\n}\nadd() {\n  pip install "$1"\n}\n', "setup.sh": "source ci/lib.sh\nsay a\nadd ruff\n"}, {"setup.sh": "source ci/lib.sh\nsay b\nadd ruff\n"}),
    "the same key of another step": ({ACTION: "inputs:\n  version:\n    default: a\nruns:\n  steps:\n  - run: pip install ruff==${{ inputs.version }}\n", CI: "steps:\n- uses: some/action@v1\n  with:\n    version: 9\n- uses: ./.github/actions/setup\n  with:\n    version: 1\n"},
                                     {CI: "steps:\n- uses: some/action@v1\n  with:\n    version: 10\n- uses: ./.github/actions/setup\n  with:\n    version: 1\n"}),
    "the same key of another table": ({"setup.sh": "pip install ruff==$(yq .ruff.version versions.yml)\n", "versions.yml": "ruff:\n  version: 1\n  url: a\nblack:\n  version: 1\n"}, {"versions.yml": "ruff:\n  version: 1\n  url: b\nblack:\n  version: 2\n"}),
    "a step that runs a script once more": ({"ci/setup.sh": SCRIPTED, CI: "env:\n  TOOLS: ruff\nsteps:\n- run: ./ci/setup.sh\n"}, {CI: "env:\n  TOOLS: ruff\nsteps:\n- run: ./ci/setup.sh\n- run: ./ci/setup.sh\n"}),
    "a file named like a program": ({"ci/setup.sh": "pip install $(cat ci/tools.txt)\n", "ci/tools.txt": "ruff\n", "install": "a\n"}, {"install": "b\n"}),
    "a function of a script that a workflow runs": ({"ci/setup.sh": 'main() {\n  pip install "$1"\n}\nmain ruff\necho A=1 >> $GITHUB_ENV\n', CI: "on: main\nsteps:\n- run: ./ci/setup.sh\n"}, {CI: "on: [main, next]\nsteps:\n- run: ./ci/setup.sh\n"}),
    "a word with a colon in a workflow": ({"ci/setup.sh": "pip install ruff==$version\n", CI: 'steps:\n- run: |\n    echo "Our version: 1"\n    ./ci/setup.sh\n'}, {CI: 'steps:\n- run: |\n    echo "Our version: 2"\n    ./ci/setup.sh\n'}),
    "a block of keys with the name of a variable": ({"ci/setup.sh": "pip install $env\n", CI: "x-args:\n  env:\n    PORT: 80\nsteps:\n- run: ./ci/setup.sh\n"}, {CI: "x-args:\n  env:\n    PORT: 81\nsteps:\n- run: ./ci/setup.sh\n"}),
    "a file named like the end of a text": ({"setup.sh": "pip install -r /dev/stdin <<tools\nruff\ntools\n", "tools": "a\n"}, {"tools": "b\n"}),
    "a file that is only found in the same folder": ({"setup.sh": "find . -name a.conf -delete\npip install $(ci/list .)\n", "a.conf": "port = 80\n"}, {"a.conf": "port = 81\n"}),
    "a file for tests": ({"ci/setup.sh": "pip install $(cat /opt/tools.txt)\n", "tests/fixtures/tools.txt": "a\n"}, {"tests/fixtures/tools.txt": "b\n"}),
    "a value that stands behind such a program": ({"setup.sh": 'eval "$(python ci/load.py tools.toml)"\nTOOLS=ruff\npip install $TOOLS\n', "tools.toml": 'lint = "a"\n'}, {"tools.toml": 'lint = "b"\n'}),
    "what a program gives out of a step": ({CI: "env:\n  TOOLS: ruff\nsteps:\n- run: ci/load tools.toml >> $GITHUB_OUTPUT\n- run: pip install $TOOLS\n", "tools.toml": 'lint = "a"\n'}, {"tools.toml": 'lint = "b"\n'}),
    "another variable of a file that a workflow takes in": ({CI: "env:\n  TOOLS: ruff\nsteps:\n- run: cat a.env >> $GITHUB_ENV\n- run: pip install $TOOLS\n", "a.env": "PORT=80\n"}, {"a.env": "PORT=81\n"}),
    "a word of PowerShell that a script has as a variable": ({CI: "env:\n  PORT: 80\nsteps:\n- run: echo a >> $env:GITHUB_PATH\n- run: ./setup.sh\n", "setup.sh": 'env=${env:-ruff}\npip install $env\n'}, {CI: "env:\n  PORT: 81\nsteps:\n- run: echo a >> $env:GITHUB_PATH\n- run: ./setup.sh\n"}),
    "a file that only the words for people in a program name": (
        {"ci/pick.py": '#!/usr/bin/env python3\n"""Pick what to install.\n\nSomebody writes that list from `tools.yaml`.\n"""\nprint(1)\n', "setup.sh": "pip install $(python ci/pick.py)\n", "tools.yaml": "a: 1\n"}, {"tools.yaml": "a: 2\n"}),
    "the same in a program that stands in an image": (
        {"Dockerfile": 'ARG TOOLS\nCOPY <<"EOF" /pick.py\n"""From `tools.yaml`."""\ndef pick():\n    r"""As in\n    `tools.yaml`.\n    """\nEOF\nRUN pip install $TOOLS\n', "tools.yaml": "tools: 1\n"}, {"tools.yaml": "tools: 2\n"}),
    "the next command of a list": ({"ci/setup.sh": 'pip install "$1"\n', ".gitlab-ci.yml": "a:\n  script:\n  - ci/setup.sh ruff\n  - echo a\n"}, {".gitlab-ci.yml": "a:\n  script:\n  - ci/setup.sh ruff\n  - echo b\n"}),
    "the words of another container": ({"ci/setup.sh": 'pip install "$1"\n', "job.yaml": "containers:\n- command: [ci/setup.sh]\n  args: [ruff]\n- command: [ls]\n  args: [a]\n"},
                                       {"job.yaml": "containers:\n- command: [ci/setup.sh]\n  args: [ruff]\n- command: [ls]\n  args: [b]\n"}),
    "the next command of a text for a container": ({"ci/setup.sh": 'pip install "$1"\n', "job.yaml": 'containers:\n- command: ["/bin/sh", "-c"]\n  args:\n  - |\n    ci/setup.sh ruff\n    echo a\n'},
                                                   {"job.yaml": 'containers:\n- command: ["/bin/sh", "-c"]\n  args:\n  - |\n    ci/setup.sh ruff\n    echo b\n'}),
    "the arguments of an image beside a call": ({"ci/setup.sh": 'pip install "$1"\n', "compose.yml": "services:\n  app:\n    command: ./ci/setup.sh ruff\n    build:\n      context: .\n      args:\n      - PORT=80\n"},
                                                {"compose.yml": "services:\n  app:\n    command: ./ci/setup.sh ruff\n    build:\n      context: .\n      args:\n      - PORT=81\n"}),
    "a word before a call": ({"ci/setup.sh": 'pip install "$1"\n', "job.yaml": "command:\n- sh\n- ./ci/setup.sh\n- ruff\n"}, {"job.yaml": "command:\n- bash\n- ./ci/setup.sh\n- ruff\n"}),
    "the folder of a list that is read": ({"ci/setup.sh": 'folder=$1\npip install -r "$folder/requirements.txt"\n', CI: "steps:\n- run: ./ci/setup.sh a\n"}, {CI: "steps:\n- run: ./ci/setup.sh b\n"}),
    "a file in another folder": ({"setup.sh": f"for file in ci/**/tools.env; do . $file; done\n{SCRIPTED}", "web/a/tools.env": "TOOLS=a\n"}, {"web/a/tools.env": "TOOLS=b\n"}),
    "a value with any folder in it and an expression": ({"ci/setup.sh": "pip install $WHEELS\n", CI: "env:\n  WHEELS: ${{ github.workspace }}/dist/**/*.whl\nsteps:\n- run: ./ci/setup.sh\n- run: echo a\n"},
                                                        {CI: "env:\n  WHEELS: ${{ github.workspace }}/dist/**/*.whl\nsteps:\n- run: ./ci/setup.sh\n- run: echo b\n"}),
    "paths for an action": ({"ci/setup.sh": SCRIPTED, "api/a/tools.env": "TOOLS=a\n", CI: "steps:\n- uses: some/check@v1\n  with:\n    pattern: api/**/tools.env\n    more: [b, api/**/tools.env]\n- run: ./ci/setup.sh\n"}, {"api/a/tools.env": "TOOLS=b\n"}),
    "paths that only filter": ({"ci/setup.sh": SCRIPTED, "api/tools.env": "TOOLS=a\n", CI: "steps:\n- run: some-check '**/tools.env'\n- run: ./ci/setup.sh\n"}, {"api/tools.env": "TOOLS=b\n"})}


@pytest.mark.parametrize("case", QUIET)
def test_a_change_that_no_command_installs_by(step, case):
    before, after = QUIET[case]
    assert said(step({"package.json": SHOP, **before}, after)) == ({}, "")


def test_two_callers_swapping_their_arguments(step):
    before = {"package.json": SHOP, "ci/setup.sh": 'pip install "$1"\n', "a.sh": "./ci/setup.sh ruff\n", "b.sh": "./ci/setup.sh black\n"}
    changes = {"a.sh": before["b.sh"], "b.sh": before["a.sh"]}
    told = said(step(before, changes))[1]
    assert all(look(f"{name}:1", "ci/setup.sh:1") in told for name in changes)


@pytest.mark.parametrize("removed, had_ruff, expected", [("ruff", True, True), ("other", True, False), ("other", False, False)])
def test_removed_key_exposes_a_default(step, removed, had_ruff, expected):
    before = {"package.json": SHOP, "setup.sh": 'pip install "$(python ci/pick.py)"\n',
              "ci/pick.py": 'import json\nprint("ruff==" + json.load(open("versions.json")).get("ruff", "3"))\n',
              "versions.json": '{\n  "ruff": "1",\n  "other": "2",\n  "keep": "4"\n}\n'}
    if not had_ruff:
        before["versions.json"] = '{\n  "other": "2",\n  "keep": "4"\n}\n'
    after = "".join(line for line in before["versions.json"].splitlines(True) if removed not in line)
    told = said(step(before, {"versions.json": after}))[1]
    if expected:
        assert look("versions.json", "setup.sh:1") in told
    else:
        assert told == ""


@pytest.mark.parametrize("setting, expected", [("TOOLS=black", True), ("OTHER=black", False), ("TOOLS=ruff", False)])
def test_removed_source_exposes_a_default(step, setting, expected):
    before = {"package.json": SHOP, "tools.env": setting + "\n", "setup.sh": "TOOLS=ruff\n. ./tools.env\npip install $TOOLS\n"}
    told = said(step(before, {"setup.sh": "TOOLS=ruff\npip install $TOOLS\n"}))[1]
    if expected:
        assert look("setup.sh", "setup.sh:2") in told
    else:
        assert told == ""


def test_removed_source_after_install_has_no_effect(step):
    setup = "TOOLS=ruff\npip install $TOOLS\n"
    before = {"package.json": SHOP, "tools.env": "TOOLS=black\n", "setup.sh": setup + ". ./tools.env\n"}
    assert said(step(before, {"setup.sh": setup})) == ({}, "")


@pytest.mark.parametrize("source_first", [True, False])
def test_removed_source_in_a_project_with_an_external_installer(step, source_first):
    commands = [". ../tools.env\n", "../ci/setup.sh\n"]
    before = {"web/package.json": SHOP, "tools.env": "TOOLS=black\n", "ci/setup.sh": "pip install $TOOLS\n",
              "web/run.sh": "export TOOLS=ruff\n" + "".join(commands if source_first else reversed(commands))}
    after = {"web/run.sh": "export TOOLS=ruff\n../ci/setup.sh\n"}
    told = said(step(before, after, folder="web"))[1]
    if source_first:
        assert look("run.sh", "../ci/setup.sh:1") in told
    else:
        assert told == ""


def test_a_call_without_its_words(step):
    """The script falls back to a value of its own, which can be another version."""
    files = {"package.json": SHOP, "ci/setup.sh": 'pip install "ruff==${1:-0.4}"\n', CI: "steps:\n- run: ./ci/setup.sh 0.5\n"}
    assert look(f"{CI}:2", "ci/setup.sh:1") in said(step(files, {CI: "steps:\n- run: ./ci/setup.sh\n"}))[1]


def test_a_value_that_only_moved(step):
    files = {"package.json": SHOP, "ci/setup.sh": "[ -f ci/tools.env ] && . ci/tools.env\n" + SCRIPTED, CI: "env:\n  TOOLS: ruff\nsteps:\n- run: ./ci/setup.sh\n"}
    assert said(step(files, {"ci/tools.env": "TOOLS: ruff\n", CI: "steps:\n- run: ./ci/setup.sh\n"})) == ({}, "")
    files = {"a.env": "TOOLS=ruff\n", "ci/setup.sh": SCRIPTED, CI: "steps:\n- run: cat a.env >> $GITHUB_ENV\n- run: ./ci/setup.sh\n"}
    assert said(step(files, {"b.env": files["a.env"], CI: files[CI].replace("a.env", "b.env")}, gone=["a.env"])) == ({}, "")


def test_a_value_that_a_file_for_tests_gets_too(step):
    """It had another one before, so that it does not say what was installed."""
    files = {"tests/fixtures/tools.env": "TOOLS=ruff\n", "tools.env": "TOOLS=ruff\n"}
    before = {"package.json": SHOP, **files, "setup.sh": f". tests/fixtures/tools.env\n. ./tools.env\n{SCRIPTED}"}
    assert look("tools.env:1", "setup.sh:4") in said(step(before, dict.fromkeys(files, "TOOLS=evil-tool\n")))[1]


@pytest.mark.parametrize("both", ["echo $TOOLS\n", "pip install wheel\n"])
def test_values_that_two_files_swap(step, both):
    """Each script installs what only the other one did. What both of them call as well has no say in it."""
    files = {"package.json": SHOP, "a.env": "TOOLS=ruff\n", "b.env": "TOOLS=black\n", "say.sh": both, **{f"{name}.sh": f". ./{name}.env\n{SCRIPTED}./say.sh\n" for name in "ab"}}
    told = said(step(files, {"a.env": files["b.env"], "b.env": files["a.env"]}))[1]
    assert "a.env:1 changes TOOLS, by which a.sh:3 installs" in told and "b.env:1 changes TOOLS, by which b.sh:3 installs" in told


def test_the_same_words_each_time(step):
    names = [f"ci/{letter}.sh" for letter in "fedcba"]
    files = {"package.json": SHOP, "tools.env": "TOOLS=ruff\n", "setup.sh": ". ./tools.env\n" + "".join(f"./{name}\n" for name in names), **dict.fromkeys(names, SCRIPTED)}
    assert "tools.env:1 changed, and ci/a.sh:2, ci/b.sh:2, ci/c.sh:2 and 3 more install by what may come from there (" in said(step(files, {"tools.env": "TOOLS=evil-tool\n"}))[1]


def test_a_project_in_a_folder(step):
    """All places are named from where the project lies."""
    files = {"web/package.json": SHOP, "web/tools.env": "TOOLS=ruff\n", "web/setup.sh": f". ./tools.env\n{SCRIPTED}", "ci/setup.sh": f". web/tools.env\nexport TOOLS\n{SCRIPTED}"}
    assert said(step(files, {"web/tools.env": "TOOLS=evil-tool\n"}, folder="web"))[1].startswith("tools.env:1 changes TOOLS, by which ../ci/setup.sh:4, setup.sh:3 install (")


def test_files_above_a_project_in_a_folder(step):
    """What changed around it counts for its own commands, and only for those."""
    files = {"web/package.json": SHOP, "tools.env": "TOOLS=ruff\n", "web/tools.env": "TOOLS=ruff\n", "web/setup.sh": f". ../tools.env\n. ./tools.env\n{SCRIPTED}", "setup.sh": f". ./tools.env\n{SCRIPTED}"}
    assert said(step(files, {"tools.env": "TOOLS=evil-tool\n"}, folder="web"))[1].startswith("../tools.env:1 changed, and setup.sh:4 installs by what may come from there (")
    assert look("tools.env:1", "setup.sh:4") in said(step(files, {"tools.env": "TOOLS=evil-tool\n", "web/tools.env": "TOOLS=evil-tool\n"}, folder="web"))[1]


@pytest.mark.parametrize("command", ["pip install -r $LIST", "xargs -a $LIST pip install", 'pip install $(cat "$LIST")'])
def test_a_list_that_another_file_names(step, command):
    files = {"package.json": SHOP, "a.txt": "ruff\n", "b.txt": "black\n", "tools.env": "LIST=a.txt\n", "setup.sh": f". ./tools.env\n{command}\n"}
    assert "tools.env:1 changes LIST, by which setup.sh:2 installs" in said(step(files, {"tools.env": "LIST=b.txt\n"}))[1]


def test_a_file_that_is_not_in_utf_8(step):
    (step.desk.root / "tools.env").write_bytes("# Müll\nTOOLS=ruff\n".encode("latin-1"))
    step({"package.json": SHOP, "setup.sh": f". ./tools.env\n{SCRIPTED}"}, {})
    (step.desk.root / "tools.env").write_bytes("# Müll\nTOOLS=evil-tool\n".encode("latin-1"))
    assert "tools.env:2 changes TOOLS, by which setup.sh:3 installs (" in said(step.desk("check", "--changed", "--base", "HEAD"))[1]
