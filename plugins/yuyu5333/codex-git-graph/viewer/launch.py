#!/usr/bin/env python3
"""Start/reuse or safely stop a detached, local-only Git Graph service."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time
from http.server import ThreadingHTTPServer
from urllib.request import ProxyHandler, Request, build_opener

sys.dont_write_bytecode = True
from history import Viewer, git_environment, resolve_repos

PROTOCOL = 1
OPENER = build_opener(ProxyHandler({}))

def state_root():
    configured = os.environ.get('GIT_GRAPH_STATE_DIR')
    if configured:
        root = Path(configured).expanduser().resolve()
    elif sys.platform == 'darwin':
        root = Path.home() / 'Library' / 'Caches' / 'codex-git-graph'
    else:
        root = Path(os.environ.get('XDG_STATE_HOME', str(Path.home() / '.local' / 'state'))) / 'codex-git-graph'
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    if root.stat().st_uid != os.getuid():
        raise ValueError('State directory must be owned by the current user')
    if root.stat().st_mode & 0o077:
        raise ValueError('State directory must be private (permissions 0700): ' + str(root))
    return root

def key_for(repos):
    return hashlib.sha256(json.dumps(sorted(str(p) for p in repos.values())).encode()).hexdigest()[:32]

def read_state(path):
    try:
        value = json.loads(path.read_text())
        if not isinstance(value, dict):
            return None
        if (value.get('protocol') != PROTOCOL or not isinstance(value.get('port'), int)
                or not 1 <= value['port'] <= 65535
                or not isinstance(value.get('token'), str) or len(value['token']) != 64):
            return None
        return value
    except (OSError, ValueError, TypeError):
        return None

def request(state, route, method='GET'):
    req = Request('http://127.0.0.1:%d/%s' % (state['port'], route),
                  headers={'X-Git-Graph-Token': state['token']}, method=method)
    with OPENER.open(req, timeout=1) as response:
        return json.loads(response.read(65536))

def alive(state, key, repos):
    if not state or state.get('key') != key or state.get('repos') != {n: str(p) for n, p in repos.items()}:
        return False
    try:
        return request(state, '_health') == state
    except (OSError, ValueError):
        return False

def serve(args, repos):
    root = state_root()
    key = key_for(repos)
    path = root / (key + '.json')
    # Port 0 asks the OS for an available loopback port.
    server = ThreadingHTTPServer(('127.0.0.1', 0), Viewer)
    server.daemon_threads = True
    server.repos = repos
    server.token = args.token
    server.identity = dict(protocol=PROTOCOL, key=key, repos={n: str(p) for n, p in repos.items()},
                           port=server.server_port, pid=os.getpid(), token=args.token)
    temporary = root / (key + '.' + args.token + '.tmp')
    try:
        with open(str(temporary), 'x') as handle:
            os.chmod(str(temporary), 0o600)
            json.dump(server.identity, handle)
        os.replace(str(temporary), str(path))
        server.serve_forever(poll_interval=0.1)
    finally:
        server.server_close()
        if read_state(path) == server.identity:
            path.unlink()
        if temporary.exists():
            temporary.unlink()

def launch(action, repos):
    root = state_root()
    key = key_for(repos)
    path = root / (key + '.json')
    with open(str(root / (key + '.lock')), 'a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = read_state(path)
        if action == 'stop':
            if alive(state, key, repos):
                request(state, '_stop', 'POST')
                deadline = time.monotonic() + 10
                while time.monotonic() < deadline:
                    if read_state(path) != state:
                        return
                    time.sleep(0.05)
                raise RuntimeError('Service did not confirm shutdown; no process was force-killed')
            # Unverified process is never signalled or killed.
            return
        if alive(state, key, repos):
            print('http://127.0.0.1:%d/' % state['port'])
            return
        token = secrets.token_hex(32)
        command = [sys.executable, '-B', str(Path(__file__).resolve()), '_serve', '--token', token]
        for repo in repos.values():
            command += ['--repo', str(repo)]
        environment = git_environment()
        environment['GIT_GRAPH_STATE_DIR'] = str(root)
        with open(str(root / (key + '.log')), 'ab', buffering=0) as log:
            child = subprocess.Popen(command, cwd=str(Path(__file__).resolve().parent), env=environment,
                                     stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                                     start_new_session=True, close_fds=True)
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            state = read_state(path)
            if state and state.get('token') == token and alive(state, key, repos):
                print('http://127.0.0.1:%d/' % state['port'])
                return
            if child.poll() is not None:
                raise RuntimeError('Service exited; see ' + str(root / (key + '.log')))
            time.sleep(0.05)
        raise RuntimeError('Service startup timed out; see ' + str(root / (key + '.log')))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['open', 'stop', '_serve'])
    parser.add_argument('--repo', action='append', help='Explicit repository (repeatable); defaults to current repository')
    parser.add_argument('--token', help=argparse.SUPPRESS)
    args = parser.parse_args()
    try:
        repos = resolve_repos(args.repo or [os.getcwd()])
        if args.action == '_serve':
            if not args.token or len(args.token) != 64:
                raise ValueError('Internal service requires a token')
            serve(args, repos)
        else:
            launch(args.action, repos)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print('Git Graph: ' + str(exc), file=sys.stderr)
        return 1
    return 0

if __name__ == '__main__':
    sys.exit(main())
