"""Read-only Git APIs shared by the loopback viewer and native MCP app."""
import base64
from collections import OrderedDict
import hashlib
import hmac
import secrets
import selectors
import threading
import time
import functools
import json
import os
from pathlib import Path
import re
import subprocess
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlsplit

STATIC = Path(__file__).resolve().parent

def git_environment():
    # Never inherit a caller's repository/index/config redirection. Disable network
    # and optional locks, including automatic partial-clone object downloads.
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0', GIT_PAGER='cat',
               GIT_NO_LAZY_FETCH='1', GIT_ALLOW_PROTOCOL='', LC_ALL='C')
    return env

def git_command(repo, args):
    return ['/usr/bin/git', '-C', str(repo), '--no-pager', '-c', 'color.ui=false',
           '-c', 'core.fsmonitor=false', '-c', 'core.commitGraph=false', *args]

def git(repo, *args, raw=False, timeout=20):
    output = subprocess.check_output(git_command(repo, args), env=git_environment(), stderr=subprocess.DEVNULL, timeout=timeout)
    return output if raw else output.decode('utf-8', 'replace')

def resolve_repos(paths):
    roots = []
    for path in paths:
        directory = Path(path).expanduser().resolve()
        if not directory.is_dir():
            raise ValueError('Repository directory does not exist: ' + str(directory))
        try:
            root = Path(git(directory, 'rev-parse', '--show-toplevel').strip()).resolve()
        except subprocess.SubprocessError as exc:
            raise ValueError('Not a working-tree Git repository: ' + str(directory)) from exc
        if root not in roots:
            roots.append(root)
    repos = {}
    for root in roots:
        name = root.name
        if any(p.name == name for p in roots if p != root):
            name = str(root)
        repos[name] = root
    return repos

# Only compact metadata/tips are retained, never the full commit history. An evicted
# snapshot fails explicitly rather than silently restarting at a moved reference.
_SNAPSHOTS = OrderedDict()
_SNAPSHOT_LOCK = threading.Lock()
_CURSOR_KEY = secrets.token_bytes(32)
_SNAPSHOT_MAX = 64
_SNAPSHOT_TTL = 1800

def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()

@functools.lru_cache(maxsize=16)
def tracking_counts(repo, pairs):
    """Batch only mismatched upstream tips. Reuse the result across status polls."""
    if not pairs or git(repo, 'rev-parse', '--is-shallow-repository', timeout=1).strip() == 'true':
        return {}
    # The second read must describe the same refs as the metadata snapshot.
    fmt = '%(refname)%09%(objectname)%09%(upstream)%09%(upstream:track,nobracket)'
    names = {'refs/heads/' + label for label, _, _, _ in pairs}
    names.update(upstream for _, _, upstream, _ in pairs)
    raw = git(repo, 'for-each-ref', '--format=' + fmt, *sorted(names), timeout=1)
    rows = [line.split('\t') for line in raw.splitlines()]
    objects = {ref: oid for ref, oid, _, _ in rows}
    counts = {}
    for ref, oid, upstream, track in rows:
        ahead = re.search(r'ahead ([0-9]+)', track)
        behind = re.search(r'behind ([0-9]+)', track)
        if ahead or behind:
            counts[(ref, oid, upstream, objects.get(upstream))] = (int(ahead[1]) if ahead else 0, int(behind[1]) if behind else 0)
    return counts

def branch_tracking(repo, upstreams, tips):
    result, pairs = {}, []
    for label, (upstream, remote) in upstreams.items():
        if not upstream:
            result[label] = dict(state='untracked')
        elif remote == '.' or not upstream.startswith('refs/remotes/'):
            result[label] = dict(state='local' if remote == '.' else 'unknown',
                                 upstream=upstream.removeprefix('refs/heads/'))
        else:
            other = tips.get(upstream.removeprefix('refs/'))
            oid = tips.get('heads/' + label)
            state = 'missing' if not other else 'synced' if oid == other else 'different'
            result[label] = dict(state=state, upstream=upstream[len('refs/remotes/'):])
            if state == 'different':
                pairs.append((label, oid, upstream, other))
    try:
        counts = tracking_counts(repo, tuple(pairs))
    except (OSError, subprocess.SubprocessError):
        # A slow comparison should never prevent opening the graph.
        return result
    for label, oid, upstream, other in pairs:
        key = ('refs/heads/' + label, oid, upstream, other)
        if key in counts:
            ahead, behind = counts[key]
            result[label].update(ahead=ahead, behind=behind,
                                 state='diverged' if ahead and behind else 'ahead' if ahead else 'behind')
    return result

