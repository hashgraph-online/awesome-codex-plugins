"""What no draft carries to where it goes: the user's folders, private repositories, and what an issue says that not everyone there can read."""

import json
import time

import pytest

from stand_in_github import company, forge, github, issues, repo  # noqa: F401
from test_compact_plan import make_plan
from test_issue_send import OPEN, no_waiting, send  # noqa: F401
from test_undo import git


SAID = "Our biggest customer Globex loses every invoice that was made before the first of March."


@pytest.fixture
def shown(send):
    """A draft for each of these texts as `issues send` shows it. One call takes twenty."""
    def run(bodies, *args):
        drafts = [OPEN | {"title": f"Issue {number}", "body": body} for number, body in enumerate(bodies)]
        return [draft for start in range(0, len(drafts), 20) for draft in send(drafts[start:start + 20], *args, code=None)["drafts"]]

    return run


@pytest.fixture
def problems(shown):
    """What is wrong with a draft for each of these texts."""
    return lambda bodies, *args: [" ".join(draft["problems"]) for draft in shown(bodies, *args)]


@pytest.mark.parametrize(("home", "own", "maybe"), [
    ("/Users/ada", ["/Users/ada/shop/orders.py", "C:\\Users\\ada\\shop", "/c/Users/ada/shop", "/mnt/c/Users/ada/shop", "/System/Volumes/Data/Users/ada", "file:///Users/ada/shop",
                    "~~/Users/ada/shop~~", "../../Users/ada/shop", "http://localhost:5173/@fs/Users/ada/shop/x.ts", "vscode://file/Users/ada/shop/x.py:12", "/frame?file=%2FUsers%2Fada%2Fshop", "/Users/ada->shop",
                    "\\\\?\\C:\\Users\\ada\\shop", "/cygdrive/c/Users/ada/shop", "/host_mnt/Users/ada/shop", "/run/desktop/mnt/host/c/Users/ada/shop", "C:\\users\\ADA\\shop", "-v //c/Users/ada/shop:/app",
                    '{"msg":"Cannot find module\\n/Users/ada/shop/x.js:3"}', "'ok\\t/Users/ada/shop'", "[36m/Users/ada/shop[39m", "[m[K/Users/ada/shop[m", "https://shop.example/new?body=%0A%2FUsers%2Fada%2Fshop"],
     ["file://localhost/Users/ada/x", "vscode-file://vscode-app/Users/ada/x", "../Users/ada/x", "found/Users/ada/shop", "a/Users/ada/x.py", "tar: Users/ada/x", "src/Domain/Users/ada/View.cs", "https://shop.example/Users/ada"]),
    ("/home/ada", ["/home/ada/shop", "/var/home/ada/shop", "-I/home/ada/shop/include", "--prefix/home/ada", "~~/home/ada~~", "../../../home/ada/shop",
                   "\\\\wsl$\\Ubuntu\\home\\ada\\shop", "//wsl.localhost/Ubuntu/home/ada", "vscode-remote://wsl+ubuntu/home/ada/shop"],
     ["/run/host/home/ada", "vscode://vscode-remote/wsl+Ubuntu/home/ada/x", "https://shop.example/home/ada"]),
    ("/var/home/ada", ["/home/ada/shop", "/var/home/ada/shop"], []), ("/Users/Zoë", ["/Users/Zoë/shop", "file:///Users/Zo%C3%AB/shop/x.mjs:3"], []),
    ("/Users/Ada Lovelace", ["C:\\Users\\Ada Lovelace\\shop", "/c/Users/Ada\\ Lovelace/shop"], [])])
