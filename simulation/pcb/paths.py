"""A0 routing inventory. Never write to the live PCB or to the vendor workbook."""
import argparse
import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

SIM = Path(__file__).resolve().parents[1]
ROOT = SIM.parent
NET = SIM/'netlists/A0/53-io-rc/source.json'
PKG = ROOT/'reference/hardware/RK3576_Package_PinLength_V1.0.xlsx'
PCB = ROOT/'design/Buckingham-Pi/pcb/PCB1.epcb2'
OUT = SIM/'results/pcb'
NET_SHA = 'd646145f434f16ba40ccce9c637fd93f6a8206c72aa62127d9b02c7d162b218a'
PKG_SHA = '37208f90d3e2fba2fb2dc92ba7712677713006f90170298a26ff76b49137219d'


def write(path, fields, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(fields.split())
        w.writerows(rows)


def packages():
    import openpyxl
    if hashlib.sha256(PKG.read_bytes()).hexdigest() != PKG_SHA:
        raise ValueError('Recheck package workbook revision and units')
    book = openpyxl.load_workbook(PKG, read_only=True, data_only=True)
    lengths = {}
    for ball, _, um, mil in book['03.RK3576 Package Pin Length'].values:
        if isinstance(um, (float, int)):
            if ball in lengths or not math.isclose(um/25.4, mil, abs_tol=.001):
                raise ValueError(ball)
            lengths[ball] = um/25.4
    book.close()
    return lengths


def inventory():
    if hashlib.sha256(NET.read_bytes()).hexdigest() != NET_SHA:
        raise ValueError('Recheck schematic baseline')
    pins = defaultdict(lambda: defaultdict(list))
    series = defaultdict(list)
    for c in json.loads(NET.read_bytes())['components'].values():
        ref = c['props']['Designator']
        net = {p:x['net'] for p,x in c['pinInfoMap'].items()}
        for p,n in net.items():
            if n:
                pins[ref][n].append(p)
        if ref[0] in 'RC' and len(net)==2 and 'DNP' not in c['props'].get('Value',''):
            a,b = net.values()
            if a and b and 'GND' not in (a,b):
                series[a].append((ref,b))
                series[b].append((ref,a))
    pkg = packages()
    paths, comparisons = {}, []

    def add(n, dest, z, source='U1'):
        start = pins[source].get(n)
        candidates = [('',n)] if n in pins[dest] else [
            (r,b) for r,b in series[n] if b in pins[dest]]
        if not start or len(candidates)!=1 or n in paths:
            raise ValueError((n, start, dest, candidates))
        ref, last = candidates[0]
        ball = start[0]
        inside = pkg.get(ball) if source=='U1' else None
        if source=='U1' and inside is None and n!='UFS_REF_SRC':
            raise ValueError((n,ball))
        paths[n] = (source+'.'+'/'.join(start), ref, last,
                    dest+'.'+'/'.join(pins[dest][last]), z, inside)

    def pair(p,n,dest,z,limit,source='U1'):
        add(p,dest,z,source)
        add(n,dest,z,source)
        comparisons.append(('pair',p,n,limit))

    # Guide V1.1 tables 3-19, 21–23, 25–26, 31 and 38.
    for ch in 'AB':
        clk = 'LP4X_CLKP_'+ch
        pair(clk,'LP4X_CLKN_'+ch,'U3',90,5)
        for byte in range(2):
            dqs = f'LP4X_DQS{byte}P_{ch}'
            pair(dqs,f'LP4X_DQS{byte}N_{ch}','U3',90,5)
            comparisons.append(('strobe',dqs,clk,230))
            for signal in [f'DQ{i}' for i in range(8*byte,8*byte+8)]+[f'DMI{byte}']:
                n = f'LP4X_{signal}_{ch}'
                add(n,'U3',45)
                comparisons.append(('byte',n,dqs,90))
        for signal in ['A'+str(i) for i in range(6)]+['CSN0','CSN1','CKE0','CKE1']:
            n = f'LP4X_{signal}_{ch}'
            add(n,'U3',50)
            comparisons.append(('control',n,clk,90))
    for suffix in ['TX','RX','REFCLK']:
        clock = suffix=='REFCLK'
        pair('PCIE0_'+suffix+'P','PCIE0_'+suffix+'N','J2701',100 if clock else 85,12 if clock else 6)
    for suffix in ['D0','D1','D2','CLK']:
        pair('HD_'+suffix+'P_TX','HD_'+suffix+'N_TX','J3301',100,6)
    for way in ('TX','RX'):
        for i in (0,1):
            base = f'UFS_{way}_D{i}'
            pair(base+'P',base+'N','U4',100,6)
            base = f'C_{way}{i+1}'
            pair(base+'P_SOC',base+'N_SOC','J2201',90,6)
        pair(f'A1_{way}P_SOC',f'A1_{way}N_SOC','J2401',90,6)
    add('UFS_REF_SRC','U4','')
    for pre,j in [('C','J2201'),('HUB_UP','U2501')]:
        pair(pre+'_DP_SOC',pre+'_DM_SOC',j,90,20)
    for i in (1,2,3):
        pair(f'H{i}_DP',f'H{i}_DM','J2401' if i==1 else 'J2402',90,20,'U2501')
    for i,phy in enumerate(['U2901','U3101']):
        for direction in ['TX','RX']:
            base = f'GMAC{i}_{direction}'
            for suffix in ['CLK','D0','D1','D2','D3','CTL']:
                add(base+suffix,phy,50)
                if suffix!='CLK':
                    comparisons.append(('rgmii',base+suffix,base+'CLK',120))
        for lane in range(4):
            base = f'PHY{i}_MDI{lane}_'
            pair(base+'P',base+'N',['J3001','J3201'][i],'','',phy)
        base = f'SD{i}_'
        for signal in ['CLK','CMD','D0','D1','D2','D3']:
            add(base+signal,['J701','U3501'][i],50)
            if signal!='CLK':
                comparisons.append(('sd',base+signal,base+'CLK',120))
        add(f'RF{i}',f'J360{i+1}',50,'U3501')
    return paths, comparisons


def replay(data):
    """Single saved PCB. Fail on ambiguous history or unsupported collaboration records."""
    atoms = {}
    doc = client = None
    for line in data.decode('utf-8-sig').splitlines():
        if not line.strip():
            continue
        header, body = line.removesuffix('|').split('||',1)
        meta = json.loads(header)
        v = json.loads(body) if body else None
        kind = meta['type']
        if kind=='DOCHEAD':
            if v['docType']!='PCB' or doc not in (None,v['uuid']):
                raise ValueError('Expected one saved PCB')
            doc,client = v['uuid'],v['client']
            continue
        if not doc or kind in ('PEND','REVOKE','DELETE_DOC'):
            raise ValueError('Export a clean single-document snapshot')
        key = json.dumps(meta['id'],sort_keys=True,separators=(',',':'))
        rank = (meta['ticket'],client)
        if key in atoms and rank==atoms[key][0] and (kind,v)!=atoms[key][1:]:
            raise ValueError('Conflicting record '+key)
        if key not in atoms or rank>atoms[key][0]:
            atoms[key] = (rank,kind,v)
    if not doc:
        raise ValueError('No PCB document')
    return [(kind,v) for _,kind,v in atoms.values() if v is not None]


def geometry(records):
    rows = []
    for kind,v in records:
        net = v.get('netName') if isinstance(v,dict) else None
        if not net:
            continue
        if kind=='VIA':
            rows.append((net,kind,'',v['centerX'],v['centerY'],'','',v['viaDiameter'],'',v['holeDiameter']))
        elif kind in ('LINE','ARC') and v['layerId'] in (1,2,*range(15,47)):
            x,y,u,w = [v[k] for k in ('startX','startY','endX','endY')]
            length = math.hypot(u-x,w-y)
            if not length or v['width']<=0:
                raise ValueError('Degenerate track '+net)
            if kind=='ARC':
                angle = math.radians(abs(v['angle']))
                if v.get('arcType')!='DOT' or not 0 < angle < 2*math.pi:
                    raise ValueError('Unsupported arc on '+net)
                length *= angle/(2*math.sin(angle/2))
            rows.append((net,kind,v['layerId'],x,y,u,w,v['width'],length,''))
    return rows


def check(paths, comparisons, measured, pcb_sha):
    # Reviewed pad-to-pad copper only. Never sum branches or missing vias automatically.
    adjusted = {}
    if measured:
        with measured.open(encoding='utf-8-sig',newline='') as f:
            for row in csv.DictReader(f):
                if row['pcb_sha256'] != pcb_sha:
                    raise ValueError('Measurements belong to a different PCB snapshot')
                n = row['path']
                if n not in paths or n in adjusted:
                    raise ValueError(n)
                lengths = [float(row[k]) for k in ('planar_mil','used_via_mil','series_mil')]
                if not all(math.isfinite(x) and x>=0 for x in lengths) or not lengths[0]:
                    raise ValueError(n)
                if paths[n][-1] is not None:
                    adjusted[n] = sum(lengths)+paths[n][-1]
    for kind,a,b,limit in comparisons:
        av,bv = paths[a][-1],paths[b][-1]
        delta = av-bv if None not in (av,bv) else None
        raw = adjusted[a]-adjusted[b] if a in adjusted and b in adjusted else None
        inclusive = a.startswith('LP4X')
        state = 'unmeasured'
        if not limit or delta is None:
            state = 'manual'
        elif raw is not None:
            ok = abs(raw)<=limit if inclusive else abs(raw)<limit
            state = 'within_screen' if ok else 'review'
        yield (kind,a,b,'<=' if inclusive else '<' if limit else '',limit,
               None if delta is None else round(delta,4),
               None if raw is None else round(raw,4),state)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pcb',type=Path,default=PCB)
    p.add_argument('--measured',type=Path)
    args=p.parse_args()
    paths, rules = inventory()
    data=args.pcb.read_bytes()
    if data!=args.pcb.read_bytes():
        raise ValueError('PCB changed while reading')
    records=replay(data)
    tracks=geometry(records)
    digest=hashlib.sha256(data).hexdigest()
    if args.measured and not any(r[1]!='VIA' for r in tracks):
        raise ValueError('No routed geometry in snapshot')
    review_hash=hashlib.sha256(args.measured.read_bytes()).hexdigest() if args.measured else None
    out=OUT/(digest[:12]+('-'+review_hash[:12] if review_hash else ''))
    out.mkdir(parents=True,exist_ok=True)
    write(out/'paths.csv','path start series end_net end target_ohm U1_mil',
          [(n,*v) for n,v in paths.items()])
    write(out/'measurement-template.csv','pcb_sha256 path planar_mil used_via_mil series_mil',
          [(digest,n,'','','') for n in paths])
    write(out/'geometry.csv','net type layer x_mil y_mil end_x_mil end_y_mil width_or_diameter_mil planar_mil hole_mil',tracks)
    checks=list(check(paths,rules,args.measured,digest))
    write(out/'skew.csv','group A B relation limit_mil U1_A_minus_B_mil reviewed_delta_mil status',checks)
    info=dict(pcb_sha256=digest,schematic_sha256=NET_SHA,package_sha256=PKG_SHA,
              measured_sha256=review_hash,
              primitives=Counter(k for k,_ in records),paths=len(paths),comparisons=Counter(r[-1] for r in checks),
              geometry_rows=len(tracks),routed_nets=len({r[0] for r in tracks if r[1]!='VIA'}))
    (out/'inventory.json').write_text(json.dumps(info,indent=2)+'\n')
    print(out,info)
    if not info['routed_nets']:
        print('NO ROUTES: inventory only. No board compliance result.')

if __name__=='__main__':
    main()
