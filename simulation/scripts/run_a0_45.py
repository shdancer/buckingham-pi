"""Run bounded A0-45 functional stress tests with ngspice 47 and numpy.
No EDA project writes. Optional --netlist checks the exported JSON connectivity.
"""
import argparse
import csv
import hashlib
from pathlib import Path
import json
import subprocess
import sys
import numpy as np

SIM = Path(__file__).resolve().parents[1]
SRC = SIM / 'validation/a0-45'
OUT = SIM / 'results/a0-45'
OUT.mkdir(exist_ok=True, parents=True)


def check_export(path):
    obj = json.loads(path.read_text(encoding='utf-8-sig'))
    if 'value' in obj:
        obj = json.loads(obj['value'])
    nets = {a['props']['Designator']: a['pinInfoMap'] for a in obj['components'].values()}
    if len(nets) != 961:
        raise ValueError('Review the board revision before running')
    expected = {
        'U4401': 'SYS_UV SYS_OV SYS_GOOD SYS_PGTH SYS_RAW SYS_5V SYS_SLEW GND SYS_ILIM SYS_TIMER',
        'U2604': 'C_GATE C_OV - C_OC_N USB_5V USBC_VBUS C_SLEW GND C_ILIM -',
        'U3702': 'IO_PRE_3V3 IO_PRE_3V3 IO_3V3_EN SYS_5V GND IO_3V3_CT VCC_3V3_S0 VCC_3V3_S0 GND',
        'C3709': 'SYS_5V GND', 'D202': 'SYS_5V GND', 'C4403': 'SYS_5V GND', 'C4404': 'SYS_5V GND',
        'R4401': 'SYS_RAW SYS_UV', 'R4402': 'SYS_UV GND', 'R4403': 'SYS_RAW SYS_OV', 'R4404': 'SYS_OV GND',
        'U4501': 'C_LOW_RAW GND C_VREF C_SENSE VCC_1V8_S3',
        'U4502': 'C_LOW_RAW GND C_WAIT C_SAMPLE VCC_1V8_S3 C_VBUS_OK',
        'U4503': 'C_SRC_EN C_FLT_OK RESET_L GND C_RST_OK C_OC_N C_REQ_BUF VCC_1V8_S3',
        'U4504': 'C_REQ_BUF GND C_RST_OK C_CLR_N VCC_1V8_S3 C_FLT_OK',
        'U4505': 'C_SAMPLE C_VBUS_OK - GND C_GATE C_CLR_N VCC_1V8_S3 VCC_1V8_S3',
    }
    for r, want in expected.items():
        actual = [nets[r][str(i)]['net'] or '-' for i in range(1, len(want.split())+1)]
        if actual != want.split():
            raise ValueError((r, actual, want))
    print('Export', hashlib.sha256(path.read_bytes()).hexdigest(), 'pin maps checked:', len(expected))


def run(name, base=None, swaps=()):
    text = (SRC / ((base or name) + '.cir')).read_text()
    for a, b in swaps:
        if text.count(a) != 1:
            raise ValueError((name, a))
        text = text.replace(a, b)
    stem = OUT / name.replace(".", "p")
    deck = stem.with_suffix('.cir')
    deck.write_text(text)
    raw = stem.with_suffix('.raw')
    log = stem.with_suffix('.log')
    with log.open('w') as stream:
        subprocess.run(['ngspice', '-b', '-r', str(raw), str(deck)], cwd=SIM,
                       stdout=stream, stderr=subprocess.STDOUT, check=True)
    header, binary = raw.read_bytes().split(b'Binary:\n', 1)
    cols = [a.split()[1] for a in header.decode().split('Variables:\n')[1].splitlines()]
    values = np.frombuffer(binary, dtype='d').reshape((-1, len(cols)))
    stop = next(x.split()[2] for x in text.splitlines() if x.startswith('.tran'))
    units = {'u': 1e-6, 'm': 1e-3, 'n': 1e-9}
    end = float(stop.rstrip('umn')) * units.get(stop[-1], 1)
    if not np.isfinite(values).all() or abs(values[-1, 0]-end) > 1e-11 or 'aborted' in log.read_text():
        raise ValueError('Incomplete data in ' + name)
    return dict(zip(cols, values.T))


def sample(d, key, t):
    return np.interp(t, d['time'], d[key])


