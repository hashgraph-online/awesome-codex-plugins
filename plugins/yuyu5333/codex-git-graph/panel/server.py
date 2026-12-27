"""Local stdio MCP App. The panel and the browser viewer share the same Git reader."""
import json
from pathlib import Path
import subprocess
import signal
import sys

PANEL = Path(__file__).resolve().parent
VIEWER = PANEL.parent / "viewer"
# Isolated Python ignores user site packages and the project working directory.
sys.path[:0] = [str(PANEL), str(VIEWER)]
from repositories import discover, load
from context import reader, workspace
from history import read_api

URI = "ui://git-graph/history-v1.html"
CONFIGURED_URI = "ui://git-graph/configured-v1.html"
MIME = "text/html;profile=mcp-app"
ANNOTATIONS = {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False}
TOOLS = [
    {
        "name": "open_graph",
        "title": "Git Graph",
        "description": "Open the Git Graph desktop panel for the current conversation workspace.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        "annotations": ANNOTATIONS,
        "_meta": {
            "ui": {"resourceUri": URI, "visibility": ["app", "model"]},
            "openai/ui": {"entrypoints": [{"type": "thread"}]},
        },
    },
    {
        "name": "open_configured_graph",
        "title": "Git Graph · Saved repositories",
        "description": "Open the standalone panel for the saved repository selection.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        "annotations": ANNOTATIONS,
        "_meta": {
            "ui": {"resourceUri": CONFIGURED_URI, "visibility": ["app"]},
            "openai/ui": {"entrypoints": [{"type": "global"}]},
        },
    },
    {
        "name": "read_graph",
        "title": "Read local Git history",
        "description": "Read history, changed paths or one patch for the Git Graph panel.",
        "inputSchema": {
            "type": "object", "required": ["route", "scope"], "additionalProperties": False,
            "properties": {
                "route": {"type": "string", "enum": ["history", "status", "files", "patch", "working", "working_patch"]},
                "scope": {"type": "string", "enum": ["workspace", "configured"]},
                "repo": {"type": "string"}, "id": {"type": "string"},
                "parent": {"type": "string"}, "file": {"type": ["integer", "string"]},
                "group": {"type": "string", "enum": ["staged", "unstaged"]},
                "workingVersion": {"type": "string"},
                "branch": {"type": "string"}, "cursor": {"type": "string"},
                "limit": {"type": ["integer", "string"]}, "query": {"type": "string"},
            },
        },
        "annotations": ANNOTATIONS,
        "_meta": {"ui": {"visibility": ["app"]}},
    },
]
RESOURCE = {"uri": URI, "name": "Git Graph", "mimeType": MIME}


def widget(scope="workspace"):
    html = (VIEWER / "index.html").read_text()
    bridge = (PANEL / "bridge.js").read_text().replace("__GRAPH_SCOPE__", json.dumps(scope))
    return html.replace("<script>", "<script>" + bridge + "</script>\n<script>", 1)


def call_tool(params):
    name = params["name"]
    args = dict(params.get("arguments", {}))
    if name in {"open_graph", "open_configured_graph"} and not args:
        return {"content": [{"type": "text", "text": "Git Graph"}]}
    if name != "read_graph":
        raise ValueError("Unknown tool or arguments")
    route = args.pop("route")
    scope = args.pop("scope")
    if scope not in {"workspace", "configured"}:
        raise ValueError("Invalid graph scope")
    if route not in {"history", "status", "files", "patch", "working", "working_patch"} or args.keys() - {"repo", "id", "parent", "file", "branch", "cursor", "limit", "query", "group", "workingVersion"}:
        raise ValueError("Invalid graph request")
    if any(type(value) not in (int, str) for value in args.values()):
        raise ValueError("Invalid graph parameter")
    try:
        directory = workspace(params) if scope == "workspace" else None
        repos = discover(directory) if scope == "workspace" else load()
        if route in {"history", "status"} and args.get("repo") and args["repo"] not in repos:
            if args.get("cursor"):
                raise ValueError("Repository disappeared; reload repository selection")
            args.pop("repo", None)
            args["branch"] = "HEAD"
        data = read_api(repos, route, {key: str(value) for key, value in args.items()})
        data["graphContext"] = ("Workspace: " + str(directory) if scope == "workspace"
                                else "Saved repositories (standalone)")
    except (KeyError, ValueError, IndexError, OSError, subprocess.SubprocessError) as error:
        msg = str(error) if isinstance(error, ValueError) and str(error) else "Unable to read the selected local repository or commit."
        return {"isError": True, "content": [{"type": "text", "text": msg}]}
    # Only the app consumes history and diffs. The model receives no repository payload.
    return {"content": [], "_meta": {"graph": data}}


def dispatch(method, params):
    if method == "initialize":
        versions = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
        version = params.get("protocolVersion")
        return {"protocolVersion": version if version in versions else versions[0],
                "capabilities": {"tools": {}, "resources": {}},
                "serverInfo": {"name": "git-graph", "version": "1.0.11"}}
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": TOOLS}
    if method == "tools/call":
        return call_tool(params)
    if method == "resources/list":
        return {"resources": [RESOURCE, {**RESOURCE, "uri": CONFIGURED_URI, "name": "Git Graph · Saved repositories"}]}
    if method == "resources/templates/list":
        return {"resourceTemplates": []}
    if method == "resources/read" and params.get("uri") in {URI, CONFIGURED_URI}:
        metadata = {
            "ui": {
                "prefersBorder": False,
                "csp": {"connectDomains": [], "resourceDomains": []},
            },
            "openai/ui": {
                "availableDisplayModes": ["inline", "fullscreen"],
                "preferredDisplayMode": "fullscreen",
            },
        }
        return {"contents": [{**RESOURCE, "uri": params["uri"],
                              "text": widget("workspace" if params["uri"] == URI else "configured"), "_meta": metadata}]}
    raise NotImplementedError(method)


def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    for line in sys.stdin:
        ident = None
        try:
            message = json.loads(line)
            if "id" not in message or "method" not in message:
                continue
            ident = message["id"]
            response = {"result": dispatch(message["method"], message.get("params", {}))}
        except NotImplementedError:
            response = {"error": {"code": -32601, "message": "Unknown method or resource"}}
        except (ValueError, TypeError, KeyError):
            response = {"error": {"code": -32602, "message": "Invalid parameters"}}
        except Exception as error:
            print(f"Git Graph: {type(error).__name__}", file=sys.stderr)
            response = {"error": {"code": -32603, "message": "Git Graph request failed"}}
        print(json.dumps({"jsonrpc": "2.0", "id": ident, **response}), flush=True)


if __name__ == "__main__":
    main()
