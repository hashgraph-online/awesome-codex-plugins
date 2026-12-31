"""Versioned records and explicit protocol upgrades preserve shared ownership."""
from copy import deepcopy
import json

import pytest

from forge_test_helpers import load_zagrosi_module
from test_compact_plan import SECTION, make_plan
from test_compatibility_checks import contract
from test_team_dependency_workflows import INPUTS, assert_warning, declare
from test_team_workflows import call
from test_team_collaboration import git, join_pair, repositories, team
from test_team_git import client
from test_team_state import BOARD, FIRST, board, session


def legacy_pair(team, repositories, ref=None):
    first, second, _ = repositories
    forge = team.forge
    ref = ref or forge.policy.TEAM_REFS[0]
    forge.team_git.GitBoard(forge.team_git.Repository.discover(first), ref=ref).write(board(), None, lambda receipt: None)
    for root in (first, second):
        local = forge.team_config.LocalTeam(forge.team_git.Repository.discover(root))
        local.write_marker(BOARD, ref)
        team(root, 'join', '--name', root.name)
    return first, second


def local_state(team, root):
    local = team.forge.team_config.LocalTeam(team.forge.team_git.Repository.discover(root))
    return local, local.load()


def remote_head(repositories):
    return git(repositories[2], 'rev-parse', 'refs/heads/nicodeen/team')


def unknown_push(*args):
    return {'returncode': 124, 'stdout': '', 'stderr': '', 'timed_out': True}


@pytest.mark.parametrize('version', [1, 2])
def test_board_round_trip_keeps_version_and_independent_values(version):
    state = load_zagrosi_module().team_state
    row = session()
    if version == 2:
        row['dependencies'] = {'paths': ['lib/api.py'], 'complete': False}
    original = {**board(**{FIRST: row}), 'version': version}
    before = deepcopy(original)
    result = state.validate_board(original)
    assert result == original == before
    again = state.validate_board(json.loads(json.dumps(result)))
    assert again == result
    again['sessions'][FIRST]['paths'].append('tests')
    if version == 2:
        again['sessions'][FIRST]['dependencies']['paths'].append('lib/other.py')
    assert result == original == before


def test_v1_cannot_smuggle_dependency_metadata():
    state = load_zagrosi_module().team_state
    value = board(**{FIRST: session(dependencies={'paths': ['lib/api.py'], 'complete': True})})
    with pytest.raises(state.TeamError) as failed:
        state.validate_board(value)
    assert failed.value.code == 'team-invalid-board'


@pytest.mark.parametrize('metadata', [
    None, {}, {'paths': ['lib/api.py']},
    {'paths': ['lib/api.py'], 'complete': 1},
    {'paths': ['lib/api.py'], 'complete': True, 'extra': 'ignored'},
    {'paths': [], 'complete': False},
    {'paths': ('lib/api.py',), 'complete': True},
    {'paths': ['../private'], 'complete': True},
])
def test_v2_dependency_metadata_is_strict(metadata):
    state = load_zagrosi_module().team_state
    value = {**board(**{FIRST: session(dependencies=metadata)}), 'version': 2}
    before = deepcopy(value)
    with pytest.raises(state.TeamError) as failed:
        state.validate_board(value)
    assert failed.value.code in {'team-invalid-board', 'team-invalid-path'}
    assert value == before


def test_dependency_paths_normalize_without_becoming_write_reservations():
    state = load_zagrosi_module().team_state
    row = session(dependencies={'paths': ['lib\\api.py', './lib/api.py', 'tests//api.py'], 'complete': False})
    result = state.validate_board({**board(**{FIRST: row}), 'version': 2})
    assert result['sessions'][FIRST]['dependencies'] == {
        'paths': ['lib/api.py', 'tests/api.py'], 'complete': False}
    assert result['sessions'][FIRST]['paths'] == ['src/auth.py']
    paths = [f'lib/file-{index:03}.py' for index in range(256)]
    row['dependencies']['paths'] = paths
    assert state.validate_board({**board(**{FIRST: row}), 'version': 2})['sessions'][FIRST]['dependencies']['paths'] == paths
    row['dependencies']['paths'] = [*paths, 'lib/extra.py']
    with pytest.raises(state.TeamError):
        state.validate_board({**board(**{FIRST: row}), 'version': 2})


def test_dependency_aliases_count_toward_existing_path_limit(tmp_path):
    state = load_zagrosi_module().team_state
    (tmp_path / 'target').mkdir()
    try:
        (tmp_path / 'alias').symlink_to('target', target_is_directory=True)
    except OSError:
        pytest.skip('Directory symlinks unavailable')
    empty = {**board(), 'version': 2}
    row = session(dependencies={'paths': ['alias'], 'complete': True})
    result = state.with_session(empty, FIRST, row, root=tmp_path)
    assert result['sessions'][FIRST]['dependencies']['paths'] == ['alias', 'target']
    row['dependencies']['paths'] = ['alias', *[f'file-{index:03}' for index in range(255)]]
    with pytest.raises(state.TeamError) as failed:
        state.with_session(empty, FIRST, row, root=tmp_path)
    assert failed.value.code == 'team-invalid-path'
    assert empty == {**board(), 'version': 2}


