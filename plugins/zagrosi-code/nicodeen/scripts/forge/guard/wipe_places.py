"""Whether a tool such as docker, kubectl, ssh or aws works on this computer or another."""

from __future__ import annotations

import hashlib
import os
import re
from itertools import takewhile

from .shell_reader import ShellReader
from .wipe_addresses import LOOPBACK, address_host, bare_host, is_local
from .wipe_calls import UNKNOWN, VALUED, Call, first_operand, option_value, text_matches
from .wipe_settings import possible_environments, settings_text, told_at_start
from .wipe_tools import CLOUD, CONTAINERS, ENGINE_COMMANDS, PLACES

SSH_VALUED = frozenset(f"-{letter}" for letter in "BbcDEeFIiJLlmOopPQRSWw")
LOCAL_CLUSTER = r"(?:kind|k3d|colima|minikube)(?:-.*)?|docker-desktop|docker-for-desktop|orbstack|rancher-desktop|microk8s"


def _engines(context: ShellReader, call: Call, given: dict[str, str]) -> list[str]:
    """Where the container engine of a command may run, as an address, "" for the usual place: its options decide, then the environment,
    then its own files. An option with a name counts before any address, and `default` is no name."""
    podman, home, names = call.tool == "podman", context.home or "", []
    options = list(takewhile(lambda word: word not in ENGINE_COMMANDS, call.words))
    name, host = option_value(options, "-c", "--context", "--connection"), option_value(options, "-H", "--host", "--url")
    folder = option_value(options, "--config") or given.get("DOCKER_CONFIG") or context.path.join(home, ".docker")
    if podman:
        folder = context.path.join(home, ".config", "containers")

    def kept(*parts: str) -> str:
        return settings_text(context.resolve(context.path.join(folder, *parts), call.cwd or context.cwd))

    if name in ("", "default") and not host:  # Docker goes by DOCKER_HOST before DOCKER_CONTEXT, and its pages say the reverse: both count.
        host = given.get("CONTAINER_HOST" if podman else "DOCKER_HOST", "")
        name = name or given.get("CONTAINER_CONNECTION" if podman else "DOCKER_CONTEXT", "")
    if not name and not host:
        names = _chosen(context, r"context\s+use|system\s+connection\s+default", r"--config\b|DOCKER_CONFIG", re.findall(
            r'"(?:currentContext|Default)"\s*:\s*"([^"]+)"', kept("podman-connections.json" if podman else "config.json")))
    # Docker keeps the address of each under a hash of its name.
    found = [re.findall(rf'"{re.escape(name)}"\s*:\s*\{{[^{{}}]*?"URI"\s*:\s*"([^"]+)"', kept("podman-connections.json")) if podman else
             re.findall(r'"Host"\s*:\s*"([^"]+)"', kept("contexts", "meta", hashlib.sha256(name.encode()).hexdigest(), "meta.json"))
             for name in [name, *names] if name not in ("", "default")]
    return [host, *(addresses[0] if addresses else UNKNOWN for addresses in found)]


def _chosen(context: ShellReader, does: str, files: str, kept: list[str]) -> list[str]:
    """The names a client may go by: the last one the call chooses for it, else the one its settings keep. Where the call speaks of other
    settings files, it may have changed another than the client reads, and all count."""
    used = text_matches(rf"\b(?:{does})\s+[\"']?([^\s\"';&|]+)", context.command_text)
    return used[-1:] if used and not re.search(files, context.command_text) else [*used, *kept[:1]]


def works_here(context: ShellReader, call: Call) -> bool:
    """Whether a tool works on this computer, whichever environment it starts with."""
    return all(_runs_here(context, call, given) for given in possible_environments(told_at_start(context, call), context.env))


def _runs_here(context: ShellReader, call: Call, given: dict[str, str]) -> bool:
    """Whether a tool works on this computer: over `ssh localhost`, on an emulator, or on a cluster or container engine that runs here."""
    words, join = call.words, context.path.join
    if call.tool == "ssh":
        at = first_operand(words, SSH_VALUED)
        if re.search(r"(?:^| )-J|proxy(?:jump|command)|hostname", " ".join(words[1:at]), re.IGNORECASE):  # The host is one that another computer sees.
            return False
        return re.fullmatch(rf"(?:ssh://)?(?:[^@]*@)?(?:{LOOPBACK})(?::\d+)?/?", "".join(words[at:at + 1]), re.IGNORECASE) is not None
    if call.tool == "aws":  # LocalStack's guide keeps its address in a profile.
        service = "".join(words[first_operand(words, VALUED):][:1]).removesuffix("api").upper()
        profile = option_value(words, "--profile") or given.get("AWS_PROFILE") or given.get("AWS_DEFAULT_PROFILE") or "default"
        kept = settings_text(context.resolve(given.get("AWS_CONFIG_FILE") or join(context.home or "", ".aws", "config"), call.cwd or context.cwd))
        section = re.findall(rf"(?ms)^\[(?:profile[ \t]+)?{re.escape(profile)}\](.*?)(?=^\[|\Z)", kept)
        own = dict(re.findall(r"(?m)^(\w+)[ \t]*=[ \t]*(\S+)", "".join(section[:1])))
        ignored = given.get("AWS_IGNORE_CONFIGURED_ENDPOINT_URLS") or own.get("ignore_configured_endpoint_urls") or ""
        url = option_value(words, "--endpoint-url") or ignored.lower() != "true" and (
            given.get(f"AWS_ENDPOINT_URL_{service}") or given.get("AWS_ENDPOINT_URL") or own.get("endpoint_url"))
        return bool(url) and is_local(address_host(url, "https?") or UNKNOWN)
    if call.tool == "firebase":
        host = given.get("FIRESTORE_EMULATOR_HOST" if "firestore:delete" in words else "FIREBASE_DATABASE_EMULATOR_HOST")
        return bool(host) and is_local(bare_host(host))
    if call.tool in ("kubectl", "oc"):
        words = words[:words.index("--")] if "--" in words else words
        if server := option_value([word for word in words if not re.match("-[^-s]", word)], "-s", "--server"):  # No `s` of `-nshop`.
            return is_local(address_host(server, "https?") or UNKNOWN)
        files = option_value(words, "--kubeconfig") or given.get("KUBECONFIG") or join(context.home or "", ".kube", "config")
        kept = [name for file in files.split(os.pathsep) for name in re.findall(  # The first of them to name one counts.
            r"(?m)^current-context:\s*[\"']?([^\s\"']+)", settings_text(context.resolve(file, call.cwd or context.cwd)))]
        name = option_value(words, "--cluster") or option_value(words, "--context")
        return all(re.fullmatch(LOCAL_CLUSTER, one) for one in ([name] if name else _chosen(context, "use-context|kubectx", "(?i)kubeconfig", kept) or [""]))
    if call.tool in CONTAINERS:
        return all(re.fullmatch(rf"|(?:unix|npipe|fd):.*|(?:tcp|ssh|https?)://(?:[^@/]*@)?(?:{LOOPBACK})(?::\d+)?(?:/.*)?", place)
                   for place in _engines(context, call, given))
    return call.tool not in CLOUD and call.tool not in PLACES


def remote_runner(context: ShellReader, around: tuple[Call, ...]) -> str:
    """The first of the commands around another that runs it on another computer, "" where none does."""
    return next((outer.tool for outer in around if not works_here(context, outer)), "")
