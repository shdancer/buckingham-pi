"""A0 53-page coverage review. Keep old regression inputs and outputs untouched."""
import argparse
import csv
import math
import os
import re

os.environ['BP_RESULT'] = 'logic-audit'
from archive_a0 import check
from core_util import SIM, OUT, run, save, sample, edge, change
from review_change import parts, bom


def require(cond, message):
    if not cond:
        raise ValueError(message)


def inventory():
    check(False, False)
    base = SIM/'netlists/A0'
    a, b = (parts(base/i) for i in ['45', '53'])
    old, new = (bom(base/i) for i in ['45', '53'])
    delta = {k for k in b if a.get(k) != b[k] or old.get(k) != new.get(k)}
    print('Added', len(b.keys()-a.keys()), 'changed', len(delta & a.keys()),
          'same value, nets and BOM', len(b)-len(delta))
    save('delta', 'ref status schematic_change bom_change',
         [[k, 'new' if k not in a else 'changed', a.get(k) != b[k], old.get(k) != new.get(k)]
          for k in sorted(delta)])
    return b, delta


def clocks(b, delta):
    # Reproduce core_edges.xtal with separate rows for both PHYs.
    spec = {'601': ('X252024MOB4SI',24,12,18), '1801': ('NX2520SA_26',26,8,10),
            '2501': ('X322512MSB4SI',12,20,20), '2901': ('LIMING_25M',25,12,18),
            '3101': ('LIMING_25M',25,12,18), '3601': ('QT252S_37M4',37.4,18,18)}
    require({'Y'+k for k in spec} == {k for k in b if k.startswith('Y')}, 'crystal count')
    rows = []
    for ref, (model, f, cl, pin) in spec.items():
        y = 'Y'+ref
        nets = [b[y][1][k] for k in ['1','3']]
        caps = []
        for n in nets:
            c, = [k for k, (v,z) in b.items() if k.startswith('C') and set(z.values()) == {n,'GND'}]
            require(b[c][0].split()[0] == f'{pin}p', c)
            caps.append(c)
        require(not delta.intersection([y,*caps]), y)
        deck = 'Passive two-terminal load scan\n.include models/buckingham.lib\n'
        # Total extra parallel capacitance includes effective pin and stray loads.
        loads = sorted(set([pin/2+k for k in (1,3,5,7,9,10)] + [cl]))
        for i,c in enumerate(loads):
            deck += f'V{i} n{i} 0 AC 1\nX{i} n{i} 0 BP_{model}\nC{i} n{i} 0 {c}p\n'
        d = run(y, deck+f'.ac lin 4001 {f*999500} {f*1000500}\n.end\n')
        peaks = [d['frequency'].real[abs(d[f'i(v{i})']).argmin()] for i in range(len(loads))]
        for c,x in zip(loads,peaks):
            rows.append([y,*caps,f,pin,cl,c-pin/2,c,x,(x-peaks[loads.index(cl)])/f])
    save('xtal53','ref cap1 cap2 MHz per_pin_pF CL_pF extra_pF total_pF peak_Hz delta_ppm',rows)
    print('Crystals',len(spec),'load points',len(rows))


def i2c(b):
    rows = []
    with (SIM/'reports/A0/45/rise.csv').open(encoding='utf-8-sig') as f:
        prior = {int(r['ohm']):float(r['tr_ns']) for r in csv.DictReader(f) if r['pF']=='100'}
    for k, (v,z) in sorted(b.items()):
        if not k.startswith('R'):
            continue
        nets = [n for n in z.values() if re.fullmatch(r'(PMIC|TC|I2C\d+)_S(CL|DA)', n)]
        if not nets:
            continue
        n, = nets
        rail, = set(z.values()) - {n}
        supply = {'VCC_3V3_S0':3.3,'VCC_3V3_S3':3.3,'VCC_1V8_S0':1.8,'VCC_1V8_S3':1.8}[rail]
        r = {'2.2k':2200,'4.7k':4700}[v]
        # Compare the ideal RC formula to the archived independent SPICE scan.
        require(abs(prior[r]-r*100e-3*math.log(7/3))<.01, 'RC mismatch '+n)
        rows.append([n,k,rail,r,1000*supply/r,*[ns*1000/(r*math.log(7/3)) for ns in (300,1000)],
                     r*100e-3*math.log(7/3)])
    require(len(rows)==len(set(row[0] for row in rows))==16, 'pullup inventory')
    save('i2c53','net ref rail ohm sink_at_zero_mA C300ns_pF C1000ns_pF rise100pF_ns',rows)


