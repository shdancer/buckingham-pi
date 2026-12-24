"""Independent A0 52-page checks. No old component macro is included."""
import os
os.environ['BP_RESULT']=os.environ.get('BP_CROSS52_DIR','cross52')
from core_util import run,save,sample,edge,OUT,SIM
from pathlib import Path
from hashlib import sha256
import re,sys,subprocess,itertools
import numpy as np
assert OUT.name not in ('rev52','core-45','a0-45')
assert sha256((SIM/'results/rev52/source.json').read_bytes()).hexdigest()=='857f628073814087e574323f220f388628073758c36c113b9963b8855643f9a2'
tests=[]
def circuit(tag,lines,tran,measures):
    deck=tag+'\n'+'\n'.join(lines)+'\n.options reltol=1e-5 method=gear\n.tran '+tran+'\n.end\n'
    d=run(tag,deck)
    tests.append((tag,deck,[(n,m,float(q(d))) for n,m,q in measures]))
    return d

def port():
    rows=[]
    def div(a,b,ref,err,ib):
        return [ref*(1+a*(1+i*err)/(b*(1-i*err)))+i*ib*a*(1+i*err) for i in [-1,1]]
    for key,lo,hi in [('ov_up',1.183,1.223),('ov_down',1.076,1.116),('uv_down',.405*.98,.405*1.02)]:
        args=(100e3,1e4,.001,25e-9) if key=='uv_down' else (34800,1e4,.001,1e-7)
        a,b,e,i=args
        rows.append([key,div(a,b,lo,e,i)[0],div(a,b,hi,e,i)[1]])
    save('window','event min_V max_V',rows)
    assert rows[2][2]<4.7<rows[1][1]<=rows[1][2]<5.1<rows[0][1]<=rows[0][2]<5.8
    # Each branch starts on, then a 5 V absorbing source is attached.
    # OV cut and recovery are prescribed, assuming RCB entry at 4.7 V.
    lines=['Vload ref 0 5','Vplug plug 0 PWL(0 0 1m 0 1.0001m 1)',
           '.model conn sw(ron=1u roff=1e11 vt=.5 vh=.01)']
    rows=[];meas=[]
    for vin,trip,ron in itertools.product([5.1,5.2],[0,83,104.1,125],[.0282,.045]):
        x=str(len(rows)); delta=vin-5/(1+.2*(2/1e4+1/11e4))
        ok=delta*1e3>trip
        drive='1' if not trip else f'PWL(0 1 .7012m 1 .7013m 0 4.05m 0 4.0501m {int(ok)})'
        v=str(vin) if not trip else f'PWL(0 5.1 .699m 5.1 .7m 5.8 1.99m 5.8 2m 4.7 3.99m 4.7 4m {vin})'
        lines += [f'Vsrc{x} a{x} 0 {v}',f'Vctrl{x} c{x} 0 {drive}',f'Smain{x} a{x} b{x} c{x} 0 conn',f'Ron{x} b{x} o{x} {ron}',
                  f'Co{x} o{x} 0 4.9u',f'Rb{x} o{x} 0 {1/(2/1e4+1/11e4)}',f'Splug{x} o{x} p{x} plug 0 conn',f'Rc{x} p{x} ref .2']
        rows.append([vin,trip,ron,delta*1e3,int(ok)])
        meas.append(('v'+x,f'find V(p{x}) at=5m',lambda d,x=x:sample(d,'p'+x,5)))
    d=circuit('peer',lines,'1u 6m 0 1u',meas)
    for j,row in enumerate(rows):
        vin,_,r,_,ok=row
        i=(sample(d,'p'+str(j),5)-5)/.2
        approx=(vin-5-r*5*(2/1e4+1/11e4))/(.2+r+.2*r*(2/1e4+1/11e4)) if ok else (5/(1+.2*(2/1e4+1/11e4))-5)/.2
        assert abs(i-approx)<2e-5
        row.extend([i,approx,(vin-5-.0169)/.2 if ok else None])
    save('peer','board_V fast_mV_0_already_on R_ohm open_mV fast_or_on i_peer_A i_kcl_A i_constant_drop_scenario_A',rows)