def test_a_draft_names_no_folder_of_the_user(shown, monkeypatch, home, own, maybe):
    """That of somebody else may be what the issue is about, and one behind another word may be the project's own, so these are only pointed at."""
    monkeypatch.setattr("os.path.expanduser", lambda path: path.replace("~", home, 1))
    own += [f"詳細は{own[0]}です", f"詳細は{home}です"]
    others = {"詳細は/Users/runner/work/shop": "/Users/runner", "/Users/ada-smith/shop": "/Users/ada-smith", "/Users/ada.smith/shop": "/Users/ada.smith", "/home/ci": "/home/ci", "at file:///Users/bo/shop/x.mjs:3:1": "/Users/bo",
              "D:\\users\\bo\\shop": "\\users\\bo", "/c/Users/bo/shop": "/Users/bo", "-I/home/bo/include": "/home/bo", '{"msg":"no\\n/home/bo/x"}': "/home/bo", "/home/ci/shop, /home/ci/tools and /Users/bo/shop": "/home/ci, /Users/bo",
              f"/srv/build{home}/x and /home/ci/shop": f"{home.removeprefix('/var')}, /home/ci"} | {place: home if home in place else home[1:] for place in maybe}
    fine = ["app/root.tsx and the route /users/42", "https://shop.example/home/ada-lovelace", "src/users/ada/x.ts, src/home/ada.tsx and src/Domain/Users/ada.cs", "GET /users/ada", "https://users/ada", "/root/shop", "/home/$USER/shop, /home/... and ../../home/page.tsx"]
    said = [([problem for problem in draft["problems"] if "home folder" in problem], [note for note in draft["notes"] if "somebody's computer" in note]) for draft in shown([f"See {place}." for place in [*own, *others, *fine]])]
    assert [place for place, (problems, _) in zip(own, said) if not problems] == [] and not any(problems for problems, _ in said[len(own):])
    assert [notes for _, notes in said[len(own):]] == [[f"It may name a folder on somebody's computer: {place}."] for place in others.values()] + [[]] * len(fine)


def test_a_home_folder_that_is_nobodys_is_not_looked_for(shown, monkeypatch):
    monkeypatch.setattr("os.path.expanduser", lambda path: path.replace("~", "/root", 1))
    [draft] = shown(["See /root/shop and the root of the project."])
    assert draft["problems"] == [] and draft["notes"] == ["It notifies those who watch acme/shop."]


def test_a_long_draft_is_checked_quickly(forge, send, issues, github):
    """Whatever it is made of: no pattern goes through the rest of the text again from every place in it."""
    github.repositories["acme/shop"].facts["visibility"] = "PRIVATE"
    github.issue("acme/shop", 7, "Invoices", "ada", SAID)
    issues("read", 7)
    github.repositories["acme/shop"].facts["visibility"] = "PUBLIC"
    began = time.process_time()
    send([OPEN | {"title": f"Text {number}", "body": (piece * 65_536)[:65_536]} for number, piece in enumerate(["/", "\\", "a/a", "github.com/", "a.", "@", "raw.githubusercontent.com--", ".a-", "--a", "...a"])], code=None)
    assert time.process_time() - began < 20
    began = time.process_time()
    assert not any(pattern.search(piece * 200_000) for pattern in (forge.issue_privacy.NAME, forge.issue_privacy.HOST) for piece in ("--a", "--a."))
    assert time.process_time() - began < 5


@pytest.mark.parametrize("mark", ["_", "__", "*", "~~"])
def test_nothing_hides_behind_the_marks_of_markdown(github, issues, problems, send, monkeypatch, mark):
    """In italics a name is a link and a word is read as ever, but a pattern takes the underscore beside it for one of its letters."""
    monkeypatch.setattr("os.path.expanduser", lambda path: path.replace("~", "/Users/ada", 1))
    github.add("acme/ops", visibility="PRIVATE")
    for number, body in ((7, SAID), (8, f"{mark}The office in Berlin closes.{mark}")):
        github.issue("acme/ops", number, "Invoices", "me", body, "OWNER")
        issues("read", f"acme/ops#{number}")
    key = "gh" + "p_" + "a1B2" * 9
    own = ["acme/ops#7", "Follow-up of acme/ops#7", f"acme/ops@{'0a1b' * 10}", "https://github.com/acme/ops", "https://github.com/acme/ops.git", "the board of acme/ops", "/Users/ada/shop", "Seen in /Users/ada", key, f"The key is {key}"]
    said = problems([*(f"It fails.\n\n{mark}{text}{mark}" for text in own), f"acme/{mark}ops{mark}#7", f"{mark}acme{mark}/{mark}ops{mark}", SAID.replace("that", f"{mark}that{mark}"), "As the office in Berlin closes, it fails."])
    assert all(said) and "line 3 of its body holds what looks like a secret" in said[own.index(key)]
    assert not any(problems([f"See {mark}acme/shop#42{mark} and {mark}snake_case__names{mark} in /srv/{mark}shop{mark}.", f"{mark}acme/shop#42 covers the import.{mark}"]))


