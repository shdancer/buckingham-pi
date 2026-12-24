"""Prepare local A0 ngspice candidates. No simulator or network access."""
import csv
import hashlib
import math
import re
from collections import Counter
from pathlib import Path

MODELS = Path(__file__).resolve().parents[1] / 'models'
VENDOR = MODELS / 'vendor'
OUTPUT = MODELS / 'compat'


def check(condition, message):
    if not condition:
        raise ValueError(message)


def audit():
    hashes = {}
    for row in (VENDOR / 'SHA256SUMS').read_text().splitlines():
        digest, name = row.split('  ')
        check(hashlib.sha256((VENDOR / name).read_bytes()).hexdigest() == digest, name)
        hashes[name] = digest
    # Only adapt the revisions reviewed here.
    check(hashes['TI/TPS7A91/TPS7A91_TRANS.LIB'] ==
          '434fca772976736755946bca46b8a04500aab05de91e0999abfbd36a231f1293', 'review TPS7A91')
    check(hashes['TI/TPS22918/TPS22918_TRANS.LIB'] ==
          'de4d6521d9e6ae4c6352d52fe26bffc16a9b5ad91c3cfac6e75e9ef5b1545fba', 'review TI revision')
    check(hashes['reference-only/TI/TPS22975N/TPS22975N_TRANS.LIB'] ==
          'd9b9474480868c22322a1f0b3ddff8ef5303124bef914ddac6b9b1135b5004ad', 'review TPS22975N')
    check(hashes['TI/TPS2553/tps2553_trans.lib'] ==
          '7e40f58d8c69445d15f9f153c9624a945191cb83b113f7651a20a7b44df289d8', 'review TPS2553')
    check(hashes['Eaton/HCM0703-4R7-R.sub'] ==
          'eccaec6fff01b0119ca64c566fee0dcfce762ef94c089548331d6545ad09c729', 'review Eaton revision')
    check(b'$ENCRYPTED_LIB' in (VENDOR / 'TI/TPS25947x/TPS25947x_TRANS.lib').read_bytes()[:64],
          'review TPS25947x format')
    fixed = interactive = 0
    static = set()
    for path in sorted((VENDOR / 'Samsung').glob('*.lib')):
        check(str(path.relative_to(VENDOR)) in hashes, path)
        name = path.name.removesuffix('_P.lib')
        if name.endswith('_Interactive'):
            check(b'$CDNENCSTART_ADV2' in path.read_bytes(), path)
            base = path.parent / 'LTspice' / (name + '_LT')
            sym, mod = base.with_suffix('.asy'), base.with_suffix('.mod')
            for item in (sym, mod):
                check(str(item.relative_to(VENDOR)) in hashes, item)
            attrs = sym.read_text().splitlines()
            check('SYMATTR ModelFile ' + mod.name in attrs and
                  'SYMATTR SpiceModel ' + name in attrs and
                  b'LTspice Encrypted File' in mod.read_bytes()[:128], sym)
            interactive += 1
        else:
            static.add(name)
            cards = [line.split() for line in path.read_text('latin1').splitlines()
                     if line.strip() and not line.startswith('*')]
            check(cards[0] == ['.SUBCKT', name, '1', '2'] and cards[-1] == ['.ENDS', name], path)
            for card in cards[1:-1]:
                check(card[0][0] in 'RLC' and len(card) == 4 and float(card[3]) > 0, card)
            fixed += 1
    check((fixed, interactive) == (120, 16), 'review Samsung inventory')
    check(all(n.replace('_Simple_', '_Precise_') in static and
              n.replace('_Precise_', '_Simple_') in static for n in static), 'unpaired bias')
    with (MODELS / 'coverage.csv').open(encoding='utf-8-sig') as source:
        parts = Counter(row['候选型号'] for row in csv.DictReader(source))
    with (MODELS / 'samsung-bias.csv').open(encoding='utf-8-sig') as source:
        index = list(csv.reader(source))[1:]
    indexed = set()
    for part, qty, bias, temp, c1, simple, precise in index:
        check(parts[part] == int(qty) and temp == '25', part)
        for kind, file in [('Simple', simple), ('Precise', precise)]:
            name = f'{part[:-1]}_{kind}_DC{bias}V_{temp}degC'
            check(file == name + '_P.lib' and name in static and name not in indexed, file)
            indexed.add(name)
            body = (VENDOR / 'Samsung' / file).read_text('latin1')
            check('DC bias Value = ' + bias + 'V' in body, file)
            if kind == 'Simple':
                value = re.search(r'(?m)^C1 +1 +3 +(\S+)', body)
                check(value and math.isclose(float(value[1]) * 1e6, float(c1)), file)
    check(indexed == static, 'incomplete bias index')
    for name in ('GRM033R60J105MEA2', 'GRM033R61A104KE15', 'GRM033R61A105ME44'):
        file = 'Murata/' + name + '.mod'
        body = (VENDOR / file).read_text('latin1')
        check(file in hashes and 'DC Bias Voltage = 0V' in body and 'Temperature = 25 degC' in body, file)
        cards = [line.split() for line in body.splitlines() if line.strip() and not line.startswith('*')]
        check(cards[0] == ['.SUBCKT', name, 'Port1', 'Port2'] and cards[-1] == ['.ENDS', name], file)
        for card in cards[1:-1]:
            check(card[0][0] in 'RLC' and len(card) == 4 and float(card[3]) > 0, card)
        fixed += 1
    print(len(hashes), 'hashes OK,', fixed, 'static RLC libraries,', interactive, 'LTspice pairs')


