"""Local, repeatable ngspice batch runs for extracted A0 circuits."""
import csv, re, subprocess, os
from pathlib import Path
import numpy as np

SIM = Path(__file__).resolve().parents[1]
VAL = SIM/'validation'
OUT = SIM/'results'/os.environ.get('BP_RESULT','core-45')
OUT.mkdir(parents=True, exist_ok=True)
SRC = VAL/'core-45'
def readraw(file):
    raw = file.read_bytes()
    plots = {}
    while raw:
        h,b = raw.split(b'Binary:\n',1)
        h=h.decode('latin1')
        fields=[l.split()[1].lower() for l in h.split('Variables:\n')[1].splitlines() if l.strip()]
        count=int(re.search(r'No. Points:\s*(\d+)',h)[1])
        typ='complex128' if 'Flags: complex' in h else 'float64'
        data=np.frombuffer(b,dtype=typ,count=count*len(fields)).reshape((count,-1))
        raw=b[data.nbytes:].lstrip()
        if not np.isfinite(data).all(): raise ValueError('nonfinite '+str(file))
        plots[fields[0]]=dict(zip(fields,data.T))
    return plots
def run(name,txt=None,ps=False,timeout=40):
    path=OUT/(name+'.cir')
    if txt is None: txt=(SRC/(name+'.cir')).read_text()
    path.write_text(txt)
    log=OUT/(name+'.log')
    raw=OUT/(name+'.raw')
    if raw.exists():raw.unlink()
    with log.open('w') as fp:
        proc=subprocess.run(['ngspice','-n','-b',*(['-D','ngbehavior=ps'] if ps else []),'-r',str(raw),str(path)],stdout=fp,stderr=subprocess.STDOUT,cwd=SIM,timeout=timeout)
    info=log.read_text(errors='ignore')
    if proc.returncode or not raw.exists() or re.search('aborted|timestep too small|fatal error|^Error',info,re.I|re.M):
        raise ValueError(name+' failed, see '+str(log))
    plots=readraw(raw)
    if 'time' in plots:
        stop=re.search(r'(?im)^\.tran\s+\S+\s+([0-9.]+)([umn]?)\b',txt)
        if not stop or abs(plots['time']['time'][-1]-float(stop[1])*{'u':1e-6,'n':1e-9,'m':1e-3,'':1}[stop[2]])>1e-10:raise ValueError('incomplete '+name)
    return next(iter(plots.values())) if len(plots)==1 else plots
def save(name,header,rows):
    with (OUT/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(header.split());w.writerows(rows)
def sample(d,n,ms):
    return np.interp(ms*1e-3,d['time'],d[n] if n in d else d['v('+n+')'])
def edge(d,n,level,start=0,fall=False):
    t=d['time']*1e3; v=(d[n] if n in d else d['v('+n+')'])-level
    if fall:v=-v
    ix=np.flatnonzero((t[1:]>=start)&(v[1:]>=0)&(v[:-1]<0))
    if not ix.size: return np.nan
    i=ix[0]; return np.interp(0,v[i:i+2],t[i:i+2])
def change(txt,changes):
    for old,new in changes:
        if old not in txt:raise ValueError(old)
        txt=txt.replace(old,new)
    return txt