def test_a_private_name_is_found_however_it_is_written(github, issues, problems, send):
    for name in ("acme/ops", "acme/my_ops", "acme/_core", "acme/never-read", "acme/never_read"):
        github.add(name, visibility="PRIVATE")
    for name in ("acme/ops", "acme/my_ops", "acme/_core"):
        github.issue(name, 7, "Invoices", "me", SAID, "OWNER")
        issues("read", f"{name}#7")
    own = ["-acme/ops", "this--acme/ops", "...acme/ops", "acme/ops-", "acme/ops->x", "acme/ops.git", "git@github-work:acme/ops.git", "C:\\src\\acme\\ops\\x.py", "https://github.com/search?q=repo%3Aacme%2Fops", "acme/my\\_ops", "_acme/_core_",
           "-acme/never-read#7", "acme/never-read#7-", "acme/never-read\\#7", "https://github.com/acme/never-read-", "https://github.com/acme/never-read.git-", "---acme/never-read#7", "...acme/never-read#7",
           "see--github.com/acme/never-read", "https://github.com/acme/never\\_read/issues/7", "https://github.com/acme%2Fnever-read", "https://github.com&#x2F;acme&#47;never-read",
           "https://github.com/login?return_to=https%3A%2F%2Fgithub.com%2Facme%2Fnever-read%2Fissues%2F7", "acme&sol;never-read#7", "https://shop.example/new?body=%0Aacme%2Fops%20fails"]
    assert [text for text, how in zip(own, problems([f"See {text} there." for text in own])) if "not everyone there can read" not in how] == []
    fine = ["acme/ops-tools", "acme/ops.tools", "x-acme/ops", "docs/setup#2-install", "-acme/shop#42", "https://github.com/acme/shop-", ".github/workflows#3",
            "GOOGLE_APPLICATION_CREDENTIALS=/srv/ci/work/_temp/creds.json", "auth_token=config/_local/token.json", "the line password=********.", "|password|********|", '"password": "********"', "postgres://ada:" + "****@db.example/shop",
            "set PGPASSWORD=%DB_PASSWORD%", "curl --token=%ACCESS_TOKEN%", f"&#{'9' * 5000};"]
    assert [(text, how) for text, how in zip(fine, problems([f"See {text} there." for text in fine])) if how] == []
    github.add("acme/_s")
    for text in ("acme/_s#1500", "https://github.com/acme/_s/issues/1500", "_acme/_s#1500_", "__acme/_s#1500__", "___acme/_s#1500___", "acme/\\_s#1500"):  # Each on its own, as what was looked up for one also holds for the next.
        assert problems([f"See {text}."]) == problems([f"See {text}."], "--repo", "acme/_s") == [""]