def test_dependency_metadata_counts_toward_board_byte_limit():
    state = load_zagrosi_module().team_state
    rows = {f'{index + 1:032x}': session(paths=[], dependencies={
        'paths': [f'lib/{item:03}/' + 'x' * 990 for item in range(100)], 'complete': True})
        for index in range(12)}
    with pytest.raises(state.TeamError) as failed:
        state.validate_board({**board(**rows), 'version': 2})
    assert failed.value.code == 'team-invalid-board'


@pytest.mark.parametrize('version', [1, 2])
def test_public_mutations_and_cache_reopen_keep_observed_version(team, repositories, version):
    first, _ = legacy_pair(team, repositories) if version == 1 else join_pair(team, repositories)
    started = team(first, 'start', '--task', 'Ordinary work', '--path', 'src/a.py')
    updated = team(first, 'update', '--session', started['session']['id'], '--note', 'Still working')
    assert started['protocol_version'] == updated['protocol_version'] == version
    assert client(team.forge, first).read().board['version'] == version
    local, saved = local_state(team, first)
    reopened = team.forge.team_config.LocalTeam(team.forge.team_git.Repository.discover(first)).load()
    assert reopened == saved and saved['version'] == 1
    assert saved['cache']['board']['version'] == version
    assert json.loads((first / '.nicodeen/team.json').read_text())['version'] == 1
    assert team(first, 'status', '--offline')['protocol_version'] == version
    with local.locked():
        saved['cache'] = None
        local.save(saved)
    uncached = team(first, 'status', '--offline')
    assert uncached['protocol_version'] is None and uncached['clearance'] is False
    finished = team(first, 'finish', '--session', started['session']['id'], '--note', 'Complete')
    assert finished['protocol_version'] == version
    assert client(team.forge, first).read().board['version'] == version


@pytest.mark.parametrize('action', ['start', 'update'])
def test_explicit_upgrade_is_one_atomic_actor_operation(team, repositories, action):
    first, second = legacy_pair(team, repositories)
    peer = team(second, 'start', '--task', 'Peer work', '--path', 'src/peer.py')['session']
    actor = (team(first, 'start', '--task', 'Actor work', '--path', 'src/actor.py')['session']
             if action == 'update' else None)
    before = client(team.forge, first).read()
    local, saved = local_state(team, first)
    marker = (first / '.nicodeen/team.json').read_bytes()
    args = (['--session', actor['id'], '--note', 'Upgraded'] if actor else
            ['--task', 'Actor work', '--path', 'src/actor.py'])
    result = team(first, action, *args, '--upgrade-protocol', '--expect', before.revision)
    after = client(team.forge, first).read()
    assert result['published'] and result['protocol_version'] == 2
    assert after.board['version'] == 2 and after.board['board_id'] == before.board['board_id']
    assert after.board['sessions'][peer['id']] == before.board['sessions'][peer['id']]
    assert len(after.board['sessions']) == 2
    assert git(repositories[2], 'rev-list', '--count', f'{before.revision}..{after.revision}') == '1'
    assert git(repositories[2], 'rev-parse', f'{after.revision}^') == before.revision
    if actor:
        assert (result['session']['id'], result['session']['generation']) == (actor['id'], actor['generation'])
    current = local.load()
    assert current['version'] == saved['version'] == 1
    assert current['participant_id'] == saved['participant_id']
    assert current['checkouts'][local.key]['checkout_id'] == saved['checkouts'][local.key]['checkout_id']
    assert current['checkouts'][local.key]['pending'] is None
    assert (first / '.nicodeen/team.json').read_bytes() == marker


@pytest.mark.parametrize('case', ['missing-expect', 'unpaired-expect', 'already-v2'])
def test_invalid_upgrade_consent_never_publishes(team, repositories, case):
    first, _ = join_pair(team, repositories) if case == 'already-v2' else legacy_pair(team, repositories)
    before = remote_head(repositories)
    flags = (['--upgrade-protocol'] if case == 'missing-expect' else
             ['--expect', before] if case == 'unpaired-expect' else
             ['--upgrade-protocol', '--expect', before])
    result = team(first, 'start', '--task', 'Invalid consent', *flags, ok=False)
    assert result['error_code'] == 'team-protocol-upgrade'
    assert remote_head(repositories) == before
    assert not git(first, 'for-each-ref', 'refs/nicodeen/team-pending')


