"""Regression for the TPS2553 EN polarity. Fault injection only in ignored diagnostic copies."""
from core_util import *
import math
def polarity():
    oldout=OUT/'diagnostics'
    oldout.mkdir(exist_ok=True)
    fixed=(SIM/'models/compat/TPS2553_ps.lib').read_text()
    pattern='(V(A) > {VTHRESH}) != (V(B) > {VTHRESH})'
    assert fixed.count(pattern)==1
    prior=fixed.replace(pattern,'V(A) > {VTHRESH}  ^  \n+ V(B) > {VTHRESH}')
    lib=oldout/'before-polarity.lib'
    lib.write_text(prior)
    rows=[]
    for state in ['prior','fixed']:
        for kind in ['xnor','ports-typ']:
            t=(OUT/(kind+'.cir')).read_text()
            if state=='prior':
                t=change(t,[('models/compat/TPS2553_ps.lib',str(lib))])
            if kind=='ports-typ':
                t=t.replace('v(bus) i(Vsource)','v(bus) v(en) v(xu0.u1_enok) i(Vsource)')
            d=run('diagnostics/'+state+'-'+kind,t,True)
            if kind=='xnor':
                truth=[round(sample(d,'y',t)) for t in (.0005,.0015,.0025,.0035)]
                print(state,truth)
                if state=='fixed':assert truth==[1,0,0,1]
            else:
                data=[sample(d,n,t) for n in ['en','xu0.u1_enok','o0'] for t in [.9,6]]
                print(state,data)
                if state=='fixed':
                    assert data[2]<.1 and data[3]>.9 and data[4]<.05 and data[5]>5
                rows.append([state,*truth,*data])
    save('polarity','model X00 X01 X10 X11 ENlow ENhigh gateLow gateHigh A1_before_V A1_after_V',rows)
def verify():
    rows=[]
    for f in sorted(OUT.glob('*.cir')):
        s=f.read_text()
        log=f.with_suffix('.log').read_bytes().replace(b'\x00',b'').decode(errors='replace')
        assert not re.search('aborted|timestep too small|fatal error|^Error',log,re.I|re.M),f
        if f.stem!='c4203':
            plots=readraw(f.with_suffix('.raw'))
            if 'time' in plots:
                stop=re.search(r'(?im)^\.tran\s+\S+\s+([0-9.]+)([umn]?)\b',s)
                assert abs(plots['time']['time'][-1]-float(stop[1])*{'u':1e-6,'n':1e-9,'m':1e-3,'':1}[stop[2]])<1e-10,f
        includes=' '.join(re.findall(r'(?im)^\.include\s+(.+)$',s))
        is2553='TPS2553_ps' in includes
        assert not is2553 or f.stem in ('ports-typ','ports-min','ports-max','xnor')
        rows.append([f.stem, is2553, includes])
    save('audit','case uses_TPS2553 direct_includes',rows)
    print(len(rows),'completed incl LTspice',sum(r[1] for r in rows),'use TPS2553')
    for f in [*list((VAL/'a0-45').glob('*.cir')),SIM/'models/buckingham.lib',*list((SIM/'models/custom').glob('*.lib')), *list((SIM/'models/passive').glob('*.lib'))]:
        assert not re.search('TPS2553(_ps|_TRANS)',f.read_text(),re.I),f
    for r,c,bleed,off,t in [(.85,27.7,150,20.05,21.1),(1.8,33.5,100,18.54,21.1)]:
        tau=c*.001/(1/250+1/bleed)
        print('RC estimate',tau, r*math.exp(-(t-off)/tau))
    print('WL EN discharge at 5 ms, fully charged / at 10.85 ms',3.3*math.exp(-5/4.7),3.3*(1-math.exp(-10.85/4.7))*math.exp(-5/4.7))
if __name__=='__main__':
    polarity();verify()
