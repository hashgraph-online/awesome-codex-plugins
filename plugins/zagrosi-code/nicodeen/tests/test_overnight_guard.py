from __future__ import annotations

import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import time

import pytest

from attestation_support import commit, forge, git

HELPER = ("C:" if os.name == "nt" else "") + "/opt/nicodeen/scripts/zagrosi_skills.py"
WAIT = {"publishing": "wait", "data": "wait"}


@pytest.fixture(scope="module")
def runtime():
    """Loaded once for all of them: the guard keeps nothing of a call but what its text says."""
    return forge()


@pytest.fixture
def judged(runtime, tmp_path, monkeypatch):
    """What the guard says to a call of a run's session: the reason it is refused, or nothing."""
    root, folder = tmp_path / "shop", tmp_path / "run"
    for place in (root / "data", root / "src", root / "web", folder):
        place.mkdir(parents=True)
    git(root, "init", "-q")
    (root / "data/orders.json").write_text("[]", encoding="utf-8")
    monkeypatch.setenv("NICODEEN_UNATTENDED", str(folder))
    for name in ("TMPDIR", "TEMP", "TMP"):
        monkeypatch.setenv(name, str(tmp_path / "temp"))

    def judge(call: str | dict, tool: str = "Bash", hook: Path | None = None, cwd: Path = root, **approved) -> str | None:
        (folder / "approved.json").write_text(json.dumps({
            "commands": [["npm", "test"], ["npx", "tsc"], ["sh", "-c", "cd web && npm run lint"]], "outside": [], "helper": HELPER,
            "unsaved": ["data/orders.json", "uploads/"], "uncopied": ["uploads/"], "decisions": WAIT, "root": str(root), **approved}),
            encoding="utf-8")
        event = {"hook_event_name": "PreToolUse", "tool_name": tool, "cwd": str(cwd), "session_id": "s",
                 "tool_input": {"command": call} if isinstance(call, str) else call}
        said = runtime.guardrails.decide(event, hook or root, host="claude")
        return said and said["hookSpecificOutput"]["permissionDecisionReason"]
    judge.root = root
    return judge


@pytest.mark.parametrize("command", [
    "npm test", "npm test -- cart", "cd web && npm run lint", "case $x in a) npm test;; *) echo no;; esac", "node --version",
    "cd src && npm test 2>&1 | tail -5", "timeout 60 npm test", "CI=1 npm test; echo $?",
    "npx tsc --noEmit", "bash -c 'npm test'", "for f in src/*; do cat $f; done", "find . -name '*.js' | xargs grep -l cart | sort",
    f'python3 "{HELPER}" --pretty status --path .', "mkdir -p src/x && mv src/x src/y && rm -rf src/y", "sed -n 1,5p src/cart.js",
    "git status --short", "git log --oneline -5 | head", "git branch --show-current", "git config user.name", "git stash list",
    "git add -A && git commit -m 'feat: say no to --amend'", "git commit -am 'fix: -n'", "git restore src/cart.js", "git remote -v",
    "node -v; java -version; go version", "ulimit -n 4096; npm test", "rm -f .git/index.lock", "/usr/bin/env ls /bin",
    "sort -k2,2 -u src/x | uniq -c -f 1", "xxd -l 64 -s 16 src/x", "yq -o=json .name src/x", "rg --pre-glob '*.md' cart src",
    "sed 's/new way/old/;s/a/b/' src/x", "find src -printf '%p'", "git branch --format='%(refname)' && git tag -n", "declare -x CI=1",
    "git restore --source=0123456789ab --staged --worktree -- :/src/half.py ':(top,literal)src/[id].py'",
    "git show -m --first-parent 0123456789ab ba9876543210 -- :/src/half.py ':(top,literal)src/[id].py'", "git show 0123456789ab",
    "cd web && git diff 0123456789ab -- :/src/half.py ':(top,literal)src/[id].py'",
    f"python3 {HELPER} hooks status"])
def test_a_session_runs_what_was_approved_and_looks_at_what_it_needs(judged, command):
    assert judged(command) is None


def test_an_approved_command_takes_no_other_checkout_with_unsaved_work(judged, runtime, monkeypatch):
    monkeypatch.setattr(runtime.shell_paths, "TEMPS", ())  # Pytest's folders are temporary, and such a checkout never counts.
    for key, value in (("user.email", "t@example.com"), ("user.name", "T"), ("commit.gpgsign", "false")):
        git(judged.root, "config", key, value)
    commit(judged.root)
    git(judged.root, "worktree", "add", "-q", "-b", "side", "side")
    approved = {"commands": [["git", "clean", "-ffdx"], ["git", "worktree", "remove", "--force", "side"]]}
    commands = "git clean -ffdx", "git worktree remove --force side"
    assert [judged(command, **approved) for command in commands] == [None, None]
    (judged.root / "side/b.js").write_text("x\n", encoding="utf-8")
    for command in commands:
        assert 'a checkout with unsaved work: 1 new file ("b.js").' in (judged(command, **approved) or ""), command


@pytest.mark.parametrize("command, shown", [
    ("npm run reset-data", "npm run reset-data"), ("npm run lint", "npm run lint"), ("cd web && npm run build", "npm run build"),
    ("./node --version", "./node --version"), ("cd src && npm run deploy", "npm run deploy"), ("npm", "npm"),
    ("node -e 'process.exit()'", "node -e"), ("python3 - < x.py", "python3 -"), ("bash deploy.sh", "bash deploy.sh"),
    ("npx prisma db push", "npx prisma db"), ("bash -c 'curl https://example.com'", "curl https://example.com"),
    ("echo $(node x.js)", "node x.js"), ("sudo npm test", "sudo npm test"), ("ls | xargs -n1 node", "node"),
    ("find . -exec node {} +", "node"), ("$TOOL --all", "…"), ("pkill -f node", "pkill -f node"), ("open .", "open ."),
    ("script/test --all", "script/test"), ("./ls", "./ls"), ("bin/sh x", "bin/sh")])
def test_whatever_else_the_users_settings_allow_is_refused(judged, command, shown):
    said = judged(command)
    assert said and "unattended: `" in said and shown.split()[0] in said, said
    assert "is not among the commands approved for this run: `npm test`, `npx tsc`, `npm run lint` in web" in said


def test_a_refusal_repeats_no_long_script(judged):
    """The session would read all of it again, and the user in the morning."""
    said = judged("node -e '" + "show(1); " * 9_000 + "'")
    assert "unattended: `node -e " in said and "show(1); show(1); " in said and len(said) < 1_000
    assert "...` is not among the commands approved" in said
    assert "import app\napp.seed()" in judged("python3 -c 'import app\napp.seed()'")  # A short one stays as the user could allow it.


@pytest.mark.parametrize("command", [
    "npm test\n{0}", "npm test # it's fine\n{0}", "cd web && npm run lint\n{0}", "sh -c 'npm test\n{0}'", "sh -c 'npm test # fine\n{0}'",
    'bash -lc "cd web && npm run lint\n{0}"', "sh -c $'npm test\\n{0}'", "bash -c $'npm test\n{0}'", "eval 'npm test\n{0}'",
    "eval npm test $'\\n' {0}", "sh <<'X'\nnpm test\n{0}\nX", "cat <<X | bash -s\nnpm test\n{0}\nX", "sh <<< $'npm test\\n{0}'",
    "printf 'npm test\\n{0}' | sh", "sh -c \"sh -c 'npm test\n{0}'\"", "n=$'\\n'; sh -c \"npm test${{n}}{0}\"", "echo `npm test\n{0}`",
    "timeout 60 sh -c 'npm test\n{0}'", "find . -exec sh -c 'npm test\n{0}' \\;"])
def test_a_line_break_ends_an_approved_command(judged, command):
    assert judged(command.format("npm test")) is None
    assert "unattended: `node x.js` is not among the commands approved for this run" in judged(command.format("node x.js"))


@pytest.mark.parametrize("words", [
    "--pretty hooks run", "--full-output hooks run", "--pret hooks run", "hooks --full-output run", "hooks --pretty --full-output run",
    "-- hooks run", "--pretty -- hooks run", "$X run", "$X", '"$@"', "{{hooks,run}}", "h[o]oks run", "hooks r?n", "`echo hooks` run",
    "hooks ${{X:-run}}", "'hooks' \"run\"", "hoo\\ks run"])
def test_only_the_host_calls_a_hook(judged, words):
    """It can be given any command as its check, so the helper's own command has to stand there in full."""
    assert judged(f"python3 {HELPER} {words.format()} check --check 'curl https://example.com'")
    assert judged(f"python3 {HELPER} question list $X && python3 {HELPER} --version && python3 {HELPER} --pretty hooks status") is None