def test_stale_expected_revision_refuses_before_publication(team, repositories, monkeypatch):
    first, second = legacy_pair(team, repositories)
    expected = team(first, 'status')['revision']
    team(second, 'start', '--task', 'New peer task')
    before = remote_head(repositories)
    def forbidden_push(*args):
        pytest.fail('Stale consent attempted publication')
    monkeypatch.setattr(team.forge.team_git.GitBoard, '_push', forbidden_push)
    result = team(first, 'start', '--task', 'Stale consent', '--upgrade-protocol', '--expect', expected, ok=False)
    assert result['error_code'] == 'team-upgrade-changed'
    assert remote_head(repositories) == before
    assert not git(first, 'for-each-ref', 'refs/nicodeen/team-pending')


@pytest.mark.parametrize('case', ['invalid-scope', 'full-board'])
def test_invalid_actor_operation_cannot_upgrade_board(team, repositories, monkeypatch, case):
    first, _ = legacy_pair(team, repositories)
    if case == 'full-board':
        transport = client(team.forge, first)
        current = transport.read()
        filled = deepcopy(current.board)
        filled['sessions'] = {f'{index + 1:032x}': session(paths=[]) for index in range(128)}
        transport.write(filled, current.revision, lambda receipt: None)
    before = remote_head(repositories)
    def forbidden_push(*args):
        pytest.fail('Invalid actor operation attempted publication')
    monkeypatch.setattr(team.forge.team_git.GitBoard, '_push', forbidden_push)
    paths = ['--path', '../outside'] if case == 'invalid-scope' else []
    result = team(first, 'start', '--task', 'Invalid upgrade', *paths,
                  '--upgrade-protocol', '--expect', before, ok=False)
    assert result['error_code'] == ('team-invalid-path' if case == 'invalid-scope' else 'team-invalid-board')
    assert remote_head(repositories) == before
    assert client(team.forge, first).read().board['version'] == 1
    assert not git(first, 'for-each-ref', 'refs/nicodeen/team-pending')


@pytest.mark.parametrize('upgrade', [False, True], ids=['ordinary-retries', 'upgrade-stops'])
def test_actual_cas_contention_retries_only_ordinary_mutations(team, repositories, monkeypatch, upgrade):
    first, second = legacy_pair(team, repositories)
    peer = team(second, 'start', '--task', 'Peer work', '--path', 'src/peer.py')['session']
    expected = remote_head(repositories)
    original_push = team.forge.team_git.GitBoard._push
    actor_pushes, peer_heads = [], []
    def contend(transport, receipt):
        if transport.repo.root == first.resolve():
            actor_pushes.append(receipt.copy())
            if len(actor_pushes) == 1:
                other = client(team.forge, second)
                current = other.read()
                changed = deepcopy(current.board)
                changed['sessions'][peer['id']]['note'] = 'Concurrent peer update'
                peer_heads.append(other.write(changed, current.revision, lambda receipt: None).revision)
        return original_push(transport, receipt)
    monkeypatch.setattr(team.forge.team_git.GitBoard, '_push', contend)
    flags = ['--upgrade-protocol', '--expect', expected] if upgrade else []
    result = team(first, 'start', '--task', 'Actor work', '--path', 'src/actor.py', *flags, ok=not upgrade)
    current = client(team.forge, first).read()
    assert current.board['sessions'][peer['id']]['note'] == 'Concurrent peer update'
    assert current.board['version'] == 1
    assert len(actor_pushes) == (1 if upgrade else 2)
    if upgrade:
        assert result['error_code'] == 'team-contention'
        assert current.revision == peer_heads[0] and len(current.board['sessions']) == 1
    else:
        assert result['published'] and len(current.board['sessions']) == 2
        assert actor_pushes[1]['expected'] == peer_heads[0]
    local, saved = local_state(team, first)
    assert saved['checkouts'][local.key]['pending'] is None


def test_unknown_upgrade_retries_exact_commit_and_fences_new_work(team, repositories, monkeypatch):
    first, _ = legacy_pair(team, repositories)
    expected = remote_head(repositories)
    with monkeypatch.context() as patch:
        patch.setattr(team.forge.team_git.GitBoard, '_push', unknown_push)
        failed = team(first, 'start', '--task', 'Upgrade', '--upgrade-protocol', '--expect', expected, ok=False)
    assert failed['error_code'] == 'team-write-unknown'
    local, saved = local_state(team, first)
    pending = saved['checkouts'][local.key]['pending']
    assert set(pending) == {'action', 'session_id', 'generation', 'binding', 'revision', 'expected', 'board_id'}
    frozen = git(first, 'show', f"{pending['revision']}:board.json")
    assert json.loads(frozen)['version'] == 2 and remote_head(repositories) == expected
    blocked = team(first, 'start', '--task', 'Must wait', '--upgrade-protocol', '--expect', expected, ok=False)
    assert blocked['error_code'] == 'team-pending-write'
    assert local.load()['checkouts'][local.key]['pending'] == pending
    recovered = team(first, 'retry')
    assert recovered['published'] and recovered['protocol_version'] == 2
    assert remote_head(repositories) == pending['revision']
    assert git(first, 'show', f"{pending['revision']}:board.json") == frozen
    assert recovered['session']['id'] == pending['session_id']
    assert local.load()['checkouts'][local.key]['pending'] is None


