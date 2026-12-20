#!/usr/bin/env python3
"""Private per-chat activation state. Explicit paths; no network or model calls."""
import argparse, json, os, re, tempfile, importlib.util
from pathlib import Path

_validator_spec = importlib.util.spec_from_file_location("persona_validator", Path(__file__).with_name("validate_library.py"))
_validator = importlib.util.module_from_spec(_validator_spec)
_validator_spec.loader.exec_module(_validator)

def slug(value):
    if not re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,100}', value):
        raise ValueError('Unsafe ID; use lowercase letters, digits, hyphens or underscores')
    return value

def checked_manifest(root, expected_id, expected_version=None):
    manifest = json.loads((root / 'manifest.json').read_text(encoding='utf-8'))
    if manifest.get('id') != expected_id:
        raise ValueError('Manifest identity differs from requested echo')
    version = manifest.get('version')
    if type(version) is not int or version < 1:
        raise ValueError('Invalid manifest version')
    if expected_version is not None and version != expected_version:
        raise ValueError('Snapshot version differs from pinned version')
    errors = _validator.validate(root, expected_id=expected_id)
    if errors:
        raise ValueError("Persona profile is not usable: " + "; ".join(errors))
    return manifest

def transition(state, action, library, persona=None, key=None, value=None):
    action = {'start': 'use', 'end': 'off'}.get(action, action)
    if action in ('use', 'adopt'):
        root = library / slug(persona)
        manifest = checked_manifest(root, persona)
        if action == 'use' and (state.get('active') or {}).get('id') == manifest['id']:
            transition(state, 'resolve', library)
            return None  # Same target is idempotent, including its pinned version and preferences.
        preserve_override = (action == 'adopt' and (state.get('active') or {}).get('id') == manifest['id']
                             and state.get('knowledge_mode_override') is True)
        mode = state.get('knowledge_mode') if preserve_override else manifest.get('knowledge', {}).get('default_mode', 'their_world')
        if mode not in ('their_world', 'modernized'):raise ValueError('Invalid session knowledge mode')
        state.update(active={'id': manifest['id'], 'version': manifest['version']}, adaptations={},
                     knowledge_mode=mode, knowledge_mode_override=preserve_override)
    elif action == 'off':
        state.update(active=None, adaptations={})
        state.pop('knowledge_mode', None); state.pop('knowledge_mode_override', None)
    elif action in ('modernize', 'their-world'):
        if not state.get('active'):raise ValueError('Activate an echo before changing its world knowledge mode')
        transition(state, 'resolve', library)  # Validate the pinned profile before any mode mutation.
        state.update(knowledge_mode='modernized' if action == 'modernize' else 'their_world',
                     knowledge_mode_override=True)
    elif action == 'prefer':
        if not state.get('active'):
            raise ValueError('Activate an echo first')
        if key not in ('length', 'tone', 'language', 'technical_detail'):
            raise ValueError('Only session style preferences; identity changes require a fictional echo')
        state.setdefault('adaptations', {})[key] = value
    elif action == 'resolve' and state.get('active'):
        active = state['active']
        root = library / slug(active['id'])
        if not root.exists():
            raise ValueError('Active echo was removed; turn off or choose another')
        current = checked_manifest(root, active['id'])
        if current['version'] != active['version']:
            root = library / '.versions' / active['id'] / str(active['version'])
        if not (root / 'manifest.json').exists():
            raise ValueError('Pinned snapshot missing; do not silently adopt a new version')
        checked_manifest(root, active['id'], active['version'])
        return str(root.resolve())
    return None

def knowledge_status(state, library):
    """Inspect effective pinned scope without writing state or changing source permission."""
    if not state.get('active'):return None
    root=Path(transition(state,'resolve',library))
    manifest=json.loads((root/'manifest.json').read_text(encoding='utf-8'))
    scope=manifest.get('knowledge',{})
    # A legacy chat lacking mode state never silently becomes modernized, even
    # if a newer/default manifest later advertises modern knowledge.
    mode=state.get('knowledge_mode','their_world')
    if mode not in ('their_world','modernized'):raise ValueError('Invalid session knowledge mode')
    return {'mode':mode,'override':state.get('knowledge_mode_override') is True,
            'as_of':scope.get('as_of'),
            'cutoff_basis':scope.get('cutoff_basis','Legacy profile: cutoff not established; do not assume current knowledge.'),
            'subject_status':scope.get('subject_status','unknown'),
            'event_cutoff_notes':scope.get('event_cutoff_notes',''),
            'source_policy':manifest.get('source_policy'),
            'allowed_sources':manifest.get('allowed_sources',[]),
            'legacy_mode_state':'knowledge_mode' not in state,
            'base_evidence_changed':False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--library', type=Path, required=True)
    p.add_argument('--state-dir', type=Path, required=True)
    p.add_argument('--session', required=True)
    p.add_argument('action', nargs='?', choices=['start', 'end', 'use', 'off', 'adopt', 'prefer', 'show', 'resolve', 'modernize', 'their-world'])
    p.add_argument('--utterance', help='Conservatively route an explicit natural-language request')
    p.add_argument('--drafts', help='Draft root (echo-drafts/), so "talk to" can finish an open draft')
    p.add_argument('--persona', '--echo', dest='persona'); p.add_argument('--key'); p.add_argument('--value')
    a = p.parse_args()
    sid = slug(a.session)
    library, state_dir = a.library.resolve(), a.state_dir.resolve()
    if state_dir == library or library in state_dir.parents:
        raise ValueError('Private state must live outside the echo library')
    path = state_dir / (sid + '.json')
    state = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {'session_id': sid, 'active': None, 'adaptations': {}}
    if state['session_id'] != sid:
        raise ValueError('Session identity mismatch')
    decision = None
    if a.utterance is not None:
        from intent import interpret
        decision = interpret(a.utterance, library, active=bool(state.get('active')), drafts=a.drafts)
        if decision['action'] not in ('start', 'work', 'end', 'show', 'modernize', 'their-world'):
            print(json.dumps({'state': state, 'decision': decision, 'knowledge': knowledge_status(state,library)}, indent=2)); return
        a.action = 'start' if decision['action'] == 'work' else decision['action']; a.persona = decision.get('persona_id')
    if a.action is None: p.error('action or --utterance required')
    resolved = transition(state, a.action, library, a.persona, a.key, a.value)
    if a.action not in ('show', 'resolve'):
        state_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        fd, temporary = tempfile.mkstemp(dir=state_dir)
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                json.dump(state, f, indent=2); f.write('\n')
            os.replace(temporary, path)
        finally:
            if os.path.exists(temporary): os.unlink(temporary)
    print(json.dumps({'state': state, 'resolved_path': resolved, 'decision': decision, 'knowledge': knowledge_status(state,library)}, indent=2))

if __name__ == '__main__': main()
