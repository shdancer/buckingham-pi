"""Check the versioned A0 inputs. Recreate local files only when requested."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path

SIM = Path(__file__).resolve().parents[1]
REPORT = SIM / 'reports/A0'
VENDOR = SIM / 'models/vendor'
TPS = 'TI/TPS2553/tps2553_trans.lib'


def verify(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f'Wrong revision: {path}')
    return data


def install(path, data):
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f'Preserving mismatched local file: {path}')
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as out:
        out.write(data)


def check(restore, vendor):
    manifest = json.loads((REPORT / 'manifest.json').read_text(encoding='utf-8'))
    pending = {}
    for item in manifest['revisions']:
        root = SIM / 'netlists/A0' / str(item['pages'])
        dest = SIM / 'results' / item['workdir']
        for name, digest in item['sha256'].items():
            pending[dest / name] = verify(root / name, digest)
        parts = json.loads(pending[dest / 'source.json'])['components'].values()
        refs = {p['props']['Designator'] for p in parts}
        nets = [pin['net'] for p in parts for pin in p['pinInfoMap'].values()]
        counts = (len(refs), len(nets), len(set(nets) - {''}))
        if len(parts) != len(refs) or counts != (item['components'], item['pins'], item['named_nets']):
            raise ValueError(f'Invalid netlist: {root}')
        print(item['pages'], 'pages:', *counts)
    for name, digest in manifest['artifacts'].items():
        verify(SIM / name, digest)
    with (SIM / 'models/manifest.csv').open(encoding='utf-8-sig') as f:
        files = {r['local_path']: r['sha256'] for r in csv.DictReader(f)}
    if vendor:
        for name, digest in files.items():
            verify(VENDOR / name, digest)
    print(len(manifest['artifacts']), 'archive files checked,', len(files),
          'vendor files' if vendor else 'vendor index entries')
    if restore:
        pending[SIM / 'results/core-45/placements.csv'] = (SIM / 'models/coverage.csv').read_bytes()
        pending[VENDOR / 'SHA256SUMS'] = ''.join(
            f'{h}  {name}\n' for name, h in files.items()).encode()
        for path, data in pending.items():
            install(path, data)
    return files


def prepare_53(files):
    # The 53-page extraction reuses only these circuits, not the 52-page raw data.
    # core_util binds OUT once at import. Load rev52 before core_ports so this
    # step is independent of the caller's BP_RESULT or the core-45 default.
    import os
    os.environ['BP_REV52_DIR'] = 'rev52'
    from rev52 import add_oc_pulldowns
    from core_ports import usb_text
    from prepare_compat import ti_power
    from rev52_typec import case_text
    dest = SIM / 'results/rev52'
    with (REPORT / '52/typec.csv').open(encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            tag, delay = row['case'], int(row['delay_ms'])
            install(dest / f'tc-{tag}-{delay}.cir', case_text(tag, delay).encode())
    install(dest / 'usb-typ.cir', add_oc_pulldowns(usb_text()).encode())
    verify(VENDOR / TPS, files[TPS])
    install(SIM / 'models/compat/TPS2553_ps.lib', ti_power('TPS2553').encode())
    print('53-page inputs ready')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--restore', action='store_true', help='restore snapshots and local checksum list')
    parser.add_argument('--check-vendor', action='store_true', help='also verify every local vendor file')
    parser.add_argument('--prepare-53', action='store_true', help='restore inputs and build 53-page prerequisites')
    args = parser.parse_args()
    hashes = check(args.restore or args.prepare_53, args.check_vendor)
    if args.prepare_53:
        prepare_53(hashes)