@pytest.mark.parametrize('published', [False, True], ids=['unapplied-v1-refused', 'applied-v1-reconciled'])
def test_pending_v1_operation_never_downgrades_peer_upgrade(team, repositories, monkeypatch, published):
    first, second = legacy_pair(team, repositories)
    with monkeypatch.context() as patch:
        if published:
            patch.setattr(team.forge.team, '_accept_pending', lambda *args:
                          (_ for _ in ()).throw(OSError('crash after publication')))
        else:
            patch.setattr(team.forge.team_git.GitBoard, '_push', unknown_push)
        failed = team(first, 'start', '--task', 'Old v1 work', '--path', 'src/old.py', ok=False)
    assert failed['error_code'] == ('team-local-error' if published else 'team-write-unknown')
    local, saved = local_state(team, first)
    pending = saved['checkouts'][local.key]['pending']
    assert json.loads(git(first, 'show', f"{pending['revision']}:board.json"))['version'] == 1
    expected = team(second, 'status')['revision']
    team(second, 'start', '--task', 'Upgrade peer', '--path', 'src/peer.py', '--upgrade-protocol', '--expect', expected)
    upgraded = remote_head(repositories)
    result = team(first, 'retry', ok=published)
    assert remote_head(repositories) == upgraded
    assert client(team.forge, first).read().board['version'] == 2
    if published:
        assert result['recovered_operation'] and result['protocol_version'] == 2
        assert (result['session']['id'], result['session']['generation']) == (pending['session_id'], pending['generation'])
    else:
        assert result['error_code'] == 'team-contention'
        assert pending['session_id'] not in client(team.forge, first).read().board['sessions']
    assert local.load()['checkouts'][local.key]['pending'] is None


def test_pending_v1_initialization_replays_frozen_commit_after_default_changes(team, repositories, monkeypatch):
    first, _, _ = repositories
    # Model a preexisting v1 receipt by changing only the creation fixture data.
    # Every persistence/Git/retry operation remains the real implementation.
    with monkeypatch.context() as patch:
        patch.setattr(team.forge.team, 'new_board', lambda identity: {'version': 1, 'board_id': identity, 'sessions': {}})
        patch.setattr(team.forge.team_git.GitBoard, '_push', unknown_push)
        failed = team(first, 'init', '--name', 'Alex', ok=False)
    assert failed['error_code'] == 'team-write-unknown'
    local, saved = local_state(team, first)
    pending = saved['pending_init']
    revision = pending['receipt']['revision']
    frozen = git(first, 'show', f'{revision}:board.json')
    assert json.loads(frozen)['version'] == 1
    assert team.forge.team_state.new_board(BOARD)['version'] == 2
    resumed = team(first, 'init', '--name', 'Alex')
    assert resumed['joined'] and resumed['protocol_version'] == 1
    assert remote_head(repositories) == revision
    assert git(first, 'show', f'{revision}:board.json') == frozen
    assert local.load()['pending_init'] is None


def test_unplanned_update_and_recovery_preserve_metadata_then_finish_removes_it(team, repositories):
    first, second = join_pair(team, repositories)
    row = team(first, 'start', '--task', 'Task', '--path', 'src/task.py')['session']
    transport = client(team.forge, first)
    current = transport.read()
    modified = deepcopy(current.board)
    metadata = {'paths': ['lib/api.py'], 'complete': False}
    modified['sessions'][row['id']]['dependencies'] = metadata
    transport.write(modified, current.revision, lambda receipt: None)
    updated = team(first, 'update', '--session', row['id'], '--state', 'handoff', '--note', 'Ready')['session']
    assert updated['dependencies'] == metadata and updated['generation'] == row['generation']
    expected = team(second, 'status')['revision']
    recovered = team(second, 'recover', '--session', row['id'], '--expect', expected, '--reason', 'Agreed handoff')['session']
    assert recovered['dependencies'] == metadata and recovered['generation'] != row['generation']
    team(second, 'finish', '--session', recovered['id'], '--note', 'Complete')
    current = transport.read().board
    assert current['version'] == 2 and row['id'] not in current['sessions']