def charge():
    lines=[];rows=[];meas=[]
    for v,n,cer,r,gain in itertools.product([5.223,5.491],[3,4],[0,80],[20,60],[1,5]):
        x=str(len(rows)); a='a'+x
        lines += [f'V{x} s{x} 0 {v}',f'R{x} s{x} {a} 10meg', f'I{x} 0 {a} PWL(0 0 2u 0 10u {12*gain} 22u {6*gain} 70u 0)']
        for j in range(n):
            y=x+'z'+str(j)
            lines += [f'Rp{y} {a} u{y} {r}m',f'Cp{y} u{y} 0 376u']
        if cer: lines += [f'Rc{x} {a} c{x} 3m',f'Cc{x} c{x} 0 {cer}u']
        rows.append([v,n,cer,r,gain,v+300*gain/(n*376+cer)])
        meas.append(('v'+x,f'max V({a}) from=1u to=94u',lambda d,a=a:max(d['v('+a+')'])))
    d=circuit('charge',lines,'20n 95u 0 20n',meas)
    for j,row in enumerate(rows):
        a='a'+str(j)
        row.extend([sample(d,a,.094),max(d['v('+a+')'])])
        assert abs(row[-2]-row[-3])<1e-3
    save('charge','initial_V bulk_count ceramic_uF ESR_mohm gain equilibrium_V ng_end_V ng_peak_V',rows)

def tail():
    lines=['Vsrc src 0 3.316','Vctrl c 0 PWL(0 1 1m 1 1.0001m 0)', '.model sw1 sw(ron=.02 roff=1e12 vt=.5 vh=.01)',
           '.model body D(is=1n n=1.5 rs=.2)']
    rows=[];meas=[]
    for vt,load,mode in itertools.product([.48,.73,.98],[1e12,1e3,100],['off','body','qod','bleed']):
        x=str(len(rows));a='a'+x
        lines += [f'S{x} src {a} c 0 sw1',f'Sg{x} g{x} 0 c 0 sw1',f'C{x} {a} 0 41.4u',f'Roc{x} {a} 0 22.313k',f'Rssd{x} {a} 0 110k',
                  f'Rg{x} {a} g{x} 4.7k',f'Cg{x} g{x} 0 61p',f'R1x{x} {a} d{x} 47',f'R2x{x} {a} d{x} 47',
                  f'M{x} d{x} g{x} 0 0 m{x} W=10u L=10u',f'.model m{x} nmos(level=1 vto={vt} kp=2 rd=.08 rs=.02)',
                  f'Rl{x} {a} 0 {load}']
        if mode=='body': lines += [f'D{x} {a} ret{x} body',f'Cin{x} ret{x} 0 46u',f'Rin{x} ret{x} 0 100',f'Sin{x} src ret{x} c 0 sw1']
        if mode=='qod': lines += [f'Rq{x} {a} 0 230']
        if mode=='bleed': lines += [f'Rb{x} {a} 0 270']
        rows.append([vt,load,mode])
        meas.append(('v'+x,f'find V({a}) at=101m',lambda d,a=a:sample(d,a,101)))
    d=circuit('tail',lines,'5u 105m 0 5u',meas)
    for j,row in enumerate(rows):
        a='a'+str(j)
        row.extend([sample(d,a,11),sample(d,a,101)])
    save('tail','VTO_V extra_load_ohm case at10ms_V at100ms_V',rows)
    rows=[]
    for c,r,i in itertools.product([41.4,60,80],[220,270,330],[0,100,500]):
        rw=r*1.05; vf=rw*i*1e-6
        rows.append([c,r,i,3.4**2/(r*.95)*1000,vf+(3.4-vf)*np.exp(-.100/(rw*c*1e-6))])
    save('bleed','C_uF R_ohm feed_uA max_mW at100ms_V',rows)

