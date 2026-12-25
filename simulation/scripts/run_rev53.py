"""Run the 53-page changed circuits. --check audits existing results only."""
from rev53 import *
import sys
def validate(lt):
    rows=[]
    for f in sorted(OUT.glob('*.cir')):
        if f.name.startswith('lt-'):continue
        log=f.with_suffix('.log').read_text(errors='replace')
        assert not re.search('aborted|timestep too small|fatal error|^Error|singular matrix',log,re.I|re.M),f
        d=readraw(f.with_suffix('.raw'))['time']
        stop=re.search(r'(?im)^\.tran\s+\S+\s+([0-9.]+)([um])',f.read_text())
        assert abs(d['time'][-1]-float(stop[1])*{'u':1e-6,'m':1e-3}[stop[2]])<1e-10
        if f.name.startswith('feed-'):
            assert abs(d['v(new0)'][0]-12)<.001 and abs(d['v(raw0)'][0]-5.223)<.001
        rows.append([f.name,len(d['time']),d['time'][-1]])
    assert len(rows)==112,len(rows)
    save('runs','deck points end_s',rows)
    for k,n in [('changes',46),('budget',12),('rails',36),('fault',32),('feed',32),('clip',24),('empty',15),('tc',29),('keep',16),('pulse',9),('retry',10),('threshold',4)]:
        with (OUT/(k+'.csv')).open(encoding='utf-8-sig') as f:assert len(list(csv.reader(f)))==n+1,k
    if lt:
        with (OUT/'compare.csv').open(encoding='utf-8-sig') as f:data=list(csv.DictReader(f))
        assert len(data)==32 and max(float(a['delta_V']) for a in data)<.0001
    noalert='SHORT' if legacy else 'noalert'
    for n in ['normal','reverse','mid','pre','aoc','reset','brown','unplug','pg','nofirst','direct',noalert]:
        d=readraw(OUT/('tc-'+n+'-20-100-3-1p-1.8.raw'))['time']
        assert (sample(d,'gate',95)>1.2)==(n in ['normal','reverse',noalert]),n
        assert (sample(d,'vbus',114)>4.75)==(n not in ('direct',noalert)),n
    if not legacy:
        for tag in ['pre','unplug','nochange']:
            d=readraw(OUT/f'tc-{tag}-20-100-3-1p-1.8.raw')['time']
            outgoing=sample(d,'i(vpeer)',75)
            assert (outgoing>.05)==(tag=='nochange'), (tag,outgoing)
            if tag!='nochange':
                win=d['time']>=(.0421 if tag=='unplug' else .001)
                assert max(d['i(vpeer)'][win])<1e-4 and max(d['v(gate)'][win])<.5
        d=readraw(OUT/'tc-miss-20-100-3-1p-1.8.raw')['time']
        assert 41.08<edge(d,'vbus',4,41)<41.25
    print(len(rows),'verified complete ngspice decks')
if __name__=='__main__':
    if '--check' not in sys.argv:
        from review_change import audit
        if not legacy:
            from archive_a0 import install
            for filename in ['source.json','bom.csv']:
                install(OUT/filename,(SIM/'results/rev53'/filename).read_bytes())
        audit(OUT)
        for script in ['rev53','rev53_io','rev53_limits','rev53_power','rev53_supply']:
            subprocess.run([sys.executable,'-B',str(SIM/'scripts'/(script+'.py'))]+(['--lt'] if '--lt' in sys.argv and script=='rev53_supply' else []),check=True,cwd=SIM)
    validate('--lt' in sys.argv)
