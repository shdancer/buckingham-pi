"""Freeze a local JLCEDA_PRO export, then audit values, pin mapping and BOM changes."""
import argparse, csv, json, re, hashlib
from pathlib import Path
SIM=Path(__file__).resolve().parents[1]
def parts(path):
    components=json.loads((path/'source.json').read_text())['components']
    out={}
    for c in components.values():
        p=c['props'];ref=p['Designator']
        if ref in out:raise ValueError(ref)
        out[ref]=(p.get('Value','') or p.get('Manufacturer Part',''), {i:v['net'] for i,v in c['pinInfoMap'].items()})
    return out

def bom(path):
    out={}
    with open(path/'bom.csv',encoding='utf-8-sig') as src:
        for row in list(csv.reader(src))[1:]:
            for ref in row[1].split():
                if ref in out:raise ValueError(ref)
                out[ref]=row[3:8]
    return out

def freeze(source,bomfile,label,sha,bomsha):
    if not re.fullmatch('[a-z0-9_-]+',label) or label in ('rev52','cross52','core-45','a0-45'):raise ValueError(label)
    folder=SIM/'results'/label
    folder.mkdir(exist_ok=True)
    for file,orig,digest in [('source.json',source,sha),('bom.csv',bomfile,bomsha)]:
        content=Path(orig).read_bytes()
        if hashlib.sha256(content).hexdigest()!=digest:raise ValueError('wrong revision '+file)
        target=folder/file
        if target.exists():
            if content!=target.read_bytes():raise ValueError('refusing to replace '+file)
        else:target.write_bytes(content)
    return folder

def audit(folder):
    prev=SIM/'results/rev52'
    a,b=parts(prev),parts(folder)
    ao,bo=bom(prev),bom(folder)
    assert a['U1']==b['U1']
    rows=[]
    for ref in sorted(set(a)|set(b)|set(ao)|set(bo)):
        old,x=a.get(ref,('',{}));new,y=b.get(ref,('',{}))
        typ=('new' if ref not in a else 'removed' if ref not in b else 'changed' if a[ref]!=b[ref] else 'bom' if ao.get(ref)!=bo.get(ref) else 'same')
        if typ!='same':
            delta=' '.join(f'{k}={x.get(k,"-")}→{y.get(k,"-")}' for k in sorted(set(x)|set(y)) if x.get(k)!=y.get(k))
            print(ref,typ,old,new,delta)
            rows.append([ref,typ,old,new,delta,ao.get(ref),bo.get(ref)])
    with (folder/'changes.csv').open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f).writerows([['ref','status','old','new','delta','old_BOM','new_BOM']]+rows)
    print(len(b),'components',sum(len(y) for _,y in b.values()),'pins',len({n for _,y in b.values() for n in y.values() if n}),'nets',len(rows),'differences')
    return rows
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['source','bom','label','sha','bomsha']:p.add_argument(k)
    args=p.parse_args()
    audit(freeze(args.source,args.bom,args.label,args.sha,args.bomsha))