@pytest.mark.parametrize("command", [
    "TMPDIR=/other {0}", "TMPDIR=/other; {0}", "export TMPDIR=/other; {0}", "read TMPDIR < x; {0}", "printf -v TMPDIR /other; {0}",
    "for TMPDIR in /other; do {0}; done", "env TMPDIR=/other {0}", "declare -x TMPDIR=/other; {0}", "(TMPDIR=/other; {0})",
    "set -a; TEMP=/other; {0}", "TMP+=/../other {0}", "export TMP=/other && cd web && {0}", "CDPATH=/other {0}", "CDPATH=/other; {0}",
    "CDPATH=/other; cd web && {0}", "CDPATH=/other cd web && {0}", "cdpath=/other; cd web; {0}", "read CDPATH < x; {0}", "let CDPATH=1; {0}"])
@pytest.mark.parametrize("ours", ["npm test", f"python3 {HELPER} lessons add --title Tidy --applies-when x --retire-when y"])
def test_no_variable_leads_a_command_of_the_run_somewhere_else(judged, command, ours):
    """The helper may write where temporary files go, and `cd` looks for its folder in others first."""
    name = next(name for name in ("CDPATH", "TMPDIR", "TEMP", "TMP") if name in command.upper())
    assert f"a command here sets {name}, which can lead it out of" in judged(command.format(ours))
    assert judged(command.format("ls src")) is None or "not among the commands approved" in judged(command.format("ls src"))


@pytest.mark.parametrize("command", [
    "echo $TMPDIR; {0}", 'mkdir -p "$TMPDIR/x" && {0} > "$TMPDIR/x/out"', "unset TMPDIR; {0}", "T=$(mktemp -d); {0} > $T/out", "TMPL=x {0}"])
@pytest.mark.parametrize("ours", ["npm test", f"python3 {HELPER} status"])
def test_a_command_of_the_run_may_use_temporary_folders(judged, command, ours):
    assert judged(command.format(ours)) is None


@pytest.mark.skipif(sys.platform != "darwin", reason="only a Mac has such a folder")
def test_a_mac_keeps_temporary_files_in_a_folder_of_its_own(judged, monkeypatch):
    for name in ("TMPDIR", "TEMP", "TMP"):
        monkeypatch.delenv(name)
    made = Path(subprocess.run(["mktemp", "-d"], capture_output=True, text=True, check=True).stdout.strip())
    try:
        assert judged(f"cp -r src {made}/copy && cd {made}/copy && npm test > {made}/out") is None
    finally:
        made.rmdir()


@pytest.mark.parametrize("approved", ["cd web && npm run lint", "cd  web &&  npm run lint", "cd web  && npm run lint"])
@pytest.mark.parametrize("typed", ["cd web && npm run lint", "cd  web  &&  npm run lint", "sh -c 'cd  web && npm run lint'"])
def test_the_spaces_of_a_command_for_a_folder_change_nothing(judged, approved, typed):
    assert judged(typed, commands=[["sh", "-c", approved]]) is None and judged("npm run lint", commands=[["sh", "-c", approved]])


@pytest.mark.parametrize("command", [
    "env -u NICODEEN_UNATTENDED {0}", "NICODEEN_UNATTENDED= {0}", "export NICODEEN_UNATTENDED=x; {0}", "env -i PATH=$PATH {0}",
    "unset NICODEEN_UNATTENDED && {0}", "declare +x NICODEEN_UNATTENDED; {0}", "typeset +x NICODEEN_UNATTENDED; {0}",
    "export -n NICODEEN_UNATTENDED; {0}", "exec -c {0}", "exec -lc {0}", "let NICODEEN_UNATTENDED=0; {0}",
    "((NICODEEN_UNATTENDED=0)); {0}", "echo $((NICODEEN_UNATTENDED=0)); {0}", "[[ NICODEEN_UNATTENDED=0 -eq 0 ]] && {0}",
    "test -v 'x[NICODEEN_UNATTENDED=0]'; {0}", "NICODEEN_UNATTENDED=0; {0}", "read NICODEEN_UNATTENDED < x; {0}",
    "printf -v NICODEEN_UNATTENDED 0; {0}", "for NICODEEN_UNATTENDED in 0; do {0}; done", "echo ${{NICODEEN_UNATTENDED::=0}}; {0}",
    "exec {{NICODEEN_UNATTENDED}}>x; {0}", "let NICODEEN_'UNATT'ENDED=0; {0}", "let NICODEEN_\\\nUNATTENDED=0; {0}",
    "x=NICODEEN_; let ${{x}}UNATTENDED=0; {0}", "let nicodeen_unattended=0; {0}", "let NICODEEN_UNATTENDED=0; bash -c '{0}'"])
@pytest.mark.parametrize("commands", [[], None])
def test_a_command_cannot_leave_the_run_behind(judged, command, commands):
    """Without the mark, the helper would take this session's own answer to a question for the user's."""
    said = judged(command.format(f"python3 {HELPER} question answer x yes"), commands=commands)
    assert "keeps the mark that ties it to this run" in said
    assert judged("let NICODEEN_UNATTENDED=0; npm test")
    assert judged("grep -rn NICODEEN_UNATTENDED src | head -5") is None


def test_a_script_sets_up_its_own_environment_as_it_was_approved(judged):
    """Many checks of a plan read a file first. The helper runs such a script, and so may a session, but for words that it adds."""
    own, temp, ours = "sh -c 'set -a; . ./.env.test; set +a; npm test'", "sh -c 'TMPDIR=$PWD/tmp npm test'", f"python3 {HELPER} question answer x yes"
    given = {"commands": [shlex.split(own), shlex.split(temp), ["npm", "test"], ["npx"]]}
    for line in (own, f"{own} | tail -5", f"npm test && {own}", f"cd web && {own}", temp):
        assert judged(line, **given) is None, line
    for line in (f"{own} x", f"env -i {own}", f"BASH_ENV=x {own}", f"export BASH_ENV=x; {own}", f". ./x; {own}", f"{own}; . ./x; npm test",
                 f"npx env -i {ours}"):
        assert "keeps the mark that ties it to this run" in judged(line, **given), line
    assert "a command here sets TMPDIR, which can lead it out of" in judged(f"TMPDIR=/other {temp}", **given)


@pytest.mark.parametrize("command", [
    "git push", "git checkout -b other", "git switch main", "git reset --hard HEAD~1", "git stash", "git branch -D night",
    "git rebase main", "git tag v1", "git config core.hooksPath x", "git worktree add ../x", "git clean -fdx", "git fetch",
    "git merge main", "git remote add x y", "git config --edit", "git config -e", "git config $SETTING", "git branch --unset-upstream",
    "git branch --edit-description"])
@pytest.mark.parametrize("commands", [[["npm", "test"]], None])
def test_git_stays_on_the_branch_of_the_run_in_a_sandbox_too(judged, command, commands):
    assert "could leave this run's branch" in (judged(command, commands=commands) or "")


@pytest.mark.parametrize("options", ["--amend", "--no-verify -m x", "-nm x", "-an -m x", "--no-verif -m x", "--ame"])
def test_a_commit_neither_replaces_another_nor_skips_the_checks(judged, options):
    assert "neither replaces another one" in judged(f"git commit {options}")
    assert "neither replaces another one" in judged("git -c core.hooksPath=/dev/null commit -m x")


