"""Run only the bundled two-worker model, negative control and induction proof."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

SOURCE = Path(__file__).resolve().parents[1] / 'references' / 'formal'


def verify(tlc, lean):
    inputs = {}
    with tempfile.TemporaryDirectory() as tmp:
        for name in ('Retry.tla', 'Broken.cfg', 'Atomic.cfg', 'Retry.lean'):
            data = (SOURCE / name).read_bytes()
            (Path(tmp) / name).write_bytes(data)
            inputs[name] = hashlib.sha256(data).hexdigest()

        def run(cmd):
            result = subprocess.run(cmd, cwd=tmp, timeout=60, stdin=subprocess.DEVNULL,
                                    env={'PATH': os.defpath, 'HOME': tmp},
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            return dict(code=result.returncode, output=result.stdout)

        def check(config):
            return run([*tlc, '-metadir', str(Path(tmp) / (config + '.states')),
                        '-workers', '1', '-config', config, 'Retry'])

        broken = check('Broken.cfg')
        atomic = check('Atomic.cfg')
        proof = run([lean, 'Retry.lean'])

    counterexample = (broken['code'] > 0 and 'Invariant AtMostOnce is violated' in broken['output']
                      and re.search(r'\beffects\s*=\s*2\b', broken['output']) is not None)
    checked = (atomic['code'] == 0 and 'Model checking completed. No error has been found'
               in atomic['output'] and re.search(r'\b9 distinct states found\b', atomic['output']) is not None)
    proved = (proof['code'] == 0 and proof['output'].strip()
              == "'Retry.exactlyOnce' does not depend on any axioms")
    return dict(passed=counterexample and checked and proved, inputs=inputs,
                counterexample=counterexample, checked=checked, proved=proved,
                broken=broken, atomic=atomic, lean=proof)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tlc-jar', type=Path, required=True)
    parser.add_argument('--java', default=str(Path(os.environ['JAVA_HOME']) / 'bin/java')
                        if os.environ.get('JAVA_HOME') else 'java')
    parser.add_argument('--lean', type=Path, required=True)
    args = parser.parse_args()
    try:
        jar = args.tlc_jar.resolve(strict=True)
        lean = args.lean.resolve(strict=True)
        tlc = [args.java, '-Duser.home=.', '-Djava.io.tmpdir=.', '-Xmx256m', '-cp', str(jar), 'tlc2.TLC']
        report = verify(tlc, str(lean))
        print(json.dumps(report))
        return 0 if report['passed'] else 1
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(json.dumps(dict(passed=False, blocked=str(exc))))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