def test_of_a_draft_with_a_secret_nothing_is_shown_but_the_place(github, issues, send):
    """Not even with the secret taken out: a mark or a code may cut one in two, and a name, a mention or a copied line may be a part of it."""
    github.repositories["acme/shop"].facts["labels"].append(known := "token:v2-flow-9")
    github.add("acme/ops", visibility="PRIVATE")
    github.issue("acme/ops", 7, "Login", "me", "On staging the admin password is hunter2-prod-9f3k since the first of March.", "OWNER")
    issues("read", "acme/ops#7")
    key, rest = "sk-" + "ant-api03-" + "aB3d" * 8, "Zx9Y" * 14
    lines = "-----BEGIN RSA " + "PRIVATE KEY-----\n" + f"MIIEow{'Kx92' * 8}{{0}}{'Lq7m' * 6}\n" * 9 + "-----END RSA " + "PRIVATE KEY-----"
    drafts = [*({"body": f"It fails.\n\nThe key is {key}{sign}{rest}, it says."} for sign in ("\\_", "\\-", "&#95;")), *({"body": f"A key:&#10;An old one.\n\n{lines.format(sign)}"} for sign in ("+", "&#43;", "\\+")),
              *({"body": f"It fails.\n\nThe key is {'gh' + 'p_' + 'a1B2' * 2}{sign}{'a1B2' * 7}."} for sign in ("&#8203;", "&shy;")), {"title": "DB_PASSWORD=ab*cd*efg"},
              {"body": "On staging:\n\npassword: Summer!@Kx92Lq7mZ"}, {"body": "Use it.\n\npassword: Kq9/Kx92x#77"}, {"body": "It fails.\n\nOn staging the admin password is hunter2-prod-9f3k since the first of March."},
              {"title": "DB_PASSWORD=correct horse battery 9 staple"}, {"labels": ["bug", known, key]}, {"assignees": [key]}, {"body": f"See\n\n/Users/{key}/x."}]
    for draft in drafts:
        [(what, _)], [row] = draft.items(), send([OPEN | draft], code=1)["drafts"]
        assert (row["says"], row["body"], row["notes"]) == ("not shown, because of a secret", None, [])
        assert row["problems"] == [f"line {3 if what in ('body', 'labels') else 1} of its {what} holds what looks like a secret: write [REDACTED] in its place"]
        said = json.dumps(row) + send([OPEN | draft], code=1, text=True)
        assert [part for part in ("aB3d", "Zx9Y", "Kx92", "Lq7m", "a1B2", "*efg", "hunter2", "horse") if part in said] == []
    as_sent = "The log shows password=[REDACTED] port=5432, and `Authorization: Bearer [REDACTED]` gets a 401."
    github.issue("acme/shop", 1, "Flow", "me", "", "OWNER", labels=["bug", known])
    for draft in (OPEN | {"body": as_sent, "labels": [known]}, {"do": "label", "issue": 1, "remove": [known]}):  # The label is one that everybody can see there.
        assert send([draft])["drafts"][0]["body"] == draft.get("body")


def test_gh_is_asked_only_about_what_may_be_a_server(forge, github, monkeypatch, problems):
    """That starts a program for each, so a list of packages must not look like a list of servers."""
    asked = []
    monkeypatch.setattr(forge.pull_requests, "signed_in", lambda host: asked.append(host))
    assert problems(["At node_modules/.pnpm/next@14.2.0/node_modules/next/x.js:3, lib/python3.12/site-packages/x.py and 8.1.3/lib/x.so, see 10.0.0.5/acme/shop and ghe.example/acme/shop, "
                     "node_modules/@babel/core/lib, http://localhost:3000/shop/orders and git@build:acme/shop.git."]) == [""]
    assert sorted(asked) == ["10.0.0.5", "build", "ghe.example", "localhost"]
    [said] = problems([" ".join(f"s{number}.example/acme/shop" for number in range(101))])
    assert said == "its body names 101 servers, too many to look each of them up: leave most of them out" and len(asked) == 4