def ti_power(part):
    """Normalize control polarities before ngspice PSpice preprocessing."""
    files = {'TPS22975N': ('TPS22975N_TRANS.LIB', 3, 1),
             'TPS7A91': ('TPS7A91_TRANS.LIB', 3, 0),
             'TPS22918': ('TPS22918_TRANS.LIB', 6, 3), 'TPS2553': ('tps2553_trans.lib', 5, 0)}
    file, total, low_active = files[part]
    root = VENDOR / 'reference-only' if part == 'TPS22975N' else VENDOR
    source = (root / 'TI' / part / file).read_text('cp1252')
    if part == 'TPS2553':
        # PSpice XOR vs ngspice power operator in the enable polarity gate.
        source, count = re.subn(r'V\(A\) > \{VTHRESH\}\s*\^\s*\+ V\(B\) > \{VTHRESH\}',
                                '(V(A) > {VTHRESH}) != (V(B) > {VTHRESH})', source)
        check(count == 1, 'TPS2553 polarity')
    if part == 'TPS7A91':
        # On this board PAD is hardwired to 0. Avoid a 0 V source from 0 to 0.
        check(source.count('V_V1         PAD GND 0Vdc') == 1, part)
        source = source.replace('V_V1         PAD GND 0Vdc', '* PAD wired to 0 externally')
        source = source.replace('VALUE { {MIN(', 'VALUE { MIN(').replace('ROUT)))}    }', 'ROUT))) }')
        source = source.replace('VALUE {{IF(', 'VALUE {IF(').replace('{VSS})}}', '{VSS})}')
        source = re.sub(r'\b(COMPHYS_BASIC_GEN|AND2_BASIC_GEN|D_D|D_D1)\b',
                        r'TPS7A91_\1', source, flags=re.I)
    if part == 'TPS22975N':
        source = '* Reference only. N variant has NO output discharge. Do not bind to U3702.\n' + source
        source = source.replace('0Vdc', '0').replace('\n+\n', '\n')
        source = source.replace('+ {(1.3888E-03', '+ ((1.3888E-03').replace(')}*1e-6,0)', '))*1e-6,0)')
    source = source.replace('.IC V(Qint) {VSS}', '.IC V(Qint)={VSS}')
    source = re.sub(r'\bGND\b', 'G_RETURN', source)
    lines = source.splitlines()
    switches = reversed_count = 0
    for i, line in enumerate(lines):
        if ' VSWITCH ' not in line:
            continue
        _, name, _, *params = line.split()
        values = dict(pair.split('=') for pair in params)
        on, off = float(values['Von'].rstrip('V')), float(values['Voff'].rstrip('V'))
        device, p, n, cp, cn, model = lines[i-2].split()
        check(model == name and device.startswith('S'), name)
        if on < off:
            # With the input leads exchanged, v' = -v. End resistances stay put.
            lines[i-2] = ' '.join([device, p, n, cn, cp, model])
            on, off = -on, -off
            reversed_count += 1
        lines[i] = (f'.MODEL {name} VSWITCH(VON={on:g} VOFF={off:g} '
                    f'RON={values["Ron"]} ROFF={values["Roff"]})')
        switches += 1
    check((switches, reversed_count) == (total, low_active), 'review switch polarities')
    ground = 'AGND, SS_CTRL and PAD' if part == 'TPS7A91' else 'G_RETURN'
    return '\n'.join([f'* Local adaptation of {part}. Requires ngbehavior=ps and XSPICE.',
                      f'* {ground} must connect to node 0. Unverified.', *lines, ''])


