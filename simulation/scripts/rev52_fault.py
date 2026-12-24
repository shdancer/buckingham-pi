from rev52 import *
def recovery():
    rows=[]
    for tag,floor in [('same',5.1),('mid',4.7),('uv',4.3)]:
        tx=(OUT/'peer-OV.cir').read_text()
        tx=change(tx,[('41.0001m 5.1)',f'41.0001m {floor} 44m {floor} 44.0001m 5.1)')])
        if tag=='uv':tx=change(tx,[('Vinhibit inhibit 0 PWL(0 1 20m 1 20.0001m 0)','Vinhibit inhibit 0 PWL(0 1 20m 1 20.0001m 0 41.02m 0 41.0201m 1 64m 1 64.0001m 0)')])
        d=run('ovpeer-'+tag,tx)
        rows.append([tag,floor,*[sample(d,n,t) for t in [42,49,80] for n in ('gate','i(vpeer)')]])
    save('ovpeer','case trough_V gate42 pc42 gate49 pc49 gate80 pc80',rows)
def both():
    rows=[]
    for t in (15,15.1,16):
        txt=(OUT/'wl-typ.cir').read_text()
        tx=re.sub(r'(?m)^(V8 .*?)\)$',rf'\1 {t}m 1.8 {t+.1}m 0 {t+3}m 0 {t+3.3}m 1.8)',txt)
        tx=re.sub(r'(?m)^V4 .*$', 'V4 p4 0 PWL(0 0 4m 0 4.3m 3.3 15m 3.3 15.1m 0 19m 0 19.3m 3.3)',tx)
        # Unpowered reset is high impedance. Reassert clamp at B8 = 0.9 V during recovery.
        start=t+.05;restore=t+3.15
        ramp=f'{start-.001}m 1 {start}m 0 {restore}m 0 {restore+.001}m 1 20.53m 1 20.531m 0)'
        tx=re.sub('(?m)^Vw .*$', 'Vw cw 0 PWL(0 1 5.53m 1 5.531m 0 15.03m 0 15.031m 1 '+ramp,tx)
        d=run('both-'+str(t),tx,True)
        rows.append([t-15,sample(d,'w',15.5),sample(d,'w',17),sample(d,'w',18.99),edge(d,'w',.18,19)-19])
    save('both','B8delay_ms WL15p5 WL17 WL18p99 nextRise_ms',rows)
def missing():
    rows=[]
    for k in [0,.001,.01,.02,.05,.1]:
        txt=(OUT/'iso-bias.cir').read_text()
        # Keep dynamic external load after loss of PRE, change both current sink control points.
        txt=re.sub(r'(?m)^Vdraw .*$',f'Vdraw load 0 PWL(0 0 12m 0 12.1m 1 {21+k}m 1 {21+k+.0001}m 0)',txt)
        d=run('loaded-'+str(k),txt)
        rows.append([k,max(d['v(out85)']-d['v(pre)']),max(d['v(out18)']-d['v(pre)']),sample(d,'pre',21.04)])
    save('loaded','hold_ms max85minusIN max18minusIN IN40us_V',rows)
if __name__=='__main__':recovery();missing();both()