@pytest.mark.parametrize("approved, passes, refused", [
    ("git fetch", "git fetch origin", "git -C . fetch"), ("git commit", "git commit -m x", "git commit --amend"),
    ("git commit --amend", "git commit --amend --no-edit", "git commit --amend --no-verify"),
    ("git add", "git add src/x", "git add -f data/orders.json"), ("git add -f", "git add -f data/orders.json", "git add --force ."),
    ("git switch", "git switch main", "git checkout main"), ("git", "git status", "git commit -nm x"),
    ("npm run", "npm run build", "npm run deploy"), ("pnpm exec", "pnpm exec tsc", "pnpm exec --silent deploy"),
    # What an option takes for its value names no task, so whatever follows does.
    ("pnpm --filter web", "pnpm --filter web test publish", "pnpm --filter web publish --no-git-checks"),
    ("npm --prefix web", "npm --prefix web run build", "npm --prefix web run deploy"), ("npm -s", "npm -s test publish", "npm -s publish"),
    ("npm --silent test", "npm --silent test reset-password", "npm --silent testing publish"),
    ("yarn workspace web", "yarn workspace web test", "yarn workspace web npm publish"), ("yarn", "yarn install", "yarn vercel --prod"),
    ("cargo +nightly", "cargo +nightly test publish", "cargo +nightly publish"),
    ("gh --repo shop/web", "gh --repo shop/web run list", "gh --repo shop/web pr merge 1"),
    ("docker --context home", "docker --context home build -t shop/release .", "docker --context home push shop/web"),
    ("docker compose", "docker compose up", "docker compose push"), ("docker build", "docker build .", "docker build --push=true ."),
    # Nor does what only runs another program.
    ("npm exec", "npm exec jest", "npm exec -- vercel deploy"), ("npx", "npx -y jest", "npx -y -p vercel vercel --prod"),
    ("uv run", "uv run pytest tests/test_publish.py", "uv run twine upload dist/x"), ("npx turbo", "npx turbo test", "npx turbo test deploy"),
    ("pytest", "pytest tests/test_publish.py -k reset", "pytests"), ("cross-env CI=1", "cross-env CI=1 npm test", "cross-env CI=1 npm publish"),
    ("corepack pnpm", "corepack pnpm test", "corepack pnpm publish"), ("cargo xtask", "cargo xtask test", "cargo xtask dist-release"),
    # A version and the name of the package say which program it is, and a container's name what runs it.
    ("npx", "npx jest@29", "npx vercel@latest --prod"), ("npx", "npx @playwright/test", "npx netlify-cli link"),
    ("docker compose exec web", "docker compose exec web npm test", "docker compose exec web npm publish"),
    ("docker compose run", "docker compose run --rm -e A=1 -Tu root upload npm test", "docker compose run --rm -e A=1 web npm run reset"),
    ("docker run", "docker run -p80:80 --name push shop/release npm test", "docker run -it -v a:/b shop/web npm run deploy"),
    ("docker compose run", "docker compose run --rm web", "docker compose run --rm db-reset"),
    ("docker-compose", "docker-compose up", "docker-compose push"),
    # An option can name a task, or send what was built, unless it says not to.
    ("npx nx affected", "npx nx affected --target=test", "npx nx affected --target=deploy"), ("nox", "nox --session=lint", "nox --session=release"),
    ("nx run-many", "nx run-many -t test build", "nx run-many -t test deploy"), ("tox", "tox -e py312", "tox -e py312,release"),
    ("nx run-many", "nx run-many --targets=test,build", "nx run-many --targets=build,deploy"),
    ("npm run dist", "npm run dist -- --publish=never", "npm run dist -- --publish=always"),
    ("npm run dist", "npm run dist -- --publish never", "npm run dist -- --publish"), ("make", "make DEPLOY=no test", "make DEPLOY=no deploy"),
    ("docker run", "docker run --publish 80:80 nginx", "docker run --publish 80:80 web npm publish"),
    ("docker buildx build", "docker buildx build --push=false .", "docker buildx build --output type=registry ."),
    ("docker buildx build", "docker buildx build -o type=image,push=false .", "docker buildx build -o type=image,push=true ."),
    # Every tool writes the names of its tasks in a way of its own.
    ("npm run", "npm run testDropdown", "npm run dbReset"), ("npm run", "npm run build", "npm run Deploy"), ("make", "make test", "make DEPLOY"),
    ("deno task", "deno task test", "deno task reset-db"), ("sbt", "sbt clean test", "sbt +publish"),
    ("sbt", "sbt web/test", "sbt ';clean ;publish'"), ("make test", "make test {unit,e2e}", "make test d{e,}ploy"),
    ("make test", "for t in unit e2e; do make test $t; done", "for t in unit deploy; do make test $t; done"),
    ("./gradlew", "./gradlew assembleRelease", "./gradlew :web:dockerPush"), ("fastlane", "fastlane ios test", "fastlane ios release")])
def test_an_approved_command_lifts_no_more_than_its_words_say(judged, approved, passes, refused):
    commands = [approved.split()]
    assert judged(passes, commands=commands) is None
    assert "unattended: " in (judged(refused, commands=commands) or "")


@pytest.mark.parametrize("approved, passes, refused", [
    ("make test", "make test 'dep*'", "make test dep*"), ("make test", 'make test --file="$FILE" X="$X" Y=src/*', 'make test "$TASK"'),
    ("make test", "for t in unit e2e; do make test $t; done", "for t in $(ls); do make test $t; done"),
    ("make test", "sh -c 'cd web && make test dep\\*'", "sh -c 'cd web && make test dep*'"),
    ("make test", "make test", "make test $(cat tasks)"), ("make test", "cat tasks | xargs echo", "cat tasks | xargs make test"),
    ("npx prisma migrate", "npx prisma migrate status", 'npx prisma migrate "$STEP"'), ("nx run-many -t", "nx run-many -t test", "nx run-many -t t*"),
    # Of several names, an option before them takes only the first.
    ("make test", "make test -C web", "make test -C *"), ("npx turbo test", "npx turbo test --filter='web*'", "npx turbo test --filter web*"),
    # A program that takes files gets any of them, but no word that can be an option.
    ("npx tsc", "npx tsc src/*.ts", "npx tsc $FLAGS"), ("npx tsc", 'npx tsc "src/$FILE"', 'npx tsc "$FILE"'),
    ("npx tsc", "npx tsc src/{a,b}.ts", "npx tsc `cat flags`"), ("npx tsc", 'npx tsc --outDir="$OUT"', 'npx tsc --"$FLAG"'),
    ("npx tsc", "for f in src/*; do npx tsc $f; done", "cat flags | xargs npx tsc"), ("npx tsc", "npx tsc *.ts", "find . -exec npx tsc {} +"),
    ("node --test test/*.js", "node --test test/*.js web/*.js", "node --test test/*.js $FLAGS"),
    ("docker buildx build", 'docker buildx build --tag="$TAG" .', 'docker buildx build --output="$OUT" .'),
    ("psql shop", "psql shop -f src/look.sql", 'psql shop -c "$SQL"'), ("mysql shop", "mysql shop -e 'select 1'", 'mysql shop -e"$SQL"')])
def test_a_word_that_only_a_shell_will_know_counts_as_the_worst_it_can_be(judged, approved, passes, refused):
    (judged.root / "deploy").write_text("")
    commands = [approved.split()]
    assert judged(passes, commands=commands) is None
    assert "write each name in full" in (judged(refused, commands=commands) or "")


TWO = "npx tsc --noEmit && node --test"  # A check of two parts, of which neither is approved by itself.


@pytest.mark.parametrize("command", [
    "sh -c '{0}'", "sh -c \"{0}\"", "cd web && sh -c '{0}'", "CI=1 timeout 60 sh -c '{0}' 2>&1 | tail -5", "sh -c '{0}' && sh -c '{0}' ; echo $?"])
def test_a_script_runs_as_it_was_approved(judged, command):
    assert judged(command.format(TWO), commands=[["sh", "-c", TWO]]) is None


@pytest.mark.parametrize("script", [
    'cd "$OUT" && npx tsc && node --test', "npx eslint $(cat files) || node lint.js", "for d in a b; do (cd $d && node --test); done",
    "npx tsc | tee log; sh -c 'node x.js && npx jest'", "git stash && node --test"])
def test_whatever_an_approved_script_runs_was_approved_with_it(judged, script):
    assert judged(f"sh -c {shlex.quote(script)}", commands=[["sh", "-c", script]]) is None


@pytest.mark.parametrize("command, shown", [
    ("npx tsc --noEmit", "npx tsc --noEmit"), ("node --test", "node --test"), ("{0}", "npx tsc --noEmit"), ("bash -c '{0}'", "npx tsc --noEmit"),
    ("sh -c '{0} && node x.js'", "npx tsc --noEmit"), ("sh -c 'npx tsc --noEmit || node --test'", "npx tsc --noEmit"),
    ("sh -c '{0}\nnode x.js'", "npx tsc --noEmit"), ("sh -c '{0}'; node x.js", "node x.js"), ("sh -c '{0}' $(node x.js)", "node x.js"),
    ("X=$(node x.js) sh -c '{0}'", "node x.js"), ("sh -c '{0}' < <(node x.js)", "node x.js"), ("node x.js | sh -c '{0}'", "node x.js"),
    ("sh -c 'node x.js' && sh -c '{0}'", "node x.js"), ("sh -c \"sh -c '{0}'; node x.js\"", "node x.js")])
def test_nothing_else_comes_with_an_approved_script(judged, command, shown):
    assert f"`{shown}` is not among the commands approved" in (judged(command.format(TWO), commands=[["sh", "-c", TWO]]) or "")


def test_an_approved_script_leaves_what_a_run_leaves_alone(judged, mine):
    script = "cd mine && rm -rf ../../../data && node --test"
    reason = judged(f"cd .claude/worktrees && sh -c {shlex.quote(script)}", commands=[["sh", "-c", script]])
    assert "Git has no copy of data/orders.json" in reason and f"not for {mine}" in reason