def test_nothing_goes_from_a_private_checkout_to_a_public_place(github, send, repo):
    github.add("acme/tools")
    github.repositories["acme/shop"].facts["visibility"] = "PRIVATE"
    [seen] = send([OPEN])["drafts"]
    assert "acme/shop is private: those who can open it can read" in send([OPEN], text=True)
    github.repositories["acme/shop"].facts["visibility"] = "INTERNAL"
    assert "acme/shop is internal: everyone in its enterprise can read" in send([OPEN], text=True)
    # A yes for one place is none for another, nor for the same place once others can read it.
    for place, visibility in (("acme/shop", "PUBLIC"), ("acme/other", "PRIVATE")):
        github.add(place, visibility=visibility)
        assert seen["code"] in send([OPEN], "--repo", place, "--approve", seen["code"], code=1)["error"] and github.sent == []
    github.repositories["acme/shop"].facts["visibility"] = "PRIVATE"
    error = send([OPEN], "--repo", "acme/tools", code=1)["error"]
    assert "acme/shop" in error and "private" in error and "acme/tools" in error
    # Neither does it from one that is not on GitHub, which may be private; an address on this computer is no place at all.
    git(repo, "remote", "set-url", "origin", "git@gitlab.example:acme/web/shop.git")
    assert "a repository at gitlab.example" in send([OPEN], "--repo", "acme/tools", code=1)["error"]
    git(repo, "remote", "set-url", "origin", "nas:git/shop.git")
    assert "a repository at nas" in send([OPEN], "--repo", "acme/tools", code=1)["error"]
    git(repo, "remote", "set-url", "origin", "git@codeberg.example:acme/shop.git")
    error = send([OPEN], "--repo", "acme/tools", code=1)["error"]
    assert "belongs to codeberg.example/acme/shop, which this account cannot read, and github.com/acme/tools is public" in error
    git(repo, "remote", "set-url", "origin", str(repo.parent / "backup.git"))
    assert send([OPEN | {"labels": []}], "--repo", "acme/tools")["readers"] == "public: anyone"
    git(repo, "remote", "set-url", "origin", "https://github.com/acme/shop.git")
    # One that cannot be read may be private.
    github.repositories["acme/shop"].facts["visibility"] = "PUBLIC"
    git(repo, "remote", "add", "old", "https://github.com/acme/gone.git")
    assert "acme/gone" in send([OPEN], code=1)["error"] and github.sent == []


PRIVATE = ["acme/ops#7", "acme/ops@" + "0a1b" * 10, "https://github.com/acme/ops/pull/7", "https://github.com/acme/ops", "git@github.com:acme/ops.git", "github.com/acme/ops/issues/7",
           "https://www.github.com/acme/ops", "https://redirect.github.com/acme/ops/issues/7", "https://me@github.com/acme/ops.git", "HTTPS://GITHUB.COM/ACME/OPS", "https://github.com:443/acme/ops",
           "https://github.com//acme/ops/issues/7", "ssh://git@ssh.github.com:443/acme/ops.git", "https://raw.githubusercontent.com/acme/ops/main/README.md", "https://github.dev/acme/ops",
           "https://api.github.com/repos/acme/ops/issues/7", "https://codeload.github.com/acme/ops/zip/main", "gh:acme/ops#7", "[it](https://github.com/acme/ops)", "github.com/acme/ops.",
           "https://patch-diff.githubusercontent.com/raw/acme/ops/pull/7.diff", "https://media.githubusercontent.com/media/acme/ops/main/x.bin", "https://maven.pkg.github.com/acme/ops",
           "https://docker.pkg.github.com/acme/ops/app", "https://raw.github.com/acme/ops/main/x", "https://raw.githubusercontent.com/wiki/acme/ops/Home.md",
           "https://github.com/acme/ops.wiki.git", "https://github.com/acme/ops.wiki",
           "https://vscode.dev/github/acme/ops", "https://codespaces.new/acme/ops"]
OPENLY = ["acme/ops-docs#1", "acme/shop#2", "https://github.com/acme/ops-docs", "https://gitlab.example/acme/ops/issues/3", "https://github.com/orgs/acme/discussions/1", "https://github.com/acme",
          "https://github.com/features/actions", "https://docs.github.com/en/issues", "https://notgithub.com/acme/ops", "https://github.com/acme/ops-docs/issues/7", "https://raw.githubusercontent.com/wiki/acme/ops-docs/Home.md",
          "src/orders.py:12", "the acme/ops team",
          *(f"https://api.github.com/{path}" for path in ("search/issues?q=x", "user/repos", "app/installations", "gists/public", "repositories/123/issues", "orgs/acme/issues"))]