def selected_branches(branch):
    """Keep the string transport for MCP and HTTP. Resolve names to OIDs before Git."""
    if not isinstance(branch, str):
        raise ValueError('Invalid branch selection')
    if branch in ('HEAD', 'ALL'):
        return []
    if branch.startswith('MULTI:'):
        try:
            names = json.loads(branch[6:])
        except (ValueError, RecursionError):
            raise ValueError('Invalid branch selection') from None
        if (not isinstance(names, list) or len(names) < 2 or
                any(not isinstance(n, str) or not n.startswith(('heads/', 'remotes/')) for n in names) or
                len(set(names)) != len(names)):
            raise ValueError('Invalid branch selection')
    else:
        names = [branch]
    if any(not re.fullmatch(r'(?:heads|remotes|tags)/[^\x00-\x20~^:?*\[\\]+', name) for name in names):
        raise ValueError('Invalid branch selection')
    return names

def metadata(repo, repos, branch='HEAD', deadline=None, allow_missing=False):
    deadline = deadline or time.monotonic() + 12
    def read(*args):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise ValueError('History metadata timed out; retry this selection')
        return git(repo, *args, timeout=remaining)
    selected = selected_branches(branch)
    try:
        head = read('rev-parse', '--verify', 'HEAD^{commit}').strip()
    except subprocess.CalledProcessError:
        head = ''
    try:
        current = read('symbolic-ref', 'HEAD').strip().removeprefix('refs/heads/')
    except subprocess.CalledProcessError:
        current = 'HEAD'
    refs = []
    commit_tips = {}
    upstreams = {}
    raw = read('for-each-ref', '--format=%(objectname)%09%(*objectname)%09%(refname)%09%(symref)%09%(objecttype)%09%(*objecttype)%09%(upstream)%09%(upstream:remotename)',
              'refs/heads', 'refs/remotes', 'refs/tags')
    for line in raw.splitlines():
        oid, deref, name, sym, kind_type, peeled_type, upstream, remote = line.split('\t')
        if sym:
            continue
        _, kind, label = name.split('/', 2)
        refs.append([deref or oid, kind, label])
        if kind == 'heads':
            upstreams[label] = (upstream, remote)
        if (peeled_type or kind_type) == 'commit':
            commit_tips[kind + '/' + label] = deref or oid
        elif kind_type == 'tag':
            # Nested annotated tags may need recursive peeling. Blob/tree tags
            # remain visible labels but do not add commits to ALL history.
            try:
                commit_tips[kind + '/' + label] = read('rev-parse', '--verify', name + '^{commit}').strip()
            except subprocess.CalledProcessError:
                pass
    missing = [name for name in selected if name not in commit_tips]
    if branch == 'HEAD':
        tips = [head] if head else []
    elif branch == 'ALL':
        tips = sorted(set(commit_tips.values()) | ({head} if head else set()))
    elif missing:
        if not allow_missing:
            if len(selected) > 1:
                raise ValueError('Selected branches unavailable. Edit the selection and retry.')
            raise ValueError('Selected branch or tag has no readable commit')
        tips = []
    else:
        tips = sorted({commit_tips[name] for name in selected})
    label = next(name for name, path in repos.items() if Path(path) == Path(repo))
    data = dict(repos=list(repos), repo=label, head=head, current=current, refs=refs, branch=branch)
    data['selectionMissing'] = bool(missing)
    data['missingBranches'] = missing
    data['tracking'] = branch_tracking(repo, upstreams, commit_tips)
    data['version'] = fingerprint([list(repos), label, head, current, refs, data['tracking']])
    data['selectionVersion'] = fingerprint(tips)
    return data, tips

def encode_cursor(payload):
    body = json.dumps(payload, separators=(',', ':')).encode()
    return base64.urlsafe_b64encode(body + hmac.digest(_CURSOR_KEY, body, 'sha256')).decode().rstrip('=')