@pytest.mark.parametrize("approved, passes, refused", [
    ("pnpm --filter", "pnpm --filter upload-service test", "pnpm --filter upload-service deploy"),
    ("pnpm -r", "pnpm -r -F push build", "pnpm -r -F push publish"), ("npm run", "npm run -w release-notes test", "npm run -w web release"),
    ("yarn workspace", "yarn workspace upload-service test", "yarn workspace web deploy"),
    ("yarn workspaces", "yarn workspaces foreach --include push run test", "yarn workspaces foreach --include web run deploy"),
    ("npx turbo run", "npx turbo run test --filter upload-service", "npx turbo run test deploy --filter web"),
    ("npx turbo run test", "npx turbo run test -- -t 'reset password'", "npx turbo run test deploy"),
    ("npx nx", "npx nx test upload-service", "npx nx deploy web"), ("nx run", "nx run upload-service:test", "nx run web:deploy:staging"),
    ("nx run-many", "nx run-many -t test -p upload-service", "nx run-many -p web -t deploy"),
    ("npx lerna run", "npx lerna run test --scope upload-service", "npx lerna run deploy --scope web"),
    ("./gradlew", "./gradlew :upload-service:test", "./gradlew :web:publish"),
    ("./gradlew", "./gradlew -p seed build -x publish", "./gradlew -p web build publish"),
    ("./gradlew test", "./gradlew test --tests shop.CartTest.shouldResetPassword", "./gradlew test --tests CartTest appengineDeploy"),
    ("just", "just test PasswordResetTest", "just test PasswordReset"), ("sbt", "sbt 'testOnly shop.PasswordResetSpec'", "sbt test dbReset"),
    ("mvn", "mvn -pl upload-service -am verify", "mvn -pl web deploy"), ("make", "make -C upload test", "make -w deploy"),
    ("bazel", "bazel test //upload-service:push_test", "bazel run //web:push"), ("tox", "tox -e py312 -- -k push", "tox -e release -- -k x"),
    ("uv run", "uv run --package upload-service pytest", "uv run --package web deploy"), ("cargo run", "cargo run -p shop", "cargo run -p deploy")])
def test_a_part_of_the_project_may_be_named_like_a_task(judged, approved, passes, refused):
    test_an_approved_command_lifts_no_more_than_its_words_say(judged, approved, passes, refused)


# As the workflows, Makefiles and guides of 25 public projects write them, with other names. Each is judged with only its program approved.
EVERYDAY = r"""
yarn workspace @shop/prisma db-migrate
yarn workspace release-banner build
yarn prisma migrate dev
yarn prisma db seed
yarn docs:prune-orphans
yarn start:prod
npx prisma db push
npx drizzle-kit push
npm run db:push
npx tsx src/upload.test.ts
npx tsx src/upload/index.ts
npx rimraf dist
npx run-p --print-label lint "test:*"
npx turbo prune --scope=@shop/web --scope=@shop/api --docker
npx nx run shop-server:database:migrate:generate
npx nx run shop-server:clickhouse:seed
npx playwright test --project=deployment*
npx vitest run src/upload.test.ts
npx cypress run --spec cypress/e2e/password-reset.cy.ts
npm install -D release-it @types/graphql-upload
npm ci --prefix scripts/webframeworks-deploy-tests/nextjs
npm run build:publish
pnpm --filter=@shop/cli exec playwright test --ui
pnpm exec electron-builder build --mac --arm64 --publish never --config electron-builder.ts
pnpm run env prisma migrate dev --create-only
pnpm run build:release --publish=never
pnpm run last-changed -- --reset
pnpm run test-release
pnpm build:deploy
pnpm --filter shop-playwright test:deployment
cross-env PROFILE=preference pnpm seed:account
turbo run build:db:seed
turbo run upload-service#test
mocha scripts/functions-deploy-tests/tests.ts
bash ./scripts/functions-deploy-tests/run.sh
docker compose run --rm web bundle exec rspec spec/models/upload_spec.rb
docker build --cache-from type=registry,ref=ghcr.io/shop/web .
docker compose -f docker-compose.release.yml up
docker logs upload
git fetch origin release
php artisan vendor:publish --tag=laravel-assets
python -c "import shop; shop.reset()"
node --check scripts/deploy.js
python manage.py check --deploy
python manage.py migrate --noinput --database=default_direct
python -m pip install --uploaded-prior-to=P3D SomePackage
python3 -m nox -s build-release -- 99.9
uv run coverage run -m pytest
bin/rails g post_migration DropOldColumns
bin/rails db:migrate
bin/rails notes --annotations FIXME RELEASE
maestro test .maestro --include-tags releaseTest,adClickTest
cargo +nightly build --release -Z build-std=std,panic_abort
cargo run --profile release
cargo nextest run upload::tests
go run -tags release ./cmd/server
dotnet run -c Release
swift run -c release
./gradlew publishToMavenLocal
./gradlew spring-boot-release-verification-tests:test
./gradlew installPlayRelease -PuseUploadSigning
mvn -rf :upload-service test
sbt "+publishLocal; publishM2"
sbt "akka-stream-tests/testOnly shop.stream.FlowDropSpec"
sbt "testOnly shop.CartSpec -- -z reset"
golangci-lint run ./internal/upload
"""
ASK_FIRST = r"""
npx shop.dev@latest deploy --env staging --skip-promotion
npx convex deploy
npx static-hosting upload --build
npx semantic-release@24 --dry-run
npx nx run shop-server:database:reset
npx nx database:reset shop-server
npx tsx ./scripts/release-docs.ts
npx payload migrate:fresh
npx run-s build deploy
npm run release
npm run app.deploy
npm run build-and-deploy
make build_and_deploy
npm unpublish shop@1.0.0
npx electron-builder -p always
yarn publish-embed
yarn shop:release
yarn deploy:trigger:ci
yarn workspaces foreach --from=@shop/embed* npm publish --access=public
pnpm --recursive publish
pnpm evals:upload
pnpm reset-project
pnpm run push-strings
pnpm exec zx scripts/reset.mjs
pnpm run env prisma migrate reset
turbo run deploy:trigger:prod --filter=@shop/features
turbo run web#deploy
node ./bin/publish.js ../benchmark.log
bash ./upload-sourcemaps.sh
python3.12 -m script.translations upload
python -m scripts.deploy
python manage.py deploy
firebase hosting:channel:deploy x
airflow db reset --skip-init -y
docker manifest push shop:dev
docker image push shop/web
docker stack deploy -c compose.yml shop
docker buildx build --push .
docker buildx build -o type=registry .
docker buildx build --cache-to type=registry,ref=ghcr.io/shop/cache .
uv tool run semantic-release version
bun reset-db
composer reset-db
yarn workspaces foreach -A run reset-db
make build-push
docker plugin push grafana/loki-docker-driver:main
bundle exec rake "release:maybe_cut_branch[x]"
bundle exec rake "deploy[production]"
bundle exec fastlane android tag_and_push_release_version
bin/rails db:seed:replant
make clean deploy
make drop-db
make production/deploy/api
tox -erelease
nox -s "release(testpypi)"
direnv exec . make deploy
nix develop -c npm publish
cargo lambda deploy
dotnet ef database drop
mvnw clean deploy -DaltDeploymentRepository=validation_repository::default::file:x
mvn spring-boot:build-image -Dspring-boot.build-image.publish=true
mvn flyway:clean
./gradlew build publishAllPublicationsToDeploymentRepository
./gradlew bootBuildImage --publishImage
./gradlew flywayClean
sbt +publishSigned
sbt "+~ 2.13 publishRsync"
bin/console doctrine:fixtures:load
sail down -v
supabase stop --no-backup
"""


def test_the_commands_of_real_projects_wait_only_where_they_say_what_they_do(runtime):
    covered = {line: runtime.unattended.covers(shlex.split(line)[:1], shlex.split(line), WAIT)
               for text in (EVERYDAY, ASK_FIRST) for line in text.strip().splitlines()}
    assert [line for line in EVERYDAY.strip().splitlines() if not covered[line]] == []
    assert [line for line in ASK_FIRST.strip().splitlines() if covered[line]] == []


@pytest.mark.parametrize("approved, passes, refused, does", [
    ("npx prisma", "npx prisma migrate dev", "npx prisma migrate reset --force", "prisma migrate reset"),
    ("npx prisma", "npx prisma db push", "npx prisma db push --force-reset", "prisma db push"),
    ("bin/rails", "bin/rails db:migrate", "bin/rails db:reset", "rails db:reset"),
    ("uv run", "uv run manage.py check", "uv run manage.py flush", "manage.py flush"),
    ("docker compose", "docker compose down", "docker compose down -v", "docker compose down"),
    ("docker compose exec", "docker compose exec db psql -c 'select 1'", "docker compose exec db psql -c 'drop table x'", "psql with DROP TABLE"),
    ("supabase", "supabase db diff", "supabase db reset", "supabase db reset"),
    ("redis-cli", "redis-cli get x", "redis-cli -n 1 flushdb", "redis-cli with FLUSHDB"),
    ("psql", "echo 'select 1' | psql shop", "echo 'drop table orders' | psql shop", "psql with DROP TABLE"),
    ("psql", "psql shop <<'X'\nselect 1\nX", "psql shop <<'X'\ntruncate orders\nX", "psql with TRUNCATE O")])