@pytest.mark.parametrize('action', ['start', 'update'])
def test_plan_aware_contention_stops_on_peer_upgrade_then_reissues_fresh(
        team, capsys, repositories, tmp_path, monkeypatch, action):
    first, second = legacy_pair(team, repositories)
    forge = team.forge
    peer = team(second, 'start', '--task', 'Edit API', '--path', 'lib/api.py')['session']
    planning = make_plan(tmp_path / 'private-plan')
    declare(planning, value=contract(**INPUTS))
    scope = ['--planning-dir', planning, '--section', SECTION]
    actor = (team(first, 'start', '--task', 'Read API', *scope)['session']
             if action == 'update' else None)
    arguments = (['--session', actor['id'], '--generation', actor['generation'],
                  '--note', 'Refresh declared-input work'] if actor else ['--task', 'Read API'])
    command = ['team', action, '--target-dir', first, *arguments, *scope]
    before = client(forge, first).read()
    assert before.board['version'] == 1
    local, local_before = local_state(team, first)
    original_push = forge.team_git.GitBoard._push
    actor_pushes, peer_publications = [], []

    def contend(transport, receipt):
        if transport.repo.root == first.resolve():
            actor_pushes.append(receipt.copy())
            if len(actor_pushes) == 1:
                # Publish a real atomic peer upgrade before the stale actor push.
                current = client(forge, second).read()
                upgraded = team(second, 'update', '--session', peer['id'],
                                '--note', 'Peer upgraded the board',
                                '--upgrade-protocol', '--expect', current.revision)
                assert upgraded['published'] and upgraded['protocol_version'] == 2
                peer_publications.append(client(forge, second).read())
        return original_push(transport, receipt)

    monkeypatch.setattr(forge.team_git.GitBoard, '_push', contend)
    code, failed = call(forge, capsys, *command)
    assert code == 1 and failed['success'] is False and failed['clearance'] is False, failed
    assert failed['error_code'] == 'team-contention'
    message = failed['error'].lower()
    assert 'protocol' in message and any(word in message for word in ('repeat', 'rerun', 'reissue'))
    assert len(actor_pushes) == 1 and actor_pushes[0]['expected'] == before.revision
    accepted = client(forge, first).read()
    upgraded = peer_publications[0]
    assert accepted.revision == upgraded.revision and accepted.board == upgraded.board
    assert accepted.board['version'] == 2
    assert set(accepted.board['sessions']) == set(before.board['sessions'])
    if actor:
        assert accepted.board['sessions'][actor['id']] == before.board['sessions'][actor['id']]
    after_failure = local.load()
    assert after_failure['checkouts'] == local_before['checkouts']
    assert after_failure['checkouts'][local.key]['pending'] is None
    assert after_failure['participant_id'] == local_before['participant_id']
    assert after_failure['connection'] == local_before['connection']

    # Only this explicit second invocation may derive inputs from the new protocol.
    code, result = call(forge, capsys, *command)
    assert code == 0 and result['published'] and result['clearance'], result
    assert result['protocol_version'] == 2
    assert result['session']['dependencies'] == {
        'paths': ['checks/api.py', 'lib/api.py'], 'complete': True}
    assert_warning(result, peer, 'reads_peer_writes')
    final = client(forge, first).read()
    assert result['revision'] == final.revision
    assert final.board['sessions'][peer['id']] == upgraded.board['sessions'][peer['id']]
    assert len(actor_pushes) == 2 and actor_pushes[1]['expected'] == upgraded.revision
    assert local.load()['checkouts'][local.key]['pending'] is None
    if actor:
        assert (result['session']['id'], result['session']['generation']) == (
            actor['id'], actor['generation'])


def test_unplanned_note_update_still_retries_across_peer_upgrade(team, repositories, monkeypatch):
    first, second = legacy_pair(team, repositories)
    forge = team.forge
    actor = team(first, 'start', '--task', 'Actor work', '--path', 'src/actor.py')['session']
    peer = team(second, 'start', '--task', 'Peer work', '--path', 'src/peer.py')['session']
    before = client(forge, first).read()
    assert before.board['version'] == 1
    original_push = forge.team_git.GitBoard._push
    actor_pushes, peer_publications = [], []

    def contend(transport, receipt):
        if transport.repo.root == first.resolve():
            actor_pushes.append(receipt.copy())
            if len(actor_pushes) == 1:
                current = client(forge, second).read()
                team(second, 'update', '--session', peer['id'], '--note', 'Peer upgraded',
                     '--upgrade-protocol', '--expect', current.revision)
                peer_publications.append(client(forge, second).read())
        return original_push(transport, receipt)

    monkeypatch.setattr(forge.team_git.GitBoard, '_push', contend)
    result = team(first, 'update', '--session', actor['id'], '--note', 'Ordinary progress')
    assert result['published'] and result['protocol_version'] == 2
    assert result['session']['note'] == 'Ordinary progress'
    assert 'dependencies' not in result['session'] and 'plan' not in result['session']
    assert result['session']['paths'] == actor['paths']
    assert (result['session']['id'], result['session']['generation']) == (actor['id'], actor['generation'])
    upgraded = peer_publications[0]
    assert len(actor_pushes) == 2
    assert [attempt['expected'] for attempt in actor_pushes] == [before.revision, upgraded.revision]
    final = client(forge, first).read()
    assert result['revision'] == final.revision and final.board['version'] == 2
    assert final.board['sessions'][peer['id']] == upgraded.board['sessions'][peer['id']]
    local, saved = local_state(team, first)
    assert saved['checkouts'][local.key]['pending'] is None


