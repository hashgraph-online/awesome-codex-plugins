"""A stand-in for GitHub and `gh`: it answers the issue queries from what a test wrote down, and keeps what was sent."""

from __future__ import annotations

import json
import re

import pytest

from forge_test_helpers import SCRIPT
from runtime_support import load_runtime
from test_undo import git, write

ACCESS = {"ADMIN", "MAINTAIN", "WRITE"}


class Repository:
    def __init__(self, name, **facts):
        self.name, self.issues, self.pulls, self.access, self.merged_by = name, {}, {}, {}, []
        self.facts = {"nameWithOwner": name, "visibility": "PUBLIC", "isArchived": False, "hasIssuesEnabled": True, "viewerPermission": "ADMIN",
                      "defaultBranchRef": {"name": "main", "target": {"oid": "0" * 40}}, "parent": None, "labels": ["bug", "export"], **facts}


class GitHub:
    """A server's repositories by name. `asked` holds each query's name and variables, and `sent` each write with its body."""

    def __init__(self, host="github.com"):
        self.host, self.others = host, {}  # The other servers that `gh` is signed in to.
        self.repositories, self.asked, self.sent, self.viewer, self.clock = {}, [], [], "me", 0
        self.unknown = ()  # Fields, and arguments of them, that this server is too old for.
        self.fails = {}  # What a request by this name answers instead: an error.
        self.drops = ()  # What it leaves out of a new issue without a word, as it does for an account that may not write.
        self.longest = 100  # Comments, or closed issues: an answer about more is longer than what is read of one.

    def add(self, name, **facts):
        self.repositories[name.lower()] = repository = Repository(name, **facts)
        return repository

    def tick(self):
        self.clock += 1
        return f"2026-12-{1 + self.clock // 24:02d}T{self.clock % 24:02d}:00:00Z"

    def said(self, by, body, association="NONE", kind="User"):
        return {"body": body, "createdAt": self.tick(), "lastEditedAt": None, "editor": None, "viewerDidAuthor": by == self.viewer,
                "authorAssociation": association, "author": by and {"__typename": kind, "login": by}}

    def issue(self, name, number, title, by="ada", body="", association="MEMBER", kind="User", **facts):
        repository = self.repositories[name.lower()]
        said = self.said(by, body, association, kind)
        repository.issues[number] = {
            "__typename": "Issue", "number": number, "databaseId": 9000 + number, "title": title, "url": f"https://{self.host}/{repository.name}/issues/{number}",
            "state": "OPEN", "stateReason": None, "updatedAt": said["createdAt"], "closedAt": None, **said, "labels": [], "assignees": [], "milestone": None,
            "reactions": {"totalCount": 0}, "pulls": [], "blockedBy": [], "subIssuesSummary": {"total": 0, "completed": 0}, "duplicateOf": None, "comments": [], **facts}
        return repository.issues[number]

    def comment(self, name, number, by, body, association="NONE", kind="User", **facts):
        issue = self.repositories[name.lower()].issues[number]
        said = self.said(by, body, association, kind)
        issue["updatedAt"] = said["createdAt"]
        issue["comments"].append({"url": f"{issue['url']}#issuecomment-{100 * number + len(issue['comments']) + 1}", **said, "isMinimized": False,
                                  "minimizedReason": None, **facts})
        return issue["comments"][-1]

    def edit(self, issue, said, **changes):
        """Change an issue, or a comment on it, as its page does: the issue's own time moves with it."""
        issue["updatedAt"] = at = self.tick()
        said.update(changes)
        if "body" in changes:
            said["lastEditedAt"], said["editor"] = at, {"__typename": "User", **(changes.get("editor") or said["author"] or {"login": None})}

    def pull(self, name, number, state="OPEN", draft=False, own=False):
        """A pull request as the issues it closes show it."""
        return {"state": state, "isDraft": draft, "url": f"https://github.com/{name}/pull/{number}", "viewerDidAuthor": own}

    # What `gh` is asked.

    def gh(self, host, *args, prompt=None):
        if host in self.others:
            return self.others[host].gh(host, *args, prompt=prompt)
        if host != self.host:
            raise self.refused(self.strange.format(host=host))
        if args[:2] == ("api", "graphql"):
            fields = dict(word.split("=", 1) for word in args[2:] if not word.startswith("-"))
            return self.query(fields.pop("query"), fields)
        method = args[args.index("--method") + 1]
        path = next(word for word in args if word.startswith("repos/"))
        return self.write(method, path, json.loads(prompt) if prompt else None)

    def query(self, query, fields):
        name = re.match(r"query (\w+)", query)[1]
        assert "mutation" not in query
        self.asked.append((name, {key: value for key, value in fields.items() if key not in ("owner", "name")}
                           | ({"numbers": [int(number) for number in re.findall(r"\bi(\d+): issue\(", query)]} if ": issue(" in query else {})))
        if problem := self.fails.get(name):
            raise ValueError(f"GitHub did not answer: {problem}")
        if name in ("Thread", "Closed") and int(fields.get("size", 100)) > self.longest:
            raise self.too_long("GitHub's answer is longer than this command reads.")
        for field in self.unknown:
            if match := re.search(rf"\b{field}\b(:?)", query):
                raise ValueError("GitHub did not answer: gh: Field " + (f"'closedByPullRequestsReferences' doesn't accept argument '{field}'" if match[1] else f"'{field}' doesn't exist on type 'Issue'"))
        repository = self.repositories.get(f"{fields['owner']}/{fields['name']}".lower())
        if repository is None:
            raise ValueError(f"GitHub did not answer: gh: Could not resolve to a Repository with the name '{fields['owner']}/{fields['name']}'.")
        return json.dumps({"data": {"repository": getattr(self, "_" + name.lower())(repository, query, fields)}})

    def about(self, repository):
        return repository.facts | {"labels": {"totalCount": len(repository.facts["labels"]), "nodes": [{"name": name} for name in repository.facts["labels"]]}}

    def listed(self, issue, query, comments=100):
        shown = issue["comments"][-comments:] if comments else []
        return issue | {"labels": {"nodes": [{"name": name} for name in issue["labels"]]}, "assignees": {"nodes": [{"login": name, "isViewer": name == self.viewer} for name in issue["assignees"]]},
                        "closedByPullRequestsReferences": self.closing(issue, query), "blockedBy": {"nodes": issue["blockedBy"]},
                        "comments": {"totalCount": len(issue["comments"]), "pageInfo": {"hasPreviousPage": len(shown) < len(issue["comments"]), "startCursor": str(len(shown))},
                                     "nodes": shown}}

    def _place(self, repository, query, fields):
        return self.about(repository)

    def closing(self, issue, query):
        """The first ten pull requests that close an issue, or did; asked by their state, those that were turned down come last."""
        rows = sorted(issue["pulls"], key=lambda pull: ("MERGED", "OPEN", "CLOSED").index(pull["state"])) if "orderByState: true" in query else issue["pulls"]
        return {"nodes": rows[:10]}

    def _thread(self, repository, query, fields):
        number = int(fields["number"])
        if pull := repository.pulls.get(number):
            return self.about(repository) | {"issueOrPullRequest": pull}
        if number not in repository.issues:
            raise ValueError(f"GitHub did not answer: gh: Could not resolve to an issue or pull request with the number of {number}.")
        issue, size, start = repository.issues[number], int(fields.get("size", 100)), int(fields.get("before", 0))
        older = issue["comments"][:len(issue["comments"]) - start]
        found = self.listed(issue, query)
        found["comments"] |= {"nodes": older[-size:], "pageInfo": {"hasPreviousPage": len(older) > size, "startCursor": str(start + size)}}
        return self.about(repository) | {"issueOrPullRequest": found}

    def _access(self, repository, query, fields):
        if repository.facts["viewerPermission"] not in ACCESS:
            raise ValueError("GitHub did not answer: gh: You do not have permission to view repository collaborators.")
        return {alias: {"edges": [{"permission": access, "node": {"login": login}} for login, access in repository.access.items() if json.loads(name).lower() in login.lower()]}
                for alias, name in re.findall(r'(\w+): collaborators\(query: ("[^"]*")', query)}

    def _merges(self, repository, query, fields):
        """Who merged each: a user by name, None for a deleted account, or an app, whose name a user may have too."""
        kinds = {"__typename": "Bot"} if "mergedBy { __typename login }" in query else {}
        return {"pullRequests": {"nodes": [{"mergedBy": who and ({"login": who[0], **kinds} if isinstance(who, tuple) else {"__typename": "User", "login": who})}
                                           for who in repository.merged_by]}}

    def _numbers(self, repository, query, fields):
        labels = json.loads(match[1]) if (match := re.search(r"labels: (\[.*?\])", query)) else []
        rows = sorted((issue for issue in repository.issues.values() if issue["state"] == "OPEN" and (not labels or set(labels) & set(issue["labels"]))),
                      key=lambda issue: (issue["updatedAt"], issue["number"]), reverse=True)
        start = int(fields.get("after", 0))
        return {"issues": {"totalCount": len(rows), "pageInfo": {"hasNextPage": start + 100 < len(rows), "endCursor": str(start + 100)},
                           "nodes": [self.listed(issue, query, 0) for issue in rows[start:start + 100]]}}

    def _issues(self, repository, query, fields):
        numbers = [int(number) for number in re.findall(r"\bi(\d+): issue\(", query)]
        if gone := [number for number in numbers if number not in repository.issues]:
            raise ValueError("GitHub did not answer: gh: " + " ".join(f"Could not resolve to an Issue with the number of {number}." for number in gone))
        last = re.search(r"comments\(last: (\d+)\)", query)
        return {f"i{number}": self.listed(repository.issues[number], query, int(last[1]) if last else 0) for number in numbers}

    _marks = _issues

    def _drafts(self, repository, query, fields):
        rows = sorted((issue for issue in repository.issues.values() if issue["state"] == "OPEN"), key=lambda issue: issue["createdAt"], reverse=True)
        labels = {alias: {"name": name} if (name := json.loads(said)) in repository.facts["labels"] else None for alias, said in re.findall(r'(\w+): label\(name: ("[^"]*")', query)}
        return {"issues": {"nodes": rows[:100]}, **labels}

    def _closed(self, repository, query, fields):
        rows = sorted((issue for issue in repository.issues.values() if issue["state"] == "CLOSED"), key=lambda issue: issue["updatedAt"], reverse=True)
        return {"issues": {"nodes": rows[:int(fields.get("size", 100))]}}

    # What is sent.

    def write(self, method, path, body):
        self.sent.append((method, path, body))
        if problem := self.fails.get(path):
            raise (self.refused if "(HTTP 4" in problem else ValueError)(f"GitHub did not answer: {problem}")
        name, _, rest = path.removeprefix("repos/").partition("/issues")
        repository = self.repositories[name.lower()]
        number, _, what = rest.strip("/").partition("/")
        if not number:
            new = max([*repository.issues, *repository.pulls, 0]) + 1
            kept = {key: value for key, value in body.items() if key not in self.drops}
            return self.shown(self.issue(name, new, body["title"], self.viewer, body["body"], "OWNER", labels=kept.get("labels", []), assignees=kept.get("assignees", [])))
        issue = repository.issues[int(number)]
        if what == "comments":
            return json.dumps({"html_url": self.comment(name, int(number), self.viewer, body["body"], "OWNER")["url"]})
        if method == "PATCH":
            issue.update(state="CLOSED", stateReason=body["state_reason"].upper())
        elif what == "labels":
            issue["labels"] += body["labels"]
        elif what.startswith("labels/"):
            issue["labels"].remove(what.removeprefix("labels/"))
        elif what == "assignees":
            issue["assignees"] += body["assignees"]
        return self.shown(issue)

    def shown(self, issue):
        """An issue as the other interface, which takes what is sent, answers with it."""
        return json.dumps({"html_url": issue["url"], "number": issue["number"], "state": issue["state"].lower(), "labels": [{"name": name} for name in issue["labels"]],
                           "assignees": [{"login": name} for name in issue["assignees"]]})