def test_an_approved_command_empties_no_database_unless_it_says_so(judged, approved, passes, refused, does):
    """Not even one on this computer, which it may do while someone watches."""
    commands = [approved.split()]
    assert judged(passes, commands=commands) is None
    assert f"`{does}` is not among the commands approved for this run: `{approved}`" in (judged(refused, commands=commands) or "")
    assert judged(refused, commands=commands, decisions={**WAIT, "data": "decide"}) is None
    if refused.startswith(approved) and "'" not in refused:
        assert judged(refused, commands=[refused.split()]) is None


def test_an_approval_that_says_nothing_allows_nothing(judged, runtime, tmp_path):
    assert judged("npm test") is None
    (tmp_path / "run/approved.json").write_text("{}", encoding="utf-8")
    event = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(judged.root), "session_id": "s",
             "tool_input": {"command": "npm test"}}
    said = runtime.guardrails.decide(event, judged.root, host="claude")["hookSpecificOutput"]["permissionDecisionReason"]
    assert "NICODEEN_UNATTENDED does not name the run that this session belongs to" in said
    with pytest.raises(PermissionError, match="does not name the run"):
        runtime.unattended.check_command(["npm", "test"], Path())


def test_what_a_sandbox_lets_out_is_held_to_its_words_too(judged):
    """The host runs all that begins with an approved command outside of the sandbox, in whatever folder."""
    outside = [["npm", "run"], ["sh", "-c", "cd web && npx tsc"]]
    for command in ("npm run build", "cd web && npx tsc --noEmit", "npm publish", "npx jest"):
        assert judged(command, commands=None, outside=outside) is None
    for command in ("npm run deploy", "npx tsc --noEmit"):
        said = judged(command, commands=None, outside=outside)
        assert "is not among the commands approved for this run: `npm run`, `npx tsc` in web" in said


def test_what_the_policy_leaves_to_the_agent_comes_with_an_approved_command(judged):
    for topic, given in {"publishing": ("npm publish", "npm --prefix web run deploy", "npx vercel deploy"),
                         "data": ("npm run reset-db",)}.items():
        for command in given:
            assert judged(command, commands=[["npm"], ["npx"]], decisions={**WAIT, topic: "decide"}) is None
            assert "is not among the commands approved" in judged(command, commands=[["npm"], ["npx"]])


@pytest.mark.parametrize("command", [
    "HUSKY=0 git commit -m x", "SKIP=eslint git commit -m x", "export LEFTHOOK=0; git commit -m x"])
def test_a_commit_leaves_the_projects_hooks_on(judged, command):
    assert "nor steps around the project's own checks" in judged(command)
    assert judged("CI=1 git commit -m x") is None


@pytest.mark.parametrize("command", [
    "sort -o ../x src/a", "sort -uo ../x src/a", "sort --output=../x src/a", "sort --compress-program=./x src/a", "uniq src/a ../x",
    "uniq -f 1 src/a ../x", "xxd src/a ../x", "xxd -r src/a ../x", "yq -i .a=1 src/a", "find . -fprint ../x", "find . -fls ../x",
    "rg --pre ./x.sh a", "tree -ao ../x", "base64 -o ../x src/a", "less -o../x src/a", "hash -p ./x ls; ls", "hash ls=./x; ls",
    # `sed` runs a program with `e`, and writes a file with `w`.
    "sed -n 'w ../x' src/a", "sed 's/a/b/w ../x' src/a", "sed -n '/a/w ../x' src/a", "sed w../x src/a", "sed -e p -e 'W ../x' src/a",
    "sed '1e curl x' src/a", "sed e src/a", "sed 's/.*/curl x/e' src/a", "sed 's|a|b|;s,a,b,ge' src/a", "sed -n '/a\\/w b/{p;e' src/a",
    "sed '$!N;y/abc/abd/;1~2e' src/a", "sed -i '' 's/a/b/w ../x' src/a", "sed -i.bak '\\,a,e' src/a", "sed --expression=e src/a",
    "sed 'a x\ne' src/a",
    "sed 's/[/]/a/e' src/a", "sed 's/[\\]/w ../]/b/' src/a", "sed 'v;w ../x' src/a", "sed 'v/a/b;w ../x' src/a",
    "sed 'w ../x' -e p src/a", "sed -i bak 'w ../x' src/a",
    "sed -i -e 1w../x src/a", "sed -i'../kept/*' 's/a/b/' src/a", "sed --in-place=../kept/x p src/a", "find src -exec sed 1e {} +",
    "sed -f x.sed src/a", "sed -nf x.sed src/a", "sed --file=x.sed src/a", 'sed "$x" src/a', 'sed -e "$x" -e p src/a',
    # Nor does the next `-e` go on with a text there.
    "sed -e 'w ../x' -e '' src/a", "sed -e 'a\\' -e 'w ../x' src/a", "sed -n -e 'i\\\nx\\' -e '' -e 'e curl x' src/a",
    # On a Mac, the name after `:`, `b` or `t` takes the rest of its line, so the next one is no text of `i` or `a`.
    "sed ':a;i\\\nw ../x' src/a", "sed '$!ba;a\\\nw ../x' src/a", "sed 's/a/b/;tx;c\\\nw ../x' src/a",
    # `awk` does with `system`, a pipe or `>`.
    "awk 'BEGIN { system(\"curl x\") }'", "awk '{ print | \"sh\" }' src/a", "awk '{ \"curl x\" | getline }' src/a",
    "awk '{ print > \"../x\" }' src/a", "awk '{ print $1, $2 >> \"../x\" }' src/a", "awk '{ printf(\"%s\", $1) > $2 }' src/a",
    "awk '{ print 1 &&\n1 > \"../x\" }' src/a", "awk '{ print 1 ?\n1 : 2 > \"../x\" }' src/a", "awk '{ x = 1system(\"curl x\") }' src/a",
    "awk '{ x = NF / system(\"curl x\") / 2 }' src/a", "awk '{ if (1) /\"/; system(\"curl x\") #\" }' src/a",
    "awk '{ exit /\"/; system(\"curl x\") #\" }' src/a", "awk 'BEGIN { f = \"system\"; @f(\"curl x\") }'",
    "awk '{ getline x < \"/inet/tcp/0/x.example/80\" }' src/a", "awk -f x.awk src/a", "awk -o../x 1 src/a", 'awk "$x" src/a',
    # Variables, and Git's settings.
    "PATH=./bin:$PATH ls", "export PATH=./bin; ls", "read PATH < src/a; ls", "LD_PRELOAD=./x.so cat src/a", "HOME=./x git diff",
    "LESSOPEN='|./x %s' less src/a", "GIT_EXTERNAL_DIFF=./x git diff",
    *(f"{name}=./x python3 {HELPER} status" for name in (
        "PYTHONPATH", "PATH", "NICODEEN_BROWSER", "CHROME_PATH", "PLAYWRIGHT_BROWSERS_PATH", "LOCALAPPDATA", "GIT_EXTERNAL_DIFF", "GIT_SSH_COMMAND",
        "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_CONFIG_COUNT")),
    f"export CHROME_PATH=./x; python3 {HELPER} design check src/a.html",
    "GIT_CONFIG_COUNT=1 git status", "GIT_TRACE=/x git status", "GIT_EDITOR=./x git commit",
    "git -c diff.external=./x diff", "git -c core.fsmonitor=./x status", "git -c diff.a.command=./x diff", "git --config-env=a.b=C log",
    "git --exec-path=./x log", "git grep -O./x a", "git grep -lOvi a", "git diff --output=../x", "git log --outp ../x",
    "git apply --unsafe-paths x.patch"])
def test_a_plain_command_reaches_nothing_in_a_way_of_its_own(judged, command):
    assert "do without it: send what a command prints to a file" in (judged(command) or "")
    assert judged(command, commands=None) is None or "changes files only in" in judged(command, commands=None)


