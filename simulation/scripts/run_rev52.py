"""Run in order with NumPy, ngspice, local source/BOM and the 45-page results."""
from rev52 import *
import sys
def validate():
    rows=[]
    for f in sorted(OUT.glob('*.cir')):
        txt=f.read_text()
        log=f.with_suffix('.log').read_text(errors='replace')
        assert not re.search('aborted|timestep too small|fatal error|^Error',log,re.I|re.M),f
        if 'R4611' in txt:assert 'R4611 s3 rail 12k' in txt and 'R4612 rail 0 56k' in txt
        data=readraw(f.with_suffix('.raw'))
        rows.append([f.stem,','.join(data),len(next(iter(next(iter(data.values())).values()))),'TPS2553_ps.lib' in txt])
    save('runs','deck analysis points TPS2553',rows)
    print(len(rows),'solved',sum(r[3] for r in rows),'use TPS2553')
    for name,count in [('diff',1090),('typec',25),('wl',7),('iso',14),('lan',6),('pg',4),('restart',9),('pdn',5),('power',18),('peer',9),('both',3),('ovpeer',3)]:
        with (OUT/(name+'.csv')).open(encoding='utf-8-sig') as f:assert len(list(csv.reader(f)))==count+1,name
    for tag,ms,hi in [('normal',39,1),('reverse',39,1),('pre',39,0),('stale',35,0),('brown',75,0),('Aflt',75,0),('Cflt',75,0),('reset',75,0),('brown',114,1),('unplug',43,0)]:
        d=readraw(OUT/f'tc-{tag}-20.raw')['time']; assert (sample(d,'gate',ms)>1.2)==hi
if __name__=='__main__':
    if '--check' not in sys.argv:
        for part in ('rev52','rev52_typec','rev52_phy','rev52_io','rev52_extra','rev52_fault','rev52_return'):
            subprocess.run([sys.executable,'-B',str(SIM/'scripts'/(part+'.py'))],check=True,cwd=SIM)
    validate()