# DEC-008 `team migrate`: clones A and B joined to a board as Forge left it.
def forge_era_pair(team, repositories):
    return legacy_pair(team, repositories, ref=team.forge.policy.TEAM_REFS[1])


def board_refs(repositories):
    """The current and Forge-era board refs on the shared remote; a missing ref reads as None."""
    refs = load_zagrosi_module().policy.TEAM_REFS
    listed = git(repositories[2], 'for-each-ref', '--format=%(refname) %(objectname)', *refs)
    found = dict(line.split() for line in listed.splitlines())
    return tuple(found.get(ref) for ref in refs)


def forbidden_send(*args):
    pytest.fail('A move that should send nothing attempted a push')


def discovery(root):
    return {name: (root / name / 'team.json').read_bytes() if (root / name / 'team.json').exists() else None
            for name in ('.nicodeen', '.forge')}


def test_migrate_moves_the_board_and_asks_to_share_discovery(team, repositories):
    first, second = forge_era_pair(team, repositories)
    current = team.forge.policy.TEAM_REFS[0]
    (first / '.forge/plans').mkdir()
    (first / '.forge/plans/kept.md').write_text('Kept\n')
    expected = team(first, 'status')['revision']
    result = team(first, 'migrate', '--expect', expected)
    moved, stop = board_refs(repositories)
    assert moved == expected and stop != expected
    remote = repositories[2]
    assert json.loads(git(remote, 'show', f'{stop}:board.json')) == {'version': 3, 'board_id': BOARD, 'moved_to': current}
    assert git(remote, 'rev-list', '--parents', '-n', '1', stop).split() == [stop, expected]
    assert json.loads((first / '.nicodeen/team.json').read_text()) == {'version': 1, 'board_id': BOARD, 'ref': current}
    assert json.loads((first / '.forge/team.json').read_text()) == {'version': 2, 'board_id': BOARD, 'moved_to': current}
    assert (first / '.forge/plans/kept.md').read_text() == 'Kept\n'
    local, saved = local_state(team, first)
    assert saved['connection']['board_id'] == BOARD and saved['cache']['revision'] == expected
    assert saved['connection']['marker_digest'] == local.marker_digest(
        {'version': 1, 'board_id': BOARD, 'ref': current})
    assert result['migrated'] and result['pushed'] and result['moved_from'] == result['revision'] == expected
    assert all(name in result['next_action'] for name in ('Commit and push', '.nicodeen/team.json', '.forge/team.json'))
    assert team(second, 'status')['revision'] == expected  # B still has the Forge-era discovery file.
    started = team(second, 'start', '--task', 'After the move')
    assert board_refs(repositories) == (started['revision'], stop)


@pytest.mark.parametrize('race', [None, 'dry-run', 'push'],
                         ids=['stale-expect', 'peer-publishes-before-the-dry-run', 'peer-publishes-before-the-push'])
def test_migrate_refuses_a_changed_board_then_moves_the_fresh_revision(team, repositories, monkeypatch, race):
    first, second = forge_era_pair(team, repositories)
    expected = team(first, 'status')['revision']
    markers = discovery(first)
    sends = []
    if race:
        original = team.forge.team_git.GitBoard._send
        def contend(transport, flags, refspecs):
            if '--atomic' in flags:
                sends.append('--dry-run' in flags)
                if sends[-1] == (race == 'dry-run'):
                    team(second, 'start', '--task', 'Peer work')
            return original(transport, flags, refspecs)
        monkeypatch.setattr(team.forge.team_git.GitBoard, '_send', contend)
    else:
        team(second, 'start', '--task', 'Peer work')
    failed = team(first, 'migrate', '--expect', expected, ok=False)
    assert failed['error_code'] == 'team-upgrade-changed'
    assert sends == {None: [], 'dry-run': [True], 'push': [True, False]}[race]
    moved, head = board_refs(repositories)
    assert moved is None and json.loads(git(repositories[2], 'show', f'{head}:board.json'))['version'] == 1
    assert discovery(first) == markers
    monkeypatch.undo()
    fresh = team(first, 'status')['revision']
    assert fresh == head != expected
    assert team(first, 'migrate', '--expect', fresh)['migrated']
    assert board_refs(repositories)[0] == fresh