def ddc(b):
    # The two signal paths are identical. Exercise one at a time, other line idle.
    for j,suffix in enumerate(['SCL','SDA']):
        tx,lo,hi = [k+'_'+suffix for k in ('TX','LV','HD')]
        q = 'Q'+str(3401+j)
        require(b[q]==('2SK3018',{'1':'VCC_3V3_S0','2':lo,'3':hi}),q)
        for i,(v,x,y) in enumerate([('100R',tx,lo),('20k','VCC_3V3_S0',lo),('1.8k','DDC_5V',hi)]):
            r = 'R'+str(3401+j*3+i)
            require(b[r][0]==v and set(b[r][1].values())=={x,y},r)
    rows = []
    for vt in (.8,1.4,2):
        for pf in (50,100,200,400):
            for end in ('tx','hi'):
                # Independent stiff 4.8 V rail after D3402. No display or SoC clamps.
                deck = f"""A0 DDC one-line sensitivity
.include models/buckingham.lib
Vddc dd 0 4.8
Vio io 0 3.3
R1 tx lo 100
R2 io lo 20k
R3 dd hi 1.8k
Xq hi io lo BP_2SK3018_SLK vt={vt}
Ctx tx 0 15p
Chi hi 0 {pf}p
Vdrive ctl 0 PWL(0 1 2u 1 2.001u 0)
Sdrive {end} 0 ctl 0 pull
.model pull sw(ron=20 roff=1e12 vt=.5 vh=.01)
.options method=gear reltol=.00001
.tran 2n 14u 0 2n
.end
"""
                d = run(f'ddc-{end}-{vt}-{pf}',deck)
                row = [end,vt,pf]
                for n,v in (('tx',3.3),('hi',4.8)):
                    t1,t2 = [edge(d,n,k*v,.002) for k in (.3,.7)]
                    require(math.isfinite(t2-t1) and t2>t1, (n,vt,pf,end))
                    row += [sample(d,n,.001), (t2-t1)*1e6]
                rows.append(row)
    save('ddc53','pull_end vt_V high_pF tx_low_V tx_rise_ns hd_low_V hd_rise_ns',rows)
    print('DDC cases',len(rows),'rise ranges ns',
          [(float(min(x[i] for x in rows)),float(max(x[i] for x in rows))) for i in [4,6]])


def retention():
    # No vendor files needed. Isolate the original flip-flop from the AUX feedback.
    original = (SIM/'validation/a0-45/typec.cir').read_text()
    model = re.search(r'(?ms)^\.subckt BP_LVC74 .*?^\.ends BP_LVC74',original).group()
    for level in (0,1.8):
        deck = f"""Static hold, PRE high, one rising edge
{model}
Vdd p 0 1.8
Vclr clr 0 PWL(0 0 0.1m 0 0.10001m 1.8)
Vck ck 0 PWL(0 0 1m 0 1.00001m 1.8 2m 1.8 2.00001m {level})
Xff ck p clr q p 0 BP_LVC74
.options method=gear reltol=.00001
.tran 100u 10 0 500u
.end
"""
        d = run(f'hold-{level}',deck)
        require(sample(d,'q',.5)<.1 and sample(d,'q',5)>1.7,'capture failed')
        print('CLK held at',level,'Q fall ms',edge(d,'q',.9,5,True),'Q at 9 s',sample(d,'q',9000))


def history():
    # Require generated inputs from the original regression, not a hand-drawn replacement.
    root = SIM/'results/rev53'
    for name in ('source.json','bom.csv'):
        require((root/name).read_bytes()==(SIM/'netlists/A0/53'/name).read_bytes(), name)
    def tc(tag):
        return (root/f'tc-{tag}-20-100-3-1p-1.8.cir').read_text()
    normal = tc('normal')
    require(normal!=tc('SHORT') and re.sub('(?m)^Vreq .*','',normal)==re.sub('(?m)^Vreq .*','',tc('SHORT')),
            'Review changed SHORT stimulus')
    print('SHORT differs from normal only at Vreq')
    for us in (100,500):
        t = change(normal,[('.tran 2u 116m 0 2u',f'.tran 50u 9 0 {us}u'),
                           ('.save v(aux)', '.save v(req) v(x4505.master) v(x4806.slave) v(aux)')])
        d = run(f'dwell-{us}',t)
        print('Step us',us,'gate fall ms',edge(d,'gate',1.2,100,True),
              'REQ/VALID/GATE at 8s',*[sample(d,n,8000) for n in ('req','valid','gate')])
    t = change((root/'power-5.1-0.02-0.cir').read_text(),
               [('Ven en 0 PWL(0 0 11m 0 11.01m 1.8)','Ven en 0 0'),('.tran 2u 46m','.tran 2u 33m')])
    d = run('a-disable',t,True)
    print('A_PWR_EN=0, outputs at 32ms',*[sample(d,'o'+i,32) for i in '012'])
    d = run('ov-miss',tc('miss'))
    print('OV miss, 41ms to 4V in ms',edge(d,'vbus',4,41)-41)
    for delay in ('orig','absent'):
        t = (root/'keep-nom.cir').read_text()
        if delay=='absent':
            t = change(t,[('Vtrip low 0 PWL(0 0 9.99m 0 9.9901m 1)','Vtrip low 0 0')])
        d = run('lan-'+delay,t)
        print('LAN trip',delay,'max reset after 10ms',max(d['v(rst)'][d['time']>=.01]))


if __name__=='__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--history',action='store_true',help='also probe original 53-page generated decks')
    args = ap.parse_args()
    board, changed = inventory()
    clocks(board, changed)
    i2c(board)
    ddc(board)
    retention()
    if args.history:
        history()
    print('Local output',OUT)
