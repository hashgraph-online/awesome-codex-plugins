"""Preview or perform one policy-bound fast-forward in a local bare integration repository."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess

from batch import identity, label, relative, require, timestamp
from dispatch import cli, context, labels


def merge(args):
    run, state, policy, live, used, reserve, _, _ = context(args)
    marker = args.run / 'merge-attempt.json'
    require(not marker.exists(), 'merge already attempted, reconcile with the operator')
    rule = policy['merge']
    require(rule and set(rule) == {'action','repo','source','target','base','head',
                                   'paths','task','reviewer','units'}
            and rule['action'] == 'local-fast-forward', 'no authorization for this operation')
    require(state['decision'] == 'handoff' and not state['expired'], 'incomplete or stale batch')
    require(used + reserve <= policy['budget'] and all(r['units'] is not None for r in live['usage']),
            'unsettled or excessive spend')
    base, head = rule['base'], rule['head']
    require(base != head and all(re.fullmatch(r'[a-f0-9]{40}(?:[a-f0-9]{24})?', r)
                                 for r in (base,head)), 'expected two full commit IDs')
    review = run.passed[rule['task']]
    require(review['revision'] == head and review['actor'] == rule['reviewer']
            and all(identity(review['actor']) != identity(t['owner']) for t in run.tasks.values()),
            'missing independent review for this head')
    require(labels(rule['paths']), 'expected explicit path list')
    for path in rule['paths']:
        relative(path)
    source, target = rule['source'], rule['target']
    require(all(label(r) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_./-]*', r) for r in (source,target))
            and identity(source) != identity(target), 'invalid branch names')
    src, dst = 'refs/heads/'+source, 'refs/heads/'+target
    repo = Path(rule['repo'])
    require(repo.is_absolute() and str(repo.resolve(strict=True)) == rule['repo'], 'use exact repository path')

    def git(*parts, data=None):
        # Isolate repository selection, reject lazy fetches and honor local hooks.
        env = {k:v for k,v in os.environ.items() if not k.startswith('GIT_')}
        env.update(GIT_NO_REPLACE_OBJECTS='1', GIT_ALLOW_PROTOCOL='', GIT_NO_LAZY_FETCH='1')
        result = subprocess.run(['git', '--git-dir='+str(repo), *parts], input=data, env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        require(result.returncode == 0, 'git refused '+parts[0]+', inspect the repository')
        return result.stdout

    require(git('rev-parse','--is-bare-repository').strip() == b'true'
            and git('worktree','list','--porcelain').splitlines() == [
                b'worktree '+os.fsencode(repo), b'bare', b''], 'require a dedicated bare repository')
    for ref,revision in ((src,head),(dst,base)):
        git('check-ref-format',ref)
        observed = git('for-each-ref','--format=%(refname) %(objectname) %(objecttype) %(symref)',ref)
        require(observed == f'{ref} {revision} commit \n'.encode(), 'branch moved or indirect')
    git('merge-base','--is-ancestor',base,head)
    options = ['--no-ext-diff','--no-textconv','--no-renames','--ignore-submodules=none','--name-only','-z']
    names = git('diff',*options,base,head,'--')
    allowed = set(rule['paths'])
    require(set(names.decode().split('\0')[:-1]) == allowed, 'unexpected paths')
    commits = git('rev-list',base+'..'+head,'--')
    history = git('diff-tree','--stdin','--root','-r','-m','--no-commit-id',*options,data=commits)
    require(set(history.decode().split('\0')[:-1]) == allowed, 'unexpected paths in history')
    result = dict(decision='preview', target=target, base=base, head=head, paths=sorted(rule['paths']),
                  checkpoint=live['tip'], total_units=used+reserve)
    if args.apply:
        require(datetime.now(timezone.utc) < min(run.deadline, timestamp(live['expires'])),
                'approval expired')
        transaction = f'verify {src} {head}\nupdate {dst} {head} {base}\n'
        # Consume first. Even an interrupted transaction needs manual reconciliation.
        with marker.open('x', encoding='utf-8') as receipt:
            json.dump(dict(result, decision='attempted', policy=args.policy_sha256,
                           live=args.live_sha256), receipt)
            receipt.flush()
            os.fsync(receipt.fileno())
        git('update-ref','--no-deref','--stdin', data=transaction.encode())
        result['decision'] = 'merged'
    return result


def guarded(args):
    if not args.apply:
        return merge(args)
    lock = args.run/'.writer'
    with lock.open('x'):
        try:
            return merge(args)
        finally:
            lock.unlink()


if __name__ == '__main__':
    raise SystemExit(cli(__doc__, guarded, allow_apply=True))