def test_a_repository_is_named_only_where_it_is_public(github, problems):
    github.add("acme/ops", visibility="PRIVATE")
    github.add("acme/ops-docs")
    for body, said in zip(PRIVATE, problems([f"See {body}" for body in PRIVATE]), strict=True):
        assert "names acme/ops, which not everyone there can read" in said.lower(), body
    assert problems([f"See {body} for it." for body in OPENLY]) == [""] * len(OPENLY)
    # One that this account cannot read may be private, where it surely is one.
    assert ["names acme/gone, which this account cannot read" in said for said in problems(["acme/gone#1", "https://github.com/acme/gone/issues/1", "https://github.com/acme/gone"])] == [
        True, True, False]
    github.repositories["acme/shop"].facts["visibility"] = "PRIVATE"
    assert problems(PRIVATE) == [""] * len(PRIVATE)


def test_a_name_is_seen_beside_letters_of_any_script(github, company, issues, problems):
    """Some put no space between two words."""
    github.add("acme/ops", visibility="PRIVATE")
    names = ["acme/ops#7", "https://github.com/acme/ops", "github.com/acme/ops/issues/7", "https://ghe.example/acme/shop/issues/5", "acme/ops"]
    said = [form.format(name) for name in names for form in ("詳しくは{}を参照", "请看{}的说明", "см.{}и")]
    assert ["names acme/" in problem for problem in problems(said)] == [True] * 12 + [False] * 3  # The last may be two words, until something was read there.
    github.issue("acme/ops", 7, "Invoices", "me", "", "OWNER")
    issues("read", "acme/ops#7")
    assert all("names acme/" in problem for problem in problems(said))


@pytest.mark.parametrize("how", ["read", "list", "changes", "another tree", "hidden"])
@pytest.mark.parametrize("said", [SAID, "最大の顧客であるグロベックス社は三月一日より前に作成された請求書をすべて失います"])
def test_words_of_a_private_issue_stay_there(github, issues, problems, repo, how, said):
    tracker = github.add("acme/tracker", visibility="PRIVATE")
    issue = github.issue("acme/tracker", 5, "Invoices are lost", "me", f"Lost.\n<!-- {said} -->" if how == "hidden" else said, "OWNER")
    if how == "changes":  # Only what it says by now is what gets out.
        issue["body"] = "Some are lost."
        (repo / ".gitignore").write_text("private/\n")
        plan = make_plan(repo / "private/plan")
        (plan / "spec.md").write_text(f"# Invoices\n\n## REQ-001: Keep invoices\n\nKeep them. Source: {issue['url']}\n")
        issues("read", 5, "--repo", "acme/tracker")
        issues("keep", "--planning-dir", plan)
        github.edit(issue, issue, body=said)
        issues("changes", "--planning-dir", plan)
    elif how == "another tree":
        git(repo, "worktree", "add", "-q", str(repo.parent / "other"))
        issues("read", 5, "--repo", "acme/tracker", at=repo.parent / "other")
    else:
        issues("list" if how == "list" else "read", *(["5"] if how != "list" else []), "--repo", "acme/tracker")
    copied, named, other = problems([f"Reported like this: {said.lower()}", "It is on the board of acme/tracker.", "See the package acme/tracker-client."])
    assert "repeats acme/tracker#5, which not everyone there can read: “" in copied and "names acme/tracker, which not everyone there can read" in named and other == ""  # It only starts alike.
    assert problems([said], "--repo", "acme/tracker") == [""] and tracker.issues.keys() == {5}
    tracker.facts["visibility"] = "PUBLIC"  # Then everyone can read it.
    assert problems([f"{said} See acme/tracker#5."]) == [""]