@pytest.fixture(scope="module")
def forge():
    """One runtime for a whole module: loading it takes longer than any of these tests, and each test undoes its own patches."""
    return load_runtime(SCRIPT)


@pytest.fixture
def github(forge, monkeypatch):
    github = GitHub()
    github.add("acme/shop", access={})
    github.real, github.refused, github.strange = forge.pull_requests._gh, forge.pull_requests.Refused, forge.pull_requests.STRANGE  # The caller itself, and how it refuses.
    github.too_long = forge.pull_requests.TooLong
    monkeypatch.setattr(forge.pull_requests, "_gh", github.gh)
    monkeypatch.setattr(forge.pull_requests, "signed_in", lambda host: host == github.host or host in github.others)
    return github


@pytest.fixture
def company(github):
    """A company's own server, which `gh` is signed in to as well. It has a repository of the same name."""
    company = github.others["ghe.example"] = GitHub("ghe.example")
    company.add("acme/shop", visibility="PRIVATE", access={})
    return company


@pytest.fixture
def repo(tmp_path):
    """A checkout of acme/shop with one commit on main."""
    root = (tmp_path / "shop").resolve()
    write(root, {"src/orders.py": "def orders():\n    return []\n", "tests/test_orders.py": "def test_orders():\n    assert True\n", "README.md": "# Shop\n\nAn empty order is refused.\n"})
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "first")
    git(root, "remote", "add", "origin", "https://github.com/acme/shop.git")
    return root


@pytest.fixture
def issues(forge, github, repo, capsys):
    """Run `issues ACTION` here, never against GitHub itself: the report, or with `text=True` the text a person reads. `code` None takes any."""
    def run(action, *args, code=0, text=False, at=repo):
        done = forge.entrypoint.main(["issues", action, *map(str, args), "--target-dir", str(at), *(["--pretty"] if text else [])])
        said = capsys.readouterr().out
        assert code in (done, None), said
        return said if text else json.loads(said)

    return run