def decode_cursor(token):
    try:
        if not isinstance(token, str) or len(token) > 8192:
            raise ValueError()
        value = base64.b64decode(token + '=' * (-len(token) % 4), altchars=b'-_', validate=True)
        body, signature = value[:-32], value[-32:]
        if not hmac.compare_digest(hmac.digest(_CURSOR_KEY, body, 'sha256'), signature):
            raise ValueError()
        payload = json.loads(body)
        if set(payload) != {'snapshot', 'repo', 'scope', 'offset', 'start'}:
            raise ValueError()
        if any(type(payload[k]) is not int or payload[k] < 0 for k in ('offset', 'start')):
            raise ValueError()
        return payload
    except (ValueError, TypeError, KeyError, UnicodeError):
        raise ValueError('Invalid history cursor') from None

def log_page(repo, tips, offset, count, timeout=12):
    if not tips:
        return []
    raw = git(repo, 'log', '--date-order', '--no-show-signature', '--no-decorate',
              '--max-count=' + str(count), '--skip=' + str(offset),
              '--format=%H%x00%P%x00%an%x00%aI%x00%s', '-z', *tips, '--', timeout=timeout).split('\0')
    rows = []
    for i in range(0, len(raw)-4, 5):
        oid, parents, author, date, subject = raw[i:i+5]
        rows.append([oid, parents.split(), author, date, subject])
    return rows

def search_page(repo, tips, offset, limit, needle, labels, deadline):
    """One streaming walk; stop/reap Git at lookahead or deadline, never buffer history."""
    if not tips:
        return [], None
    args = ['log', '--date-order', '--no-show-signature', '--no-decorate',
            '--max-count=2147483647', '--skip=' + str(offset),
            '--format=%H%x00%P%x00%an%x00%aI%x00%s', '-z', *tips, '--']
    cmd = git_command(repo, args)
    rows, fields, pending = [], [], b''
    process = subprocess.Popen(cmd, env=git_environment(), stdout=subprocess.PIPE,
                               stderr=subprocess.DEVNULL)
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ)
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0 or not selector.select(remaining):
                    raise ValueError('History search timed out; narrow the search and retry')
                chunk = os.read(process.stdout.fileno(), 65536)
                if not chunk:
                    process.wait(timeout=max(.01, deadline-time.monotonic()))
                    if process.returncode:
                        raise ValueError('History snapshot is no longer readable; reload this selection')
                    return rows, None
                pending += chunk
                while b'\0' in pending:
                    field, pending = pending.split(b'\0', 1)
                    fields.append(field.decode('utf-8', 'replace'))
                    if len(fields) != 5:
                        continue
                    oid, parents, author, date, subject = fields
                    fields = []
                    if needle in ' '.join([oid, author, subject, *labels.get(oid, [])]).lower():
                        if len(rows) == limit:
                            return rows, offset
                        rows.append([oid, parents.split(), author, date, subject])
                    offset += 1
    finally:
        if process.poll() is None:
            process.kill()
        process.wait()
        process.stdout.close()

def history(repo, repos, branch='HEAD', cursor='', limit='50', query=''):
    if not re.fullmatch(r'[0-9]{1,3}', str(limit)) or not 12 <= int(limit) <= 100:
        raise ValueError('History limit must be between 12 and 100')
    if not isinstance(query, str) or len(query) > 4096:
        raise ValueError('Invalid history search')
    limit = int(limit)
    repo_key = str(Path(repo).resolve())
    # A large selection and a long search must not overflow the bounded cursor.
    scope = fingerprint([branch, query])
    now = time.monotonic()
    deadline = now + 12
    if cursor:
        position = decode_cursor(cursor)
        if position['repo'] != repo_key or position['scope'] != scope:
            raise ValueError('Cursor does not match repository, branch or search')
        snapshot_id = position['snapshot']
        with _SNAPSHOT_LOCK:
            snapshot = _SNAPSHOTS.get(snapshot_id)
        if snapshot is None or now - snapshot['created'] > _SNAPSHOT_TTL:
            raise ValueError('History snapshot expired; reload this selection')
        offset, start = position['offset'], position['start']
    else:
        data, tips = metadata(repo, repos, branch, deadline)
        snapshot = dict(data=data, tips=tips, created=now)
        snapshot_id = secrets.token_urlsafe(24)
        with _SNAPSHOT_LOCK:
            for key in list(_SNAPSHOTS):
                if now - _SNAPSHOTS[key]['created'] > _SNAPSHOT_TTL:
                    del _SNAPSHOTS[key]
            _SNAPSHOTS[snapshot_id] = snapshot
            while len(_SNAPSHOTS) > _SNAPSHOT_MAX:
                _SNAPSHOTS.popitem(last=False)
        offset, start = 0, 0
    labels = {}
    for oid, _, label in snapshot['data']['refs']:
        labels.setdefault(oid, []).append(label)
    needle = query.strip().lower()
    if needle:
        rows, next_offset = search_page(repo, snapshot['tips'], offset, limit, needle, labels, deadline)
    else:
        batch = log_page(repo, snapshot['tips'], offset, limit + 1, max(.01, deadline-time.monotonic()))
        rows = batch[:limit]
        next_offset = offset + limit if len(batch) > limit else None
    next_cursor = None
    if next_offset is not None:
        next_cursor = encode_cursor(dict(snapshot=snapshot_id, repo=repo_key, scope=scope,
                                         offset=next_offset, start=start + len(rows)))
    return dict(snapshot['data'], repos=list(repos), rows=rows, query=query,
                snapshot=snapshot_id, nextCursor=next_cursor, hasMore=next_cursor is not None, start=start)