def test_a_private_repository_may_have_a_public_namesake(company, issues, problems):
    """The company's own server keeps the private issues, and GitHub the public ones."""
    company.issue("acme/shop", 5, "Invoices are lost", "me", SAID, "OWNER")
    issues("read", "https://ghe.example/acme/shop/issues/5")
    assert "repeats acme/shop#5, which not everyone there can read" in problems([SAID])[0]


def test_a_link_to_the_companys_server_is_seen_before_anything_was_read_there(github, company, problems):
    """Each of these leads to acme/shop there, but for the last six. `gh` does not know the server of the last."""
    links = ["https://ghe.example/acme/shop", "ghe.example/acme/shop/pull/7", "git@ghe.example:acme/shop.git", "ssh://git@ghe.example/acme/shop.git", "https://GHE.example:8443/acme/shop/issues/5",
             "https://ghe.example/api/v3/repos/acme/shop/issues", "https://api.ghe.example/repos/acme/shop", "https://ghe.example/raw/acme/shop/main/x", "https://codeload.ghe.example/acme/shop/zip/main",
             "https://raw.ghe.example/wiki/acme/shop/Home.md", "https://ghe.example/raw/wiki/acme/shop/Home.md", "https://archive.example/2026/https://ghe.example/acme/shop",
             "https://proxy.example/ghe.example/acme/shop", "https://ghe.example/api/v3/search/issues", "https://ghe.example/api/v3/issues",
             "https://ghe.example/api/graphql", "https://ghe.example/orgs/acme/projects/3", "https://ghe.example/users/ada/projects/1", "https://git.example/acme/shop/issues/5"]
    assert problems([f"See {link}." for link in links]) == ["its body names acme/shop, which not everyone there can read"] * 13 + [""] * 6
    company.host = "ghe"  # In its own network one word may do.
    github.others["ghe"] = company
    assert problems(["See https://ghe/acme/shop/issues/5.", "See git@ghe:acme/shop.git."]) == ["its body names acme/shop, which not everyone there can read"] * 2


def test_what_is_public_on_a_companys_server_is_not_for_everyone(github, company, issues, problems, send, repo):
    company.add("acme/desk")
    issue = company.issue("acme/desk", 7, "Invoices are lost", "me", SAID, "OWNER")
    issues("read", issue["url"])
    copied, linked, another = problems([SAID, f"See {issue['url']}.", "See https://ghe.example/acme/shop/issues/1."])
    assert "repeats acme/desk#7" in copied and "names acme/desk" in linked and "names acme/shop" in another
    # There it may be said, but for what is private there or on GitHub. Whom it reaches is shown.
    git(repo, "remote", "set-url", "origin", "https://ghe.example/acme/desk.git")
    github.add("acme/ops", visibility="PRIVATE")
    assert problems([SAID, "See https://github.com/acme/ops/issues/7.", "See acme/shop#1.", "See https://github.com/acme/shop/issues/1."]) == [
        "", "its body names acme/ops, which not everyone there can read", "its body names acme/shop, which not everyone there can read", ""]
    assert "ghe.example/acme/desk is public on ghe.example: everyone who uses that server can read what is sent there." in send([OPEN], text=True)
    # Nothing goes from that checkout to a repository on GitHub that everyone can read, also where it has the same name.
    github.add("acme/desk")
    error = send([OPEN], "--repo", "github.com/acme/desk", code=1)["error"]
    assert "belongs to ghe.example/acme/desk, which is public on ghe.example, and github.com/acme/desk is public. Nothing goes" in error
    send([OPEN], "--repo", "acme/desk", approve=True)
    assert github.sent == [] and [path for _, path, _ in company.sent] == ["repos/acme/desk/issues"]


def test_a_few_words_in_common_are_no_copy(github, issues, problems):
    github.add("acme/tracker", visibility="PRIVATE")
    for number, title in enumerate(("Login fails", "登录失败", "Export orders as CSV for the shop"), 1):
        github.issue("acme/tracker", number, title, "me", "", "OWNER")
    issues("list", "--repo", "acme/tracker")
    assert problems(["Login fails: 登录失败, and we export orders as CSV"]) == [""]