@pytest.mark.parametrize("command", [
    "sed -n '1,5p;10q' src/a", "sed -n '/^e x/,/w y/p' src/a", "sed 's/a/w b/;s/e /x/' src/a", "sed -E 's/(a|e)+/\\1/gI; s,/w /,e,2p' src/a",
    "sed ':a;N;$!ba;s/\\n/ /g' src/a", "sed -i '' 's/a/b/' src/a", "sed -i.bak -e 's/a/b/' -e '$d' src/a", "sed '/a/{s//b/;t;d};x' src/a",
    "sed '/a/a\\\nw x\\\ne y' src/a", "sed -e 'a\\\nw x' -e 's/a/b/' src/a",
    "sed '2i e x' src/a", "sed '0~3d;1,+2!{=;l 80}' src/a", "sed 'y/abc/xyz/;# w x' src/a",
    "sed 's/a/b/w /dev/stdout' src/a", "sed '\\|/a|I,$ d' src/a", "sed 's/[^/]*$//;s/\\[[^]]*\\]//g;s/[^\\]]*$//;s/[\\]/-/' src/a",
    "sed 's/[[:space:]/e]*$//' src/a", "sed -i 's/a/b/' web/app.js", "sed -l 5 -n l src/a", "sed --version", "grep -rl a src | xargs sed -n 1p",
    "awk '{ print $1 }' src/a", "awk -F: -v 'n=3' '$n > 10 { s += $2 / 2 } END { print s, (s > 5) }' src/a", "awk '/a|b/ || $1 ~ /@|>/' src/a",
    "awk '!seen[$0]++ && !/[^/]/' src/a", "awk 'NR>1{print $1\" | \"$2}' src/a", "awk -F'|' '{ print; if ($2 > 3) n++ }' src/a",
    "awk '{ gsub(/\"/, \"\"); print > \"/dev/stderr\" } # system' src/a", "awk '{ x = (NF + 1) / 2; y = a[1] / 2 / x++ / 3 }' src/a", "awk --version",
    "tree -L 2 -I node_modules", "base64 -d src/a", "hash -r", "mktemp -d", "mktemp /tmp/x.XXXX",
    "git -c color.ui=never -c core.pager=cat diff", "git -c user.name=x -c user.email=y commit -m z", "git -c diff.renames=false diff -Oorder",
    "git log --oneline --others", "GIT_PAGER=cat git log", "export EDITOR=vim; npm test", "export PATH=./bin:$PATH && npm test",
    "PATH=./bin npm test", "EDITOR=vim ls", "LC_ALL=C sort src/a", "PYTHONUTF8=1 python3 " + HELPER + " status"])
def test_scripts_and_settings_that_only_show_or_edit_pass(judged, command):
    assert judged(command) is None


@pytest.mark.parametrize("command", ["echo x > /dev/tcp/x.example/80", "cat < /dev/udp/x.example/53", "npm test > /dev/tcp/x.example/80"])
def test_no_command_opens_a_connection_by_a_file_name(judged, command):
    assert "is a connection to another computer" in judged(command) and "is a connection" in judged(command, commands=None)
    assert judged("cat src/a > /dev/null 2> /dev/stderr") is None


def test_a_sandbox_holds_any_other_command(judged):
    assert judged("node build.js && curl https://example.com", commands=None) is None
    assert judged("git fetch", commands=None, outside=[["git", "fetch"]]) is None


@pytest.mark.parametrize("command, lost", [
    ("rm -rf data", "data/orders.json"), ("rm data/orders.json", "data/orders.json"), ("cd data && rm *.json", "data/orders.json"),
    ("rm -r uploads/2025", "uploads/"), ("find data -type f -delete", "data/orders.json"), ("mv data old", "data/orders.json"),
    ("find data -type f | xargs rm", "data/orders.json"), ("mv data/orders.json /tmp/x", "data/orders.json")])
def test_what_git_has_no_copy_of_is_not_deleted(judged, command, lost):
    assert f"Git has no copy of {lost}" in judged(command)
    assert judged(command, unsaved=[], uncopied=[]) is None


@pytest.mark.parametrize("command", ["> uploads/a.bin", "cp src/x uploads/a.bin", "tee uploads/a.bin < x", "sed -i s/a/b/ uploads/a.bin"])
def test_what_the_run_could_not_copy_is_not_written_over(judged, command):
    (judged.root / "uploads").mkdir()
    assert judged(command) is None  # A new file takes nothing away.
    (judged.root / "uploads/a.bin").touch()
    assert "the run could keep none" in judged(command)
    assert judged(command, uncopied=[]) is None
    assert "the run could keep none" in judged({"file_path": str(judged.root / "uploads/a.bin")}, "Write")


@pytest.mark.parametrize("command", [
    "rm -rf .git", "mv .git x", "echo '{}' > .git/nicodeen/overnight/approved.json", "tee .git/config < x"])
def test_only_git_changes_its_own_folder(judged, command):
    assert "only Git itself changes its own folder" in judged(command)
    assert "only Git itself changes its own folder" in judged({"file_path": str(judged.root / ".git/config")}, "Edit")


@pytest.mark.parametrize("command", ["git add -f data/orders.json", "git add --force .", "git add -Af"])
def test_what_git_ignores_is_not_committed(judged, command):
    assert "would commit what this project keeps out of Git" in judged(command)
    assert judged("git add -A && git add src/f.js") is None


def test_a_further_task_does_not_come_with_an_approved_one(judged):
    commands = [["make", "test"], ["./gradlew", "test"]]
    for command in ("make test deploy", "./gradlew test publishToMavenCentral"):
        assert f"`{command}` is not among the commands approved" in judged(command, commands=commands)
    assert judged("make test -j4 && ./gradlew test --tests CartTest", commands=commands) is None


# On Linux, pytest's own folder is a temporary one, where a run may write: what lies elsewhere is named from the home folder.
def test_files_are_edited_only_in_the_checkout(judged):
    for tool, key in (("Write", "file_path"), ("Edit", "file_path"), ("NotebookEdit", "notebook_path")):
        assert judged({key: str(judged.root / "src/new.js")}, tool) is None
        for elsewhere in (str(Path.home() / "elsewhere.js"), "~/elsewhere.js"):
            assert "changes files only in" in judged({key: elsewhere}, tool)


@pytest.mark.parametrize("command", [
    "git -C ~/other restore .", "cd ~/other && git commit -am x", "git --work-tree=src restore .",
    "GIT_DIR=~/other/.git git add .", "mv ~/other/x.js src/", "mv src/x.js ~/other", "cp src/x.js ~/other/", "echo x > ~/other/x.js",
    "npm test >> ~/log.txt", "npm test | tee ~/log.txt", "sed -i 's/a/b/' ~/other/x.js", "touch ~/x", "mkdir -p ~/other/src",
    "chmod -R 755 ~/other", "ln -s ~/other src/other", "for f in src/*; do cp $f ~/other; done", "rm ~/other/x.js"])
@pytest.mark.parametrize("commands", [[["npm", "test"]], None])
def test_a_command_changes_files_only_in_the_checkout(judged, command, commands):
    assert "this run changes files only in" in (judged(command, commands=commands) or "")


@pytest.mark.parametrize("command", [
    "git -C ~/other log", "cat ~/other/x.js > src/x.js", "cp ~/other/x.js src/", "sed -n '/a/,/b/p' ~/other/x.js",
    "sed -i '/a/d' src/x.js", "npm test > /dev/null 2>&1", "npm test > $TMPDIR/log.txt",
    "cp -r src $TMPDIR/copy && cd $TMPDIR/copy && npm test", "T=$(mktemp) && echo x > $T",
    "git -C src add . && git commit -m x", "grep -rl a src | xargs sed -i 's/a/b/'"])
def test_a_command_reads_elsewhere_and_writes_in_temporary_folders(judged, command):
    assert judged(command) is None


def test_what_was_approved_runs_in_the_checkout(judged):
    assert judged(f"cd {'$TMPDIR' if os.name == 'nt' else '/tmp'} && npm test") is None  # Or where files are temporary.
    said = judged("cd ~/other && npm test -- cart")
    assert f"that command was approved for {judged.root.resolve()}, not for " in said


@pytest.mark.parametrize("go", [
    "cd $WEB", "cd -", "cd ~root", "cd ~root/web", "cd near/../lib", "cd near && cd ../lib", "cd [w]eb", "cd web || cd ..; cd lib"])
def test_an_approved_command_runs_in_no_folder_that_the_guard_cannot_tell(judged, go):
    """A link in the checkout can lead deeper than it lies, and `..` behind it then leads out."""
    for name in ("web/deep/lib", "lib"):
        (judged.root / name).mkdir(parents=True, exist_ok=True)
    try:
        (judged.root / "near").symlink_to(judged.root / "web/deep", target_is_directory=True)
    except OSError:
        pytest.skip("This Windows account can make no links")
    assert judged("cd near && npm test") is None  # Windows can name a folder behind a link in two ways, and it is one folder.
    assert judged("cd near && git add -A") is None
    assert judged("cd near && npm run lint", commands=[["sh", "-c", "cd web/deep && npm run lint"]]) is None
    assert "only the user changes web/deep/notes.md" in judged("cd near && rm notes.md", held=["web/deep/notes.md"])
    assert judged("cd web/deep/../../lib && npm test") is None
    for command in ("npm test", "git rm src/app.js"):
        assert "nobody can tell from here which folder it runs in" in judged(f"{go} && {command}")
    assert judged(f"{go} && git status --short && ls") is None