@functools.lru_cache(maxsize=128)
def files(repo, oid, parent):
    parents = git(repo, 'show', '-s', '--no-show-signature', '--format=%P', oid).split()
    if (parents and parent not in parents) or (not parents and parent):
        raise ValueError('Parent must be an immediate parent of this commit')
    opts = ['diff-tree', '--no-commit-id', '--no-ext-diff', '--no-textconv', '-r', '-M', '--root']
    revs = ([parent] if parent else []) + [oid]
    raw = git(repo, *opts, '--name-status', '-z', *revs, '--', raw=True).split(b'\0')
    paths = []
    it = iter(raw[:-1])
    for status in it:
        names = [os.fsdecode(next(it))]
        if status.startswith((b'R', b'C')):
            names.append(os.fsdecode(next(it)))
        paths.append([status.decode(), *names])
    return git(repo, 'show', '-s', '--no-show-signature', '--format=%b', oid).strip(), paths, opts, revs

# Working changes are deliberately independent of history snapshots. Tokens identify
# paths only within a repository/group; versions identify the observed index/tree.
_PATCH_LIMIT = 450000

def working_path(path):
    if not path or path.startswith('/') or '\0' in path or any(p in ('', '.', '..') for p in path.split('/')):
        raise ValueError('Unsafe working-tree path')
    return path

def working_stat(repo, path):
    working_path(path)
    try:
        value = os.lstat(Path(repo) / path)
        return [value.st_mode, value.st_size, value.st_mtime_ns, value.st_ctime_ns, value.st_ino, value.st_dev]
    except FileNotFoundError:
        return None

def working(repo, repos):
    raw = git(repo, 'status', '--porcelain=v2', '-z', '--untracked-files=all',
              '--ignore-submodules=none', '--renames', raw=True)
    staged, unstaged, stats = [], [], []
    records = iter(raw.split(b'\0'))
    for record in records:
        if not record or record.startswith(b'! '):
            continue
        if record.startswith(b'? '):
            xy, paths, score, untracked = '??', [os.fsdecode(record[2:])], '', True
        elif record.startswith((b'1 ', b'2 ', b'u ')):
            kind = record[:1]
            fields = record.split(b' ', {b'1': 8, b'2': 9, b'u': 10}[kind])
            xy, paths, untracked = fields[1].decode('ascii'), [os.fsdecode(fields[-1])], False
            score = fields[-2].decode('ascii') if kind == b'2' else ''
            if kind == b'2':
                try:
                    paths.insert(0, os.fsdecode(next(records)))
                except StopIteration:
                    raise ValueError('Incomplete working-tree status') from None
        else:
            raise ValueError('Unsupported working-tree status')
        for path in paths:
            stats.append([working_path(path), working_stat(repo, path)])
        for group, column, rows in [('staged', 0, staged), ('unstaged', 1, unstaged)]:
            status = xy[column]
            if status == '.' or (untracked and group == 'staged'):
                continue
            # A staged rename plus an unstaged edit compares only its new path.
            selected = paths if status in ('R', 'C') else [paths[-1]]
            token = hmac.digest(_CURSOR_KEY, json.dumps([str(Path(repo).resolve()), group, selected],
                                ensure_ascii=True).encode(), 'sha256').hex()
            rows.append(dict(id=token, status=score if score.startswith(status) else status,
                             paths=selected, untracked=untracked))
    try:
        head = git(repo, 'rev-parse', '--verify', 'HEAD').strip()
    except subprocess.CalledProcessError:
        head = ''
    index_path = Path(git(repo, 'rev-parse', '--git-path', 'index').strip())
    if not index_path.is_absolute():
        index_path = Path(repo) / index_path
    try:
        index_stat = index_path.stat()
        index = [index_stat.st_ino, index_stat.st_size, index_stat.st_mtime_ns, index_stat.st_ctime_ns]
    except FileNotFoundError:
        index = None
    version = fingerprint([raw.hex(), stats, head, index])
    label = next(name for name, path in repos.items() if Path(path) == Path(repo))
    return dict(repos=list(repos), repo=label, workingVersion=version, staged=staged, unstaged=unstaged)