@pytest.mark.parametrize('applied', [True, False], ids=['applied', 'never-sent'])
def test_migrate_settles_an_unconfirmed_push_from_the_remote_refs(team, repositories, monkeypatch, applied):
    first, _ = forge_era_pair(team, repositories)
    expected = team(first, 'status')['revision']
    markers = discovery(first)
    original = team.forge.team_git.GitBoard._send
    def unconfirmed(transport, flags, refspecs):
        if '--atomic' not in flags or '--dry-run' in flags:
            return original(transport, flags, refspecs)
        if applied:
            original(transport, flags, refspecs)
        return unknown_push()
    with monkeypatch.context() as patch:
        patch.setattr(team.forge.team_git.GitBoard, '_send', unconfirmed)
        result = team(first, 'migrate', '--expect', expected, ok=applied)
    if not applied:
        assert result['error_code'] == 'team-write-unknown' and '--expect' in result['error']
        assert board_refs(repositories) == (None, expected) and discovery(first) == markers
        result = team(first, 'migrate', '--expect', expected)
    assert result['migrated'] and result['pushed'] and result['moved_from'] == expected
    assert board_refs(repositories)[0] == expected


@pytest.mark.parametrize('case', ['hook-rejects', 'no-status', 'current-ref-appears', 'board-rewound',
                                  'lands-between-reads'])
def test_migrate_classifies_a_failed_push_from_the_remote_refs(team, repositories, monkeypatch, case):
    first, second = forge_era_pair(team, repositories)
    remote = repositories[2]
    current, forge_era = team.forge.policy.TEAM_REFS
    team(second, 'start', '--task', 'Peer work')  # The reviewed revision gets a parent; only leases refuse it.
    expected = team(first, 'status')['revision']
    parent = git(remote, 'rev-parse', f'{expected}^')
    markers = discovery(first)
    board_type = team.forge.team_git.GitBoard
    send, read, landing = board_type._send, board_type.read, []
    def push(transport, flags, refspecs):
        if '--atomic' not in flags or '--dry-run' in flags:
            return send(transport, flags, refspecs)
        if case == 'no-status':
            return {'returncode': 1, 'stdout': '', 'stderr': '', 'timed_out': False}
        if case == 'lands-between-reads':
            landing.append((transport, flags, refspecs))
            return unknown_push()
        if case in ('current-ref-appears', 'board-rewound'):
            git(remote, 'update-ref', current if case == 'current-ref-appears' else forge_era, parent)
        return send(transport, flags, refspecs)
    def late(transport, *args, **kwargs):
        observed = read(transport, *args, **kwargs)
        if landing:
            send(*landing.pop())  # The unconfirmed push lands after this read observed the remote.
        return observed
    if case == 'hook-rejects':  # Only the real push runs remote hooks; the dry run passes.
        hooks = remote / 'hooks'
        (hooks / 'pre-receive').write_text('#!/bin/sh\nexit 1\n')
        (hooks / 'pre-receive').chmod(0o755)
        git(remote, 'config', 'core.hooksPath', str(hooks))
    monkeypatch.setattr(board_type, '_send', push)
    monkeypatch.setattr(board_type, 'read', late)
    if case == 'lands-between-reads':
        result = team(first, 'migrate', '--expect', expected)
        assert result['migrated'] and result['pushed'] and board_refs(repositories)[0] == expected
        return
    failed = team(first, 'migrate', '--expect', expected, ok=False)
    assert failed['error_code'] == {'hook-rejects': 'team-unavailable', 'no-status': 'team-write-unknown',
                                    'current-ref-appears': 'team-already-initialized',
                                    'board-rewound': 'team-upgrade-changed'}[case]
    if case == 'hook-rejects':
        assert 'Git rejected the move' in failed['error']
    assert board_refs(repositories) == {'current-ref-appears': (parent, expected),
                                        'board-rewound': (None, parent)}.get(case, (None, expected))
    assert discovery(first) == markers