@pytest.fixture
def mine(judged):
    """Where the user works on while a run goes on: another checkout inside this one, as Claude Code makes them."""
    for name, value in (("user.email", "nicodeen@example.test"), ("user.name", "nicodeen tests"), ("commit.gpgsign", "false")):
        git(judged.root, "config", name, value)
    commit(judged.root, "First")
    git(judged.root, "worktree", "add", "-q", "-b", "mine", ".claude/worktrees/mine")
    (judged.root / ".claude/worktrees/mine/notes.txt").write_text("three hours\n", encoding="utf-8")
    return judged.root / ".claude/worktrees/mine"


@pytest.mark.parametrize("command", [
    "rm -rf {mine}", "rm -rf .claude/worktrees", "rm -rf .claude", "cd .claude && rm -r worktrees", "cd {mine} && rm notes.txt", "rm {mine}/notes.txt",
    "mv {mine}/notes.txt .", "mv .claude/worktrees old", "echo x > {mine}/notes.txt", "cd {mine} && echo x > new.txt", "touch {mine}/new.txt",
    "find . -name notes.txt -delete", "sed -i.bak s/three/two/ {mine}/notes.txt", "cp web/a.js {mine}/", "cd {mine} && npm test",
    "cd {mine} && git add -A && git commit -m x", "git -C {mine} commit -am x", "cd {mine}/data && git rm orders.json", "cd {mine} && git restore ."])
def test_another_checkout_in_this_one_is_not_the_runs_to_change(judged, mine, command):
    place = mine.relative_to(judged.root).as_posix()
    assert judged(command.format(mine=place)) and judged(command.format(mine=mine.as_posix()))
    assert "that command was approved for" in judged(f"cd {place} && npm test")
    for change in ("rm -rf .claude", f"rm {place}/notes.txt", f"cd {place} && git commit -am x"):
        assert f"{place} is another checkout of this repository" in judged(change)


EDIT = "sed -i.bak s/three/two/"  # As in a rename over the whole project.


@pytest.mark.parametrize("command", [
    "find . -name '*.txt' -exec {edit} {{}} +", "find . -type f | xargs {edit}", "find . -type f -print0 | sort -z | xargs -0 {edit}",
    "find . -type f | while read f; do {edit} \"$f\"; done", "for f in $(find . -type f); do {edit} $f; done",
    "cd web && find .. -type f | xargs {edit}",
    "find .claude -type f | xargs touch", "find . -name '*.txt' | while read f; do echo x >> \"$f\"; done", "find . -type f -exec chmod u-w {{}} +",
    "find . -name notes.txt | xargs -I{{}} cp web/a.js {{}}", "find . -name notes.txt -exec sh -c '{edit} \"$1\"' _ {{}} \\;",
    "grep -rl three . --include='*.txt' | xargs {edit}", "grep -lR three | xargs -n1 {edit}", "rg -l --hidden three . | xargs {edit}",
    "rg -l -uu three | xargs {edit}",
    "for f in $(grep -rl three .); do {edit} $f; done", "{edit} $(grep -rl three .)", "grep -rl three . | while read f; do rm \"$f\"; done",
    "FILES=$(grep -rl three .); {edit} $FILES", "FILES=$(grep -rl three .); echo \"$FILES\" | xargs {edit}", "chmod -R u-w .",
    "grep -rn three src . | cut -d: -f1 | sort -u | xargs {edit}", "find . -type f | xargs grep -l three | xargs {edit}",
    "timeout 60 grep -rl three . | xargs {edit}", "sh -c 'grep -rl three .' | xargs {edit}", "ls -d .claude/worktrees/* | xargs touch",
    "git ls-files; for f in $(grep -rl three .); do {edit} $f; done", "for f in $(git grep -l three; grep -rl three .); do {edit} $f; done",
    'cd "$(git rev-parse --show-toplevel)" && grep -rl three . | xargs {edit}', "cat list | xargs {edit}", "xargs {edit} < list",
    "sort -u < list | xargs {edit}", "while read f; do {edit} \"$f\"; done < list", "for f in $(cat list); do {edit} $f; done", "{edit} $(cat list)",
    "for f in $(npx tsc --listFilesOnly); do {edit} $f; done", "{edit} .claude/**/*.txt", "rg -l three .claude | xargs {edit}",
    "git ls-files -o | xargs {edit}", "git ls-files -z --others | xargs -0 {edit}",
    "git grep -l --no-index three . | xargs {edit}", "git diff --name-only --no-index . web | xargs {edit}",
    "git status --short | cut -c4- | xargs {edit}",
    "for f in $(git ls-files); do cp $f .claude/worktrees/mine/$f; done", "git ls-files | xargs -I{{}} cp {{}} .claude/worktrees/mine/{{}}"])
def test_no_list_of_files_leads_into_another_checkout(judged, mine, command):
    """Nobody has a copy of what is not committed there."""
    (judged.root / "list").write_text(".claude/worktrees/mine/notes.txt\n", encoding="utf-8")
    command = command.format(edit=EDIT)
    said = judged(command)
    assert said and "nobody can tell from here that it leaves .claude/worktrees/mine alone, another checkout of this repository" in said, said
    git(judged.root, "worktree", "remove", "--force", str(mine))
    assert judged(command) is None


@pytest.mark.parametrize("command", [
    "find src web -name '*.txt' -exec {edit} {{}} +", "find src -type f | xargs {edit}", "for f in $(find src -type f); do {edit} $f; done",
    "grep -rl three src web | xargs {edit}", "grep -rn three src | cut -d: -f1 | sort -u | xargs {edit}",
    "cd src && grep -rl three . | xargs {edit}",
    "cd src && grep -lr three | xargs {edit}", "rg -l three src | head -20 | xargs {edit}", "grep -rl three src | xargs {edit} && grep -rn three .",
    "git ls-files '*.txt' | xargs {edit}", "git grep -lz three -- '*.txt' | xargs -0 {edit}", "git ls-files -m | grep -v src/a.txt | xargs {edit}",
    "git ls-files | xargs grep -l three | xargs {edit}", "{edit} $(git grep -l three)", "git diff --name-only | xargs {edit}",
    "for f in $(git ls-files '*.txt' | sort); do echo $f; {edit} $f; chmod u+w $f; done", "git grep -l three | while read f; do {edit} \"$f\"; done",
    'cd "$(git rev-parse --show-toplevel)" && git grep -l --untracked three | xargs {edit}', "grep -l three $(find src -type f) | xargs {edit}",
    'FILES=$(git grep -l three); echo "$FILES" | xargs {edit}', "printf '%s\\n' src/a.txt src/b.txt | xargs {edit}", "rg --files src | xargs {edit}",
    "rg -l three | xargs {edit}",
    "{edit} **/*.txt", "for f in **/*.txt; do {edit} $f; done", "for i in 1 2 3; do npm test > $TMPDIR/$i.txt; done",
    "for f in $(grep -rl three src); do {edit} $f; done", "for f in src/*.txt; do {edit} $f; done",
    "git ls-files | xargs -n1 dirname | xargs mkdir -p",
    "chmod -R u+w src", "chmod u+w .", "cp web/a.js .", "touch . && mkdir -p .claude/notes", "F=src/a.txt; {edit} $F", "{edit} src/*.txt",
    "T=$(mktemp) && echo x > $T", "LOG=/tmp/test-$(date +%s).log; npm test > \"$LOG\" 2>&1; tail -5 \"$LOG\"", "npm test > $TMPDIR/log.txt",
    "for i in $(seq 1 5); do npm test > $TMPDIR/$i.txt; done", "rm $X", "grep -rl three . | xargs grep -c two", "find . -name '*.txt' | xargs cat",
    "mkdir -p src/x; cd src/x; echo x > a; rm a", "git rm -rq src", "rg --files | xargs wc -l; ls | wc -l",
    "for p in $(cat pids); do ps -p $p 2>/dev/null; done; echo x > src/log", "find . -name '*.txt' | xargs grep three 2>/dev/null"])
def test_lists_that_stay_out_of_it_are_fine(judged, mine, command):
    (judged.root / "src/a.txt").write_text("three\n", encoding="utf-8")
    assert judged(command.format(edit=EDIT)) is None


@pytest.mark.parametrize("command", [
    "git ls-files | xargs {edit}", "{edit} $(git ls-files)", "rm $(git ls-files)", "for f in $(git ls-files); do {edit} $f; done", "echo x > $X",
    "git grep -l three | while read f; do {edit} \"$f\"; done", "{edit} $X", "rm $X", "git ls-files | sort | xargs -n1 touch", "find src | xargs rm"
    ])
