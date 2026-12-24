"""Extra windows: initial AUX delay, MR pulses, restart after disconnect, rail limit timing."""
from rev53 import *
def pulse():
    rows=[]
    for start,dt,pg in [(34,.05,0),(34,.05,1),(35.9,.005,0),(36.05,.005,0),(36.15,.005,0),(36.3,.005,0),(36.6,.005,0),(37,.005,0),(40,.005,0)]:
        deck=(OUT/'tc-normal-20-100-3-1p-1.8.cir').read_text()
        def signal(t,width):
            return f'PWL(0 0 {t}m 0 {t+.0001}m 1 {t+width}m 1 {t+width+.0001}m 0)'
        deck=setv(deck,'auxloss',signal(start,dt))
        if pg:deck=setv(deck,'bad',signal(start+.0143,dt))
        d=run(f'pulse-{start}-{pg}',deck)
        rows.append([start,dt*1000,pg,sample(d,'arc',start),edge(d,'gate',1.2,33,True),sample(d,'gate',50),sample(d,'gate',95)])
    save('pulse','start_ms duration_us pg_low RC_V gate_off_ms gate50_V gate95_V',rows)
    rows=[]
    for req in (45,70,80,81,82,85,90,93,94,100):
        slow=req>=90
        deck=(OUT/('tc-normaloff-28-120-4-10p-1.764.cir' if slow else 'tc-normaloff-20-100-3-1p-1.8.cir')).read_text()
        deck=setv(deck,'req',f'PWL(0 0 32m 0 32.0001m 1.8 40m 1.8 40.0001m 0 {req}m 0 {req+.0001}m 1.8)')
        d=run('retry-'+str(req),deck)
        rows.append([req-40,slow,edge(d,'rail',2,41),edge(d,'armed',1,41),edge(d,'gate',1.2,41),sample(d,'vbus',114)])
    save('retry','gap_ms slow pg_time_ms arm_time_ms gate_time_ms bus114_V',rows)

def limits():
    # Prescribed demand; common limit applied immediately or delayed by 250us.
    # Bound high-load dwell until C removal; no predictions of FLT time.
    lines=['USB load demand and common current clipping','Vin src 0 4.977']
    rows=[]
    for lim,clip,off in itertools.product([3.609,4.0283,4.50],[0,.25],[.02,.25,1,None]):
        j=str(len(rows));t=1+clip
        load='4.801' if off is None else f'4.801 {1+off}m 4.801 {1+off+.001}m 3.510'
        lines.extend([f'Vlim{j} lm{j} 0 PWL(0 8 {t}m 8 {t+.0001}m {lim})',f'Bpass{j} src o{j} i=min(v(lm{j}),max(0,(v(src)-v(o{j}))/.02))',f'R{j} o{j} x{j} .02',f'C{j} x{j} 0 376u',f'Cer{j} o{j} 0 10u',f'Vdraw{j} sink{j} 0 PWL(0 3.475 1m 3.475 1.001m {load})',f'Bload{j} o{j} 0 i=v(sink{j})*min(1,max(0,v(o{j})/4))'])
        rows.append([lim,clip,off])
    d=run('clip','\n'.join(lines+['.options method=gear reltol=1e-5','.tran .1u 4m 0 .1u','.end','']))
    for i,r in enumerate(rows):
        y='o'+str(i)
        r.extend([min(d[f'v({y})']),edge(d,y,4.555,1,True)-1,edge(d,y,4.455,1,True)-1,sample(d,y,3.99)])
    save('clip','lim_A start_clip_ms shed_ms min_V cross4555_ms cross4455_ms end_V',rows)
    rows=[]
    for ref,top,bot,tol,lo,hi in [('OV+',34800,10000,.001,1.18,1.23),('OV-',34800,10000,.001,1.07,1.12),('UV+',100000,39000,.01,1.17,1.23),('UV-',100000,39000,.01,1.07,1.12)]:
        rows.append([ref]+[v*(1+top*(1+i*tol)/(bot*(1-i*.001)))+1e-7*i*top*(1+i*tol) for i,v in [(-1,lo),(1,hi)]])
    save('threshold','event min_V max_V',rows)
if __name__=='__main__':limits();pulse()

def empty():
    rows=[]
    for c,req in itertools.product([4.9,5.88,14.9],[90,100,115,140,215]):
        txt=(OUT/'tc-normaloff-20-100-3-1p-1.8.cir').read_text().replace('Rload vbus 0 10.4','Rload vbus 0 1e12').replace('C2201 vbus 0 4.7u',f'C2201 vbus 0 {c-.2}u')
        txt=setv(txt,'req',f'PWL(0 0 32m 0 32.0001m 1.8 40m 1.8 40.0001m 0 {req}m 0 {req+.0001}m 1.8)')
        txt=txt.replace('.tran 2u 116m 0 2u',f'.tran 3u {req+10}m 0 3u')
        d=run(f'empty-{c}-{req}',txt)
        rows.append([c,req-40,edge(d,'ok',1,41)-40,edge(d,'armed',1,41)-40,edge(d,'gate',1.2,41)-40,sample(d,'vbus',req+9)])
    save('empty','total_uF gap_ms ok_after_ms armed_after_ms gate_after_ms final_V',rows)

if __name__=='__main__':empty()
