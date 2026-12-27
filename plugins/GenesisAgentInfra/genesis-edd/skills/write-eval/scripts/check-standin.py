#!/usr/bin/env python3
"""Exercise an explicit project HTTP contract in memory; never call its network."""
import argparse
import json
from pathlib import Path
import re
import runpy


def check(contract):
    service = contract['service']
    if not re.fullmatch(r'[a-z][a-z0-9-]{0,62}', service) or service == 'main' or service.startswith('edd-'):
        raise ValueError('Invalid project service name')
    routes = contract['routes']
    if not isinstance(routes, list) or not routes:
        raise ValueError('Provide a documented HTTP contract, not just a service name')
    config = {'collections': contract.get('collections', {}), 'routes': [],
              'headers': {'authorization': 'Bearer genesis-test-' + service}}
    for route in routes:
        if (not isinstance(route, dict) or set(route) - {'method', 'path', 'action', 'collection', 'status', 'id_prefix', 'wrap'}
                or route.get('method') not in ('GET', 'POST', 'PATCH', 'PUT', 'DELETE')
                or route.get('action') not in ('list', 'get', 'create', 'update', 'delete')
                or not re.fullmatch(r'/(?!/|__standin)[^?#\s]+', route['path'])
                or route['collection'] not in config['collections']):
            raise ValueError('Only explicit collection-backed HTTP routes can be generated')
        config['routes'].append(dict(route))
    engine = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'assets' / 'standin.py'))
    provider = engine['Service'](config, realtime=False)
    covered = set()
    for probe in contract['probes']:
        index = probe['route']
        if type(index) is not int or not 1 <= index <= len(routes):
            raise ValueError('Expected an existing one-based route number')
        route = routes[index - 1]
        method, path = route['method'], probe['path']
        matched, _ = provider.route_for({'method': method, 'path': path.partition('?')[0]})
        if matched != index - 1:
            raise ValueError('Probe does not exercise its declared route')
        body = json.dumps(probe['body']).encode() if 'body' in probe else b''
        status, answer, _ = provider.handle(method, path, config['headers'], body)
        if status != probe['status'] or answer != probe['response']:
            raise ValueError(f'HTTP contract example failed on route {index}')
        if 200 <= status < 300:
            covered.add(index)
    if len(covered) != len(routes):
        raise ValueError('Every route needs a passing example')
    return config


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('contract', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    contract = json.loads(args.contract.read_text(encoding='utf8'))
    config = check(contract)
    with args.out.open('x', encoding='utf8') as stream:
        json.dump(config, stream, ensure_ascii=False, indent=2)
    print(json.dumps(dict(service=contract['service'], official=False, status='examples_checked',
                          routes=len(config['routes']), probes=len(contract['probes']))))


if __name__ == '__main__':
    main()