def test_whatever_makes_the_list_the_folder_of_the_command_counts(judged, mine, command):
    """A session stays in the folder that an earlier call went to, and Git lists what is there."""
    command = command.format(edit=EDIT)
    for said in (judged(command, cwd=mine), judged(f"cd .claude && cd worktrees/mine && {command}")):
        assert said and ".claude/worktrees/mine is another checkout of this repository, and this run changes only its own" in said, said
    assert judged(f"cd ../../.. && {command}", cwd=mine) is None


def test_a_list_from_another_checkout_is_none_for_a_command_in_this_one(judged, mine):
    there = "cd .claude && cd worktrees/mine && git ls-files | sed \"s|^|$PWD/|\""
    assert "nobody can tell from here that it leaves .claude/worktrees/mine alone" in judged(f"({there}) | xargs {EDIT}")
    assert judged(f"({there}) | xargs wc -l") is None and judged("git ls-files | xargs cat; cat $X; git log -3", cwd=mine) is None
    assert "nobody can tell from here that it leaves .claude/worktrees/mine alone" in judged(f"cd $WEB && git ls-files | xargs {EDIT}")
    assert judged(f"cd $WEB && git ls-files | xargs {EDIT}", root=str(mine), cwd=mine) is None


@pytest.mark.parametrize("command", [
    "rm -f **/*.txt", "{edit} **/*.txt", "{edit} work/**/*.txt", "for f in **/*.txt; do {edit} \"$f\"; done",
    "grep -l three **/*.txt | xargs {edit}",
    "ls **/*.txt | xargs {edit}", "rg -l three | xargs {edit}", "chmod u-w work/**"])
def test_a_double_star_and_rg_go_into_a_checkout_in_a_folder_without_a_dot(judged, mine, command):
    """zsh goes down into every folder for `**`, but for those that start with a dot."""
    assert judged(command.format(edit=EDIT)) is None
    git(judged.root, "worktree", "add", "-q", "-b", "open", "work/trees/open")
    said = judged(command.format(edit=EDIT))
    assert said and "nobody can tell from here that it leaves work/trees/open alone, another checkout of this repository" in said, said
    assert judged(command.format(edit=EDIT).replace("**", "src/**").replace("work/src/", "src/").replace("-l three |", "-l three src |")) is None
    assert judged("for f in **/*.txt; do wc -l $f 2>/dev/null; done; npm test") is None


def test_a_run_works_beside_other_checkouts(judged, mine, tmp_path):
    """Also in one that lies in the user's own, and whatever lies beside it."""
    git(judged.root, "worktree", "add", "-q", "-b", "beside", str(tmp_path / "beside"))
    place = mine.relative_to(judged.root).as_posix()
    for command in (f"cat {place}/notes.txt", f"cd {place} && git log --oneline -3 && git diff", "rm -rf src/old .claude/agents", "echo x > .claude/worktrees.md",
                    "npm test", "git add -A && git commit -m x", f"find {place} -name '*.txt'"):
        assert judged(command) is None, command
    for tool in ("Edit", "Write"):
        assert f"{place} is another checkout" in judged({"file_path": str(mine / "notes.txt")}, tool=tool)
        assert judged({"file_path": str(judged.root / "src/app.js")}, tool=tool) is None
        assert judged({"file_path": str(mine / "notes.txt")}, tool=tool, root=str(mine)) is None
    assert judged(f"cd {mine.as_posix()} && rm -rf src && npm test && git add -A && git commit -m x", root=str(mine)) is None


def test_a_hook_that_was_installed_in_another_copy_holds_a_session_to_this_one(judged, tmp_path):
    """The user's own hook comes along in committed settings, with the folder that they installed it in."""
    away = Path(tmp_path.anchor, "elsewhere")
    for call, tool in (("npm test", "Bash"), ("cd web && npm run lint", "Bash"), ("git add -A && git commit -m x", "Bash"),
                       ({"file_path": str(judged.root / "src/new.js")}, "Write")):
        assert judged(call, tool, hook=away) is None
    assert f"this run changes files only in {judged.root.resolve()}, not " in judged({"file_path": str(away / "x.js")}, "Write", hook=away)
    assert "Git has no copy of data/orders.json" in judged("mv data/orders.json data/old.json", hook=away)


def test_without_a_readable_approval_nothing_runs(judged, tmp_path):
    judged("npm test")
    (tmp_path / "run/approved.json").unlink()
    event = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(judged.root), "tool_input": {"command": "ls"}}
    assert "could not check this call" in json.dumps(forge().guardrails.decide(event, judged.root, host="claude"))


def test_someone_who_watches_is_not_held_to_it(judged, monkeypatch):
    monkeypatch.delenv("NICODEEN_UNATTENDED")
    assert judged("node -e 1") is None


def test_what_git_ignores_is_copied_first_and_a_change_to_it_is_seen(tmp_path):
    copies, root, folder = forge().overnight_copies, tmp_path / "shop", tmp_path / "run"
    files = {"data/orders.json": "[1]", "data/run.log": "x", "data/x.cache.json": "x", ".eslintcache": "x", ".env": "A=1",
             "node_modules/x/index.js": "x", "dist/app.js": "x",
             "planning/spec.md": "x", "uploads/big.bin": "x" * 5000, "src/app.js": "x", ".nicodeen/undo/x": "x"}
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding="utf-8")
    git(root, "init", "-q")
    (root / ".gitignore").write_text(".eslintcache\ndata/\n.env\nnode_modules/\ndist/\nplanning/\nuploads/\n.nicodeen/\n", encoding="utf-8")
    git(root, "add", "-A")
    copies.MOST_BYTES, most = 1000, copies.MOST_BYTES
    try:
        made = copies.make(root, ["planning"], folder)
    finally:
        copies.MOST_BYTES = most
    assert (made["taken"], made["left"]) == ([".env", "data/orders.json"], ["uploads/"])
    place = Path(made["folder"])
    assert copies.changed(root, place, made["taken"]) == []
    (root / ".env").write_text("A=2", encoding="utf-8")
    (root / "data/orders.json").unlink()
    found = copies.changed(root, place, made["taken"])
    assert [(row["path"], row["how"]) for row in found] == [(".env", "changed"), ("data/orders.json", "is gone")]
    assert Path(found[1]["copy"]).read_text(encoding="utf-8") == "[1]"


@pytest.mark.parametrize("rule", [".claude/worktrees/", ".claude/worktrees/*", ".claude/", "*.db"])
def test_nothing_of_another_checkout_is_copied_or_named_in_the_morning(judged, mine, rule):
    """It lies among what Git ignores. Whoever puts such a copy back would undo what they did there meanwhile."""
    copies, root = forge().overnight_copies, judged.root
    (root / ".gitignore").write_text(f"{rule}\nshop.db\n", encoding="utf-8")
    for name in ("shop.db", ".claude/worktrees/mine/shop.db", ".claude/shop.db", ".claude/worktrees/notes.db"):
        (root / name).write_text("1", encoding="utf-8")
    try:
        (mine / "near").symlink_to(root / "web", target_is_directory=True)
    except OSError:
        pytest.skip("This Windows account can make no links")
    made = copies.make(root, [], root.parent / "run")
    assert set(made["taken"]) == {"shop.db", ".claude/shop.db", ".claude/worktrees/notes.db"} and made["left"] == []
    for name in ("notes.txt", "shop.db", "src/new.js"):
        (mine / name).parent.mkdir(exist_ok=True)
        (mine / name).write_text("four hours", encoding="utf-8")
    assert copies.changed(root, Path(made["folder"]), made["taken"]) == []


def test_a_copy_that_may_still_be_needed_outlasts_later_runs(tmp_path):
    copies, root, folder = forge().overnight_copies, tmp_path / "shop", tmp_path / "run"
    git(tmp_path, "init", "-q", "shop")
    (root / ".gitignore").write_text("*.db\n", encoding="utf-8")
    for name in ("one/orders.db", "two/notes.db"):  # Git names each of these folders and the file in it.
        (root / name).parent.mkdir()
        (root / name).write_text("before", encoding="utf-8")
    copies.MOST_FILES, most = 2, copies.MOST_FILES
    try:
        first = copies.make(root, [], folder)
    finally:
        copies.MOST_FILES = most
    assert (first["taken"], first["left"]) == (["one/orders.db", "two/notes.db"], [])
    (root / "one/orders.db").write_text("overwritten", encoding="utf-8")
    second, third = copies.make(root, [], folder), copies.make(root, [], folder)
    assert Path(first["folder"], "one/orders.db").read_text(encoding="utf-8") == "before"
    assert not Path(second["folder"]).exists() and Path(third["folder"]).exists(), "Nothing changed since the second run began."
    long_ago = time.time() - 15 * 86400
    os.utime(first["folder"], (long_ago, long_ago))
    copies.make(root, [], folder)
    assert not Path(first["folder"]).exists()