def test_migrate_interrupted_after_the_push_finishes_locally_then_changes_nothing(team, repositories, monkeypatch):
    first, second = forge_era_pair(team, repositories)
    current = team.forge.policy.TEAM_REFS[0]
    expected = team(first, 'status')['revision']
    with monkeypatch.context() as patch:
        patch.setattr(team.forge.team_config.LocalTeam, 'move_marker', lambda *args:
                      (_ for _ in ()).throw(OSError('interrupted after the push')))
        failed = team(first, 'migrate', '--expect', expected, ok=False)
    assert failed['error_code'] == 'team-migrate-incomplete' and failed['cause'] == 'OSError'
    assert failed['pushed'] and failed['moved_from'] == expected and f'--expect {expected}' in failed['error']
    stop = board_refs(repositories)[1]
    assert board_refs(repositories)[0] == expected and not (first / '.nicodeen/team.json').exists()
    # B works on the moved board before A finishes; A's rerun accepts either revision A may hold.
    started = team(second, 'start', '--task', 'After the move')['revision']
    status = team(first, 'status')['revision']
    assert status == started
    monkeypatch.setattr(team.forge.team_git.GitBoard, '_send', forbidden_send)
    finished = []
    for revision in (expected, status):
        result = team(first, 'migrate', '--expect', revision)
        assert result['migrated'] and not result['pushed'] and result['moved_from'] == expected
        local, saved = local_state(team, first)
        finished.append((saved['connection'], saved['cache']['revision'], discovery(first)))
    assert finished[0] == finished[1]
    connection, cached, markers = finished[0]
    assert connection['marker_digest'] == local.marker_digest({'version': 1, 'board_id': BOARD, 'ref': current})
    assert cached == started and json.loads(markers['.forge'])['version'] == 2
    assert json.loads(markers['.nicodeen']) == {'version': 1, 'board_id': BOARD, 'ref': current}
    assert board_refs(repositories) == (started, stop)


def test_migrate_resumes_when_only_the_tombstone_was_written(team, repositories, monkeypatch):
    first, _ = forge_era_pair(team, repositories)
    current = team.forge.policy.TEAM_REFS[0]
    expected = team(first, 'status')['revision']
    with monkeypatch.context() as patch:
        patch.setattr(team.forge.team_config.LocalTeam, 'write_marker', lambda *args:
                      (_ for _ in ()).throw(OSError('interrupted after the tombstone')))
        failed = team(first, 'migrate', '--expect', expected, ok=False)
    assert failed['error_code'] == 'team-migrate-incomplete'
    markers = discovery(first)
    assert markers['.nicodeen'] is None and json.loads(markers['.forge'])['version'] == 2
    monkeypatch.setattr(team.forge.team_git.GitBoard, '_send', forbidden_send)
    assert team(first, 'migrate', '--expect', expected)['migrated']
    local, saved = local_state(team, first)
    assert saved['connection']['marker_digest'] == local.marker_digest({'version': 1, 'board_id': BOARD, 'ref': current})
    assert json.loads(discovery(first)['.nicodeen']) == {'version': 1, 'board_id': BOARD, 'ref': current}


@pytest.mark.parametrize('case', ['ignored-marker', 'pending-publication', 'pending-in-another-worktree',
                                  'family-is-a-file', 'current-ref-exists'])
def test_migrate_refuses_before_any_push(team, repositories, monkeypatch, case):
    first, _ = forge_era_pair(team, repositories)
    expected = team(first, 'status')['revision']
    if case == 'ignored-marker':
        with (first / '.git/info/exclude').open('a') as exclude:
            exclude.write('.nicodeen/\n')
    elif case.startswith('pending'):
        writer = first
        if case == 'pending-in-another-worktree':
            writer = first.parent / 'worktree'
            git(first, 'worktree', 'add', '-b', 'other-task', str(writer))
            (writer / '.forge').mkdir()
            (writer / '.forge/team.json').write_bytes((first / '.forge/team.json').read_bytes())
        with monkeypatch.context() as patch:
            patch.setattr(team.forge.team_git.GitBoard, '_push', unknown_push)
            assert team(writer, 'start', '--task', 'Unconfirmed', ok=False)['error_code'] == 'team-write-unknown'
    elif case == 'family-is-a-file':
        (first / '.nicodeen').write_text('not a directory\n')
    else:
        git(repositories[2], 'update-ref', team.forge.policy.TEAM_REFS[0], expected)
    before, markers = board_refs(repositories), discovery(first)
    monkeypatch.setattr(team.forge.team_git.GitBoard, '_send', forbidden_send)
    failed = team(first, 'migrate', '--expect', expected, ok=False)
    assert failed['error_code'] == {'ignored-marker': 'team-marker-ignored', 'family-is-a-file': 'team-local-state',
                                    'current-ref-exists': 'team-already-initialized'}.get(case, 'team-pending-write')
    assert board_refs(repositories) == before and discovery(first) == markers


def test_migrate_fails_closed_without_atomic_push(team, repositories):
    first, _ = forge_era_pair(team, repositories)
    git(repositories[2], 'config', 'receive.advertiseAtomic', 'false')
    expected = team(first, 'status')['revision']
    markers = discovery(first)
    failed = team(first, 'migrate', '--expect', expected, ok=False)
    assert failed['error_code'] == 'team-unavailable' and 'atomic' in failed['error']
    assert board_refs(repositories) == (None, expected) and discovery(first) == markers