def ti_logic(part):
    """Prepare one public behavioral library per function, never the HSPICE files."""
    files = {
        'SN74LVC1G07': ('.cir', 'd74e8c7f5976e5a591f921649a226d6533959531d17fcda59a8980952fb2cbf9'),
        'SN74LVC1T45': ('.LIB', 'a38591abb44f1df50bf9d0ad6efdafd7285aaee8ef0374a351c2554d8746a722'),
    }
    ext, digest = files[part]
    path = VENDOR / 'TI' / part / (part + ext)
    check(hashlib.sha256(path.read_bytes()).hexdigest() == digest, path)
    lines = ['* Local ngbehavior=ps candidate. Unverified.']
    scope = None
    for raw in path.read_text('cp1252').splitlines():
        line = raw.strip()
        if line.startswith('*') or not line:
            lines.append(raw)
            continue
        line = re.sub(r'\bGND\b', 'G_RETURN', line, flags=re.I)
        if part == 'SN74LVC1G07':
            # Avoid logical operator names for the gate selection parameters.
            line = re.sub(r'\b(AND|NAND|OR|NOR|XOR|XNOR)\b', r'sel_\1', line)
            if ' VSWITCH ' in line and line.startswith('.MODEL'):
                params = dict(re.findall(r'(\w+)\s*=\s*(\S+)', line))
                # Constants follow the SCAM106 local .PARAM declarations.
                values = {'{VCC_ABS_MAX}': '6.5', '{VCC_MAX}': '5.5'}
                args = ' '.join(k + '=' + values.get(v, v.strip('{}')) for k, v in params.items())
                line = line.split(' VSWITCH ')[0] + ' VSWITCH(' + args + ')'
        if line.lower().startswith('.subckt '):
            check(scope is None, line)
            scope = line.split()[1]
        if line.lower().startswith('.ends'):
            check(scope and (len(line.split()) == 1 or line.split()[1].lower() == scope.lower()), line)
            line = '.ends ' + scope
            scope = None
        lines.append(line)
    check(scope is None, part)
    return '\n'.join(lines) + '\n'


def eaton_lt():
    """Keep native LTspice switches for a later one-to-one comparison."""
    source = (VENDOR / 'Eaton/HCM0703-4R7-R.sub').read_text()
    body, trailer = source.split('.backanno')
    check(trailer.strip() == '.end', 'review LTspice trailer')
    return '* Local LTspice include with corrected ending.\n' + body + '.ends HCM0703-4R7-R\n'


def eaton_inductor():
    """Approximate the negative-Vh LTspice switch with smooth log-conductance."""
    source = (VENDOR / 'Eaton/HCM0703-4R7-R.sub').read_text()
    models = {}
    for name, args in re.findall(r'^\.model (SW\d+) SW\((.*)\)$', source, re.M):
        models[name] = {k: float(v.replace('MEG', 'e6')) for k, v in
                        (param.split('=') for param in args.split())}
    check(len(models) == 12, 'review Eaton library')
    out = ['* Local approximation of Eaton HCM0703-4R7-R. Not validated against LTspice.']
    for line in source.splitlines():
        if not line or line.startswith(('.model', '.backanno', '.end')):
            continue
        if not line.startswith('S'):
            out.append(line)
            continue
        dev, p, n, cp, cn, name = line.split()
        values = models.pop(name)
        vt, width = values['Vt'], -values['Vh']
        check(width > 0, name)
        log_off = -math.log(values['Roff'])
        delta = -math.log(values['Ron']) - log_off
        u = 'mix_' + dev
        out.append(f'Bmix_{dev} {u} 0 V=min(1,max(0,(V({cp},{cn})-{vt-width:.9g})/{2*width:.9g}))')
        out.append(f'B_{dev} {p} {n} I=V({p},{n})*exp({log_off:.16g}+({delta:.16g})'
                   f'*V({u})*V({u})*(3-2*V({u})))')
    check(not models, 'unused Eaton switch')
    return '\n'.join([*out, '.ends HCM0703-4R7-R', ''])


