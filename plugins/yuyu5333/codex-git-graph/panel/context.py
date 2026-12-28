"""Resolve only caller cwd through the supported local thread metadata API."""
import atexit
import json
import os
from pathlib import Path
import selectors
import shutil
import subprocess
import threading
import time


class ContextReader:
    def __init__(self):
        self.process = None
        self.buffer = b""
        self.number = 0
        self.lock = threading.Lock()

    def close(self):
        process, self.process = self.process, None
        self.buffer = b""
        if process is None:
            return
        if process.stdin:
            process.stdin.close()
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        if process.stdout:
            process.stdout.close()

    def request(self, method, params):
        self.number += 1
        ident = self.number
        payload = {"jsonrpc": "2.0", "id": ident, "method": method, "params": params}
        self.process.stdin.write((json.dumps(payload) + "\n").encode())
        self.process.stdin.flush()
        deadline = time.monotonic() + 12
        with selectors.DefaultSelector() as selector:
            selector.register(self.process.stdout, selectors.EVENT_READ)
            while True:
                while b"\n" in self.buffer:
                    line, self.buffer = self.buffer.split(b"\n", 1)
                    response = json.loads(line)
                    if response.get("id") != ident:
                        continue
                    if "error" in response:
                        raise ValueError("Unable to read local directory metadata for the current conversation.")
                    return response["result"]
                remaining = deadline - time.monotonic()
                if remaining <= 0 or not selector.select(remaining):
                    raise TimeoutError("Timed out reading the current conversation directory.")
                chunk = os.read(self.process.stdout.fileno(), 65536)
                if not chunk:
                    raise OSError("The local conversation directory service has exited.")
                self.buffer += chunk

    def cwd(self, thread_id):
        if not isinstance(thread_id, str) or not thread_id.strip():
            raise ValueError("Missing current conversation ID; unable to determine the workspace. Open Git Graph from a local conversation panel.")
        with self.lock:
            try:
                if self.process is None or self.process.poll() is not None:
                    self.close()
                    executable = shutil.which("codex")
                    if executable is None:
                        executable = "/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex"
                    self.process = subprocess.Popen(
                        [executable, "app-server", "--stdio"], stdin=subprocess.PIPE,
                        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0)
                    self.request("initialize", {
                        "clientInfo": {"name": "git-graph-workspace", "version": "1.0.2"},
                        "capabilities": {"experimentalApi": True}})
                    self.process.stdin.write(b'{"jsonrpc":"2.0","method":"initialized"}\n')
                    self.process.stdin.flush()
                # Do not resume/start a thread, request turns, or retain other metadata.
                result = self.request("thread/read", {"threadId": thread_id, "includeTurns": False})
                directory = result["thread"]["cwd"]
                if not isinstance(directory, str) or not Path(directory).is_absolute():
                    raise ValueError("The current conversation did not provide a valid local working directory.")
                return Path(directory).resolve(strict=True)
            except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
                self.close()
                if isinstance(error, ValueError):
                    raise
                raise ValueError("Unable to read the current conversation working directory. Check the Codex CLI and conversation connection.") from None


reader = ContextReader()
atexit.register(reader.close)


def workspace(params):
    metadata = params.get("_meta") or {}
    return reader.cwd(metadata.get("threadId"))