def edge(d, key, level, after=0, falling=False):
    y = (d[key]-level)*(-1 if falling else 1)
    t = d['time']
    i = np.flatnonzero((y[:-1]<0) & (y[1:]>=0) & (t[1:]>after))[0]
    return np.interp(0, y[i:i+2], t[i:i+2])


def eda(name):
    file = OUT / ('eda-' + name + '.csv')
    with file.open(encoding='utf-8-sig') as src:
        names = [n.split()[0].lower() for n in next(csv.reader(src))]
    return dict(zip(names, np.loadtxt(file, delimiter=',', skiprows=1).T))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--netlist', type=Path)
    args = parser.parse_args()
    cmd = [sys.executable, str(SIM/'scripts/check_models.py')]
    if args.netlist:
        check_export(args.netlist)
        cmd.extend(['--netlist', str(args.netlist)])
    subprocess.run(cmd, check=True)
    metrics = []

    def save(case, metric, value, unit):
        metrics.append([case, metric, f'{value:.9g}', unit])

    rc = run('rc')
    for label, data in [('rc', rc), ('eda-rc', eda('rc'))] if (OUT/'eda-rc.csv').exists() else [('rc',rc)]:
        for key, expect in [('v(div)', .5), ('v(rc)', .5*(1-np.exp(-1)))]:
            value = sample(data, key, 501e-6)
            if abs(value-expect) > 1e-5:
                raise ValueError('smoke test ' + label)
            save(label, key, value, 'V')
    surge = run('surge')
    for tag, data in [('surge', surge), ('eda-surge', eda('surge'))] if (OUT/'eda-surge.csv').exists() else [('surge',surge)]:
        for k in surge:
            if k not in ('time', 'v(amps)'):
                save(tag, k, data[k].max(), 'Vpk')
                if abs(data[k].max()-surge[k].max()) > .001:
                    raise ValueError(k)
    save('surge', 'charge', np.trapezoid(surge['v(amps)'], surge['time'])*1e6, 'uC')
    alt = run('move-c3709', 'surge', [('ceramic=172u', 'ceramic=171u')])
    save('move-c3709', 'nominal', alt['v(nominal)'].max(), 'Vpk')
    for case in ['raw', 'hold']:
        d = run(case)
        for k in d:
            if k.startswith('v('):
                save(case, k, d[k].max(), 'Vpk')
        if case == 'hold':
            for level in [0.8, .562]:
                save(case, 'vbus to '+str(level), (edge(d,'v(vbus)',level,.001,True)-.001)*1e3,'ms')
            save(case, 'vdc to .88 after ramp', edge(d,'v(vdc)',.88,.013,True)-.013,'s')
    d = run('ov-recovery')
    for t in [.006, .008, .0095, .011, .012]:
        save('ov-recovery', f'permit at {t*1000:g} ms', sample(d,'v(permitted)',t),'V')
    bias = run('bias')
    for k in ('existing','tied','slow','fast'):
        key = 'v('+k+')'
        tr = edge(bias,key,.9*3.316)-edge(bias,key,.1*3.316)
        save('bias', k+' t10-90', tr*1e3, 'ms')
        save('bias', k+' avg charge current 10-90', 41.2e-6*.8*3.316/tr*1e3, 'mA')
        save('bias', k+' at 20ms', sample(bias,key,.020),'V')
    save('bias','old to 2 V after EN low',(edge(bias,'v(existing)',2,.01,True)-.01001)*1e3,'ms')
    for delay in (0,1,3,5,8):
        tied = run('qod-'+str(delay),'bias', [('11m 3.316 12m 0',f'{10+delay}m 3.316 {11+delay}m 0')])
        save('qod','tied residual delay '+str(delay)+'ms',sample(tied,'v(tied)',.020),'V')
    body = run('body')
    for k in ('old','moved','none','light','heavy'):
        save('body', k+' 10ms after off', sample(body,'v('+k+')',.011),'V')
    for k in ('io','ib','idd','ie'):
        save('body', k+' backflow', body['v('+k+')'].max()*1000,'mA')
    tc = run('typec')
    for tag, data in [('typec',tc),('eda-typec',eda('typec'))] if (OUT/'eda-typec.csv').exists() else [('typec',tc)]:
        for t, high in [(3,0),(7,0),(17,1),(19,1),(22.5,0),(30,1),(32.5,0),(41,1),(44,0)]:
            gate = sample(data,'v(gate)',t/1e3)
            if abs(gate-1.8*high)>.01:
                raise ValueError((tag,t,gate))
            save(tag, f'gate {t}ms',gate,'V')
        current = (sample(data,'v(cable)',.019)-sample(data,'v(peer)',.019))/.199 if tag.startswith('eda') else sample(data,'i(vpeer)',.019)
        save(tag, 'board to peer 19ms', current, 'A')
        save(tag, 'sample delay from req midpoint',(edge(data,'v(ck)',.9)-.002005)*1e6, 'us')
        if abs(current-sample(tc,'i(vpeer)',.019)) > .001:
            raise ValueError('peer current disagreement')
    for v in (4.75,4.95,5.0,5.05,5.10,5.25):
        d = run('peer-'+str(v),'typec',[('11m 5.0)',f'11m {v})')])
        save('peer-no-FLT',str(v)+' V at 19 ms',sample(d,'i(vpeer)',.019),'A')
    for label, pwl in [('uv','16m 5.1 16.1m 0 17m 0 17.1m 5.1'),
                       ('ov','16m 5.1 16.1m 5.8 17m 5.1 20m 5.1 20.1m 4.7 20.2m 5.1')]:
        d = run(label,'typec',[('Vusb usb 0 5.1', 'Vusb usb 0 PWL(0 5.1 '+pwl+')')])
        for t in [16.5,19,20.8]:
            save(label, f'gate {t}ms',sample(d,'v(gate)',t/1000),'V')
            save(label, f'supply {t}ms',-sample(d,'i(vusb)',t/1000),'A')
    for label, swaps in [
        ('reset-before-sample', [('21m 1.8 21.01m 0 22m 0 22.01m 1.8', '11m 1.8 11.01m 0 14m 0 14.01m 1.8')]),
        ('dead-logic',[('V18 vdd 0 1.8','V18 vdd 0 PWL(0 1.8 16m 1.8 16.1m 0 17m 0 17.1m 1.8)'),
                       ('(min(v(a,g),min(v(b,g),v(c,g)))>0.9 ? v(vdd,g) : 0)',
                        'v(vdd,g)*min(1,max(0,(min(v(a,g),min(v(b,g),v(c,g)))-0.85)/0.1))')]),
        ('usb-restart',[('Vusb usb 0 5.1','Vusb usb 0 PWL(0 5.1 16m 5.1 16.1m 0 17m 0 17.1m 5.1)'),('20m 1 20.001m 0','24m 1 24.001m 0')]),
        ('forced-reverse-flt',[('11m 5.0)', '11m 5.25)'), ('32m 1u 1u 200u','18.002m 1u 1u 200u')])]:
        d = run(label, 'typec', swaps)
        for t in [16.5,19,20.8]:
            save(label,f'gate {t}ms',sample(d,'v(gate)',t/1000),'V')
            save(label,f'peer {t}ms',sample(d,'i(vpeer)',t/1000),'A')
    rev = run('reverse')
    for k in ['fast','mid','slow','shortwire']:
        a = rev['v('+k+')']
        save('reverse', k+' peak',a.max(),'A')
        save('reverse', k+' charge',np.trapezoid(a,rev['time'])*1e6,'uC')
    for t in [2,7,13]:
        save('reverse',f'bleed {t}us',-sample(rev,'i(vexternal)',t*1e-6)*1000,'mA')
    power = run('power')
    for i in range(7):
        val = lambda node: sample(power, 'v('+node+')', (i+.3)/1000)
        save('power',str(i+1)+' total at 11V',val('sys')+val('usb'),'A')
        save('power',str(i+1)+' aux at 11V',val('usb'),'A')
        for j in '123':
            case = f'power-row{i+1}-path{j}'
            for col, unit in [('ma','V'),('ax','V'),('a','A'),('w','W')]:
                save(case,col,val(col+j),unit)
    d = run('stress')
    for t in [1,3,5,7]:
        save('stress',f'current {t}ms',-sample(d,'i(vraw)',t*.001),'A')
        save('stress',f'voltage {t}ms',sample(d,'v(sys)',t*.001),'V')
    for theta in (10,20,30,50):
        save('thermal',f'one 30m contact at 6.6A and {theta} K/W',sample(d,'v(rise)',.005)*theta/30,'K')
    with (OUT/'metrics.csv').open('w') as output:
        writer = csv.writer(output,lineterminator='\n')
        writer.writerow(['case','metric','value','unit'])
        writer.writerows(metrics)
    print(len(metrics), 'metrics in', OUT/'metrics.csv')


if __name__ == '__main__':
    main()