def supply():
    # Single high-side short. Solve intact path to t_open. Cut the trace at
    # prescribed trip time. No prediction of post-open RAW ringing or retry.
    lines=[];rows=[]
    for l,c,r,load in itertools.product([4.7,1],[20,45],[.0282,.045],[0,3.5]):
        j=str(len(rows))
        raw='raw'+j;sys='sys'+j
        start=5.223+.1*load
        lines.extend([f'Vdc{j} dc{j} 0 PWL(0 {start} 1u {start} 1.01u 12)',
                      f'Rdc{j} dc{j} lx{j} .1',f'L{j} lx{j} {raw} {l}u',f'Cin{j} {raw} 0 {c}u',
                      f'Rsw{j} {raw} {sys} {r}',f'Rbulk{j} {sys} bulk{j} {0.020/3}',
                      f'Cb{j} bulk{j} 0 1128u',f'Rc{j} {sys} cer{j} .003',
                      f'Cc{j} cer{j} 0 80u',f'I{j} {sys} 0 {load}'])
        rows.append([l,c,r,load])
    d=circuit('supply',lines,'2n 18u 0 2n',[])
    events=[]
    for idx,row in enumerate(rows):
        j=str(idx);raw='raw'+j;sys='sys'+j
        current=(d['v('+raw+')']-d['v('+sys+')'])/row[2]
        ft=edge(dict(d,amps=current),'amps',3*4.9)*1e3
        for level,delay in [(5.376,1.2),(5.491,1.2),(5.491,5)]:
            trig=edge(d,raw,level)*1e3
            t=trig+delay
            assert np.isfinite(t) and t<18
            peak=sample(d,sys,t/1e3)
            tlim=min(t,ft+.5)
            events.append(row+[level,delay,trig-1,t-1,sample(d,raw,t/1e3),sample(d,'i(l'+j+')',t/1e3),peak,tlim-1,sample(d,sys,tlim/1e3)])
            k='v'+str(len(events))
            tests[-1][2].append((k,f'find V({sys}) at={t:.10f}u',peak))
    save('supply','L_uH raw_uF eFuse_ohm load_A trip_V lag_us reach_us cut_us raw_cut_V IL_A sys_cut_V earliest_us sys_with_fast_V',events)

def direct():
    import json
    data=json.loads((SIM/'results/rev52/source.json').read_text())
    nets={'VCC_3V3_S0':'S0','PHY0_3V3':'S0','PHY1_3V3':'S0','SOC_VCCIO2':'S0','SOC_VCCIO6':'S0','USB2_3V3':'S0','SYS_5V':'SYS','USBC_VBUS':'VBUS','SYS_RAW':'RAW'}
    rows=[]
    for c in data['components'].values():
        p=c['props'];k=p['Designator']
        ns={v['net'] for v in c['pinInfoMap'].values()}
        if not k.startswith('C') or 'GND' not in ns or len(ns)!=2: continue
        n=(ns-{'GND'}).pop()
        if n in nets:
            v,u=re.match(r'([.0-9]+)\s*([un])',p['Value']).groups()
            rows.append([nets[n],n,k,float(v)*(1 if u=='u' else .001)])
    save('cap','group net ref nominal_uF',rows)
    for name,target in [('S0',41.4),('VBUS',4.9),('RAW',45),('SYS',1581)]:
        total=sum(r[-1] for r in rows if r[0]==name)
        print(name,total)
        assert abs(target-total)<.001

def lt():
    rows=[]
    wine='/Applications/LTspice.app/Contents/SharedSupport/ltspice/LTspice/wine'
    for name,deck,meas in tests:
        src=OUT/('lt-'+name+'.cir')
        # 100 mOhm total source + copper is already in Rdc. Disable
        # LTspice's extra 1 mOhm on each standalone inductor.
        if name=='supply':
            deck=re.sub(r'(?m)^(L[0-9]+ .+)$',r'\1 Rser=0',deck)
        src.write_text(deck.replace('.end\n','.option plotwinsize=0\n'+''.join('.meas tran '+k+' '+m+'\n' for k,m,_ in meas)+'.end\n'))
        log=src.with_suffix('.log');log.unlink(missing_ok=True)
        with open(src.with_suffix('.out'),'wb') as f:
            subprocess.run([wine,'--enable-alt-loader=macdrv','--wait-children','--bottle=default','--workdir','C:/Program Files/ADI/LTspice','LTspice.exe','-b','-run','Z:'+str(src).replace('/',chr(92))],stdout=f,stderr=subprocess.STDOUT,timeout=100,check=True)
        text=log.read_bytes().replace(b'\x00',b'').decode(errors='ignore')
        for k,m,ng in meas:
            val=float(re.search('^'+k+r':.*?=\s*([-+.0-9eE]+)',text,re.M|re.I)[1])
            rows.append([name,k,m,ng,val,abs(val-ng)])
        assert max(t[-1] for t in rows if t[0]==name)<1e-4,name
        print(name,len(meas),max(t[-1] for t in rows if t[0]==name),flush=True)
        save('compare','case ID measure ng_V lt_V delta_V',rows)
if __name__=='__main__':
    direct();port();charge();tail();supply()
    if '--lt' in sys.argv:lt()