def check_fixtures(copies):
    """Check the vendor-only test decks without asking a simulator to load them."""
    tests = sorted((MODELS.parent / 'validation/compat').glob('*.cir'))
    for path in tests:
        deck = path.read_text()
        if path.name == 'mlcc-ac.cir':
            files = re.findall(r'(?im)^\.include models/vendor/(\S+)', deck)
            names = [Path(f).stem.removesuffix('_P') for f in files]
            calls = re.findall(r'(?im)^X\S+\s+\S+\s+0\s+(\S+)$', deck)
            check(len(files) == 7 and all((VENDOR / f).is_file() for f in files)
                  and sorted(names) == sorted(calls) and deck.rstrip().endswith('.end'), path)
            continue
        includes = re.findall(r'(?im)^\.include models/compat/(\S+)', deck)
        check(len(includes) == 1 and deck.rstrip().endswith('.end'), path)
        data = copies[includes[0]]
        parts = re.findall(r'(?im)^X\S+\s+(.+)$', deck)
        check(parts, path)
        for part in parts:
            *nodes, model = part.split()
            pins = re.search(r'(?im)^\.subckt\s+' + re.escape(model) + r'\s+(.+)$', data)
            check(pins and len(nodes) == len(pins[1].split()), part)
            if model == 'TPS7A91_TRANS':
                check(pins[1].split() == 'IN0 IN1 EN OUT0 OUT1 FB PG NRSS AGND SS_CTRL PAD'.split(), part)
                check(nodes[0] == nodes[1] and nodes[3] == nodes[4] and nodes[-3:] == ['0'] * 3, part)
            if model == 'SN74LVC1G07':
                check(pins[1].upper().split() == ['Y', 'A', 'VCC', 'AGND'], part)
            if model == 'TPS22975N_TRANS':
                check(pins[1].split() == 'CT ON VIN_0 VIN_1 VOUT_0 VOUT_1 PAD VBIAS G_RETURN'.split(), part)
                check(nodes == 'ct en vin vin out out 0 bias 0'.split(), part)
    print(len(tests), 'vendor fixtures checked')
    lt = MODELS.parent / 'validation/ltspice/c4203.cir'
    lines = lt.read_text().splitlines()
    mod = (lt.parent / lines[1].split()[1]).resolve()
    check(mod.parent == VENDOR / 'Samsung/LTspice' and mod.is_file(), lt)
    sym = mod.with_suffix('.asy').read_text()
    device, pos, neg, model, temp = lines[3].split()
    check([device, pos, neg] == ['Xc4203', 'supply', '0'] and
          'SYMATTR SpiceModel ' + model in sym and 'SYMATTR ModelFile ' + mod.name in sym and
          'SYMATTRValue' + temp in sym.replace(' ', '') and lines[-1] == '.end', lt)
    print('LTspice C4203 fixture matches symbol and file names')


if __name__ == '__main__':
    audit()
    copies = {'TPS22918_ps.lib': ti_power('TPS22918'),
              'TPS7A91_ps.lib': ti_power('TPS7A91'),
              'TPS22975N_reference_ps.lib': ti_power('TPS22975N'),
              'TPS2553_ps.lib': ti_power('TPS2553'),
              'SN74LVC1G07_ps.lib': ti_logic('SN74LVC1G07'),
              'SN74LVC1T45_ps.lib': ti_logic('SN74LVC1T45'),
              'HCM0703-4R7-R_lt.lib': eaton_lt(),
              'HCM0703-4R7-R_approx.lib': eaton_inductor()}
    OUTPUT.mkdir(exist_ok=True)
    for name, data in copies.items():
        starts = re.findall(r'(?im)^\.subckt\s+(\S+)', data)
        ends = re.findall(r'(?im)^\.ends\s+(\S+)', data)
        check(starts and [x.lower() for x in starts] == [x.lower() for x in ends], name)
        cards = '\n'.join(row for row in data.splitlines() if not row.lstrip().startswith('*'))
        check(cards.count('(') == cards.count(')') and cards.count('{') == cards.count('}'), name)
        (OUTPUT / name).write_text(data)
        print(name, len(starts), 'subcircuits, static checks only')
    check_fixtures(copies)