def bounded_patch(repo, args):
    """Read a bounded prefix and reap Git even for very large per-file diffs."""
    process = subprocess.Popen(git_command(repo, args), env=git_environment(), stdout=subprocess.PIPE,
                               stderr=subprocess.DEVNULL)
    output = bytearray()
    deadline = time.monotonic() + 12
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ)
            while len(output) <= _PATCH_LIMIT * 4:
                remaining = deadline - time.monotonic()
                if remaining <= 0 or not selector.select(remaining):
                    raise ValueError('Working patch timed out; retry')
                chunk = os.read(process.stdout.fileno(), min(65536, _PATCH_LIMIT * 4 + 1 - len(output)))
                if not chunk:
                    process.wait(timeout=max(.01, deadline - time.monotonic()))
                    if process.returncode:
                        raise ValueError('Working patch is no longer readable; refresh changes')
                    break
                output.extend(chunk)
        text = output.decode('utf-8', 'replace')
        return text[:_PATCH_LIMIT], len(text) > _PATCH_LIMIT
    finally:
        if process.poll() is None:
            process.kill()
        process.wait()
        process.stdout.close()

def untracked_patch(repo, path):
    # Walk with directory descriptors and O_NOFOLLOW so a symlink (including an
    # ancestor changed during a race) can never redirect reads outside the repo.
    parts = working_path(path).split('/')
    directory = os.open(repo, os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in parts[:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
            os.close(directory)
            directory = child
        info = os.stat(parts[-1], dir_fd=directory, follow_symlinks=False)
        import stat
        if stat.S_ISLNK(info.st_mode):
            data = os.fsencode(os.readlink(parts[-1], dir_fd=directory))
            mode = '120000'
        elif stat.S_ISREG(info.st_mode):
            descriptor = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
            with os.fdopen(descriptor, 'rb') as stream:
                if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                    raise ValueError('Unsupported working-tree file type')
                data = stream.read(_PATCH_LIMIT + 1)
            mode = '100755' if info.st_mode & 0o111 else '100644'
        else:
            raise ValueError('Unsupported working-tree file type')
    finally:
        os.close(directory)
    name = json.dumps('b/' + path, ensure_ascii=True)
    prefix = 'diff --git ' + json.dumps('a/' + path, ensure_ascii=True) + ' ' + name + '\nnew file mode ' + mode + '\n'
    binary = b'\0' in data[:8192]
    if binary:
        return prefix + 'Binary files /dev/null and ' + name + ' differ\n', False, True
    lines = data.decode('utf-8', 'replace').splitlines(keepends=True)
    patch = prefix
    if lines:
        patch += '--- /dev/null\n+++ ' + name + '\n@@ -0,0 +1,' + str(len(lines)) + ' @@\n'
    for line in lines:
        patch += '+' + line
        if not line.endswith('\n'):
            patch += '\n\\ No newline at end of file\n'
    return patch[:_PATCH_LIMIT], len(data) > _PATCH_LIMIT or len(patch) > _PATCH_LIMIT, False

def working_patch(repo, repos, params):
    group, token, version = (params.get(key) for key in ('group', 'file', 'workingVersion'))
    if group not in ('staged', 'unstaged'):
        raise ValueError('Working patch group must be staged or unstaged')
    if not isinstance(version, str) or not re.fullmatch('[a-f0-9]{64}', version):
        raise ValueError('Missing or invalid workingVersion; refresh changes')
    if not isinstance(token, str) or not re.fullmatch('[a-f0-9]{64}', token):
        raise ValueError('Invalid working file token; refresh changes')
    before = working(repo, repos)
    if version != before['workingVersion']:
        raise ValueError('Working changes changed; refresh changes before opening this patch')
    entry = next((row for row in before[group] if hmac.compare_digest(row['id'], token)), None)
    if entry is None:
        raise ValueError('Unknown working file token; refresh changes')
    if entry['untracked']:
        patch, truncated, binary = untracked_patch(repo, entry['paths'][0])
    else:
        args = ['--literal-pathspecs', 'diff', '--no-ext-diff', '--no-textconv', '--no-color',
                '--ignore-submodules=none', '--patch', '-M']
        if group == 'staged':
            args.append('--cached')
        patch, truncated = bounded_patch(repo, [*args, '--', *entry['paths']])
        binary = 'Binary files ' in patch or 'GIT binary patch' in patch
    after = working(repo, repos)
    if version != after['workingVersion']:
        raise ValueError('Working changes changed while reading patch; refresh changes')
    return dict(patch=patch, truncated=truncated, binary=binary, workingVersion=version)

def read_api(repos, route, params):
    """Return JSON-compatible data; repositories are explicitly supplied by host."""
    if not repos:
        raise ValueError('No repository configured')
    name = params.get('repo') or next(iter(repos))
    repo = Path(repos[name])
    if route == 'history':
        return history(repo, repos, **{k: params[k] for k in ('branch', 'cursor', 'limit', 'query') if k in params})
    if route == 'status':
        data = metadata(repo, repos, params.get('branch', 'HEAD'), allow_missing=True)[0]
        changes = working(repo, repos)
        return dict(data, workingVersion=changes['workingVersion'],
                    workingCounts={group: len(changes[group]) for group in ('staged', 'unstaged')})
    if route == 'working':
        return working(repo, repos)
    if route == 'working_patch':
        return working_patch(repo, repos, params)
    if route not in ('files', 'patch'):
        raise ValueError('Unknown API route')
    oid = params['id']
    parent = params.get('parent', '')
    if not re.fullmatch(r'(?:[a-f0-9]{40}|[a-f0-9]{64})', oid) or (parent and not re.fullmatch(r'(?:[a-f0-9]{40}|[a-f0-9]{64})', parent)):
        raise ValueError('Invalid commit ID')
    body, paths, opts, revs = files(repo, oid, parent)
    if route == 'files':
        return dict(body=body, files=paths)
    idx = int(params['file'])
    if not 0 <= idx < len(paths):
        raise ValueError('Invalid file index')
    patch = git(repo, '--literal-pathspecs', *opts, '--patch', *revs, '--', *paths[idx][1:])
    return dict(patch=patch[:450000], truncated=len(patch) > 450000)

class Viewer(BaseHTTPRequestHandler):
    def allowed(self):
        ours = '127.0.0.1:' + str(self.server.server_port)
        return (self.headers.get('Host') == ours
                and self.headers.get('Origin', 'http://' + ours) == 'http://' + ours
                and self.headers.get('Sec-Fetch-Site', 'same-origin') in ('same-origin', 'none'))

    def authorized(self):
        import hmac
        return hmac.compare_digest(self.headers.get('X-Git-Graph-Token', ''), self.server.token)

    def do_GET(self):
        if not self.allowed():
            self.send_error(403)
            return
        u = urlsplit(self.path)
        if u.path == '/_health':
            if not self.authorized():
                self.send_error(403)
                return
            self.send(json.dumps(self.server.identity).encode(), 'application/json')
            return
        if u.path == '/':
            self.send((STATIC / 'index.html').read_bytes(), 'text/html; charset=utf-8')
            return
        if u.path == '/favicon.ico':
            self.send(b'', 'image/x-icon')
            return
        if u.path not in ('/history', '/status', '/files', '/patch', '/working', '/working_patch'):
            self.send_error(404)
            return
        try:
            params = {k: v[0] for k, v in parse_qs(u.query).items()}
            res = read_api(self.server.repos, u.path[1:], params)
            self.send(json.dumps(res).encode(), 'application/json')
        except (KeyError, ValueError, IndexError, subprocess.SubprocessError, StopIteration, OSError) as error:
            message = str(error) if isinstance(error, ValueError) else 'History unavailable'
            self.send(json.dumps({'error': message}).encode(), 'application/json', status=400)

    def do_POST(self):
        if self.path != '/_stop' or not self.allowed() or not self.authorized():
            self.send_error(403)
            return
        self.send(b'{}', 'application/json')
        import threading
        threading.Thread(target=self.server.shutdown, daemon=True).start()

    def send(self, data, ctype, status=200):
        self.send_response(status)
        self.send_header('Content-Type', ctype)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass
