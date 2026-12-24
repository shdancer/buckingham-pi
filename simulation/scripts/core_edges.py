from core_util import *
from itertools import product
def memory():
    rows=[]
    for e,rm in product((-1,0,1),(5,15,30,50)):
        f=.5+.005*e
        txt='DDR external rails + UFS 4us downstream loss envelope\n'
        spec=[('v1',1.8*(1+.02*e),2,10.8,1.70),('v2',f*(1+1.2*(1+.01*e)/(1-.01*e)),3,45,1.06),('vq',f*(1+.22*(1+.01*e)/(1-.01*e)),6,45.4,.57),('q2',1.8*(1+.02*e),4,5.17,1.7)]
        for n,v,t,c,vl in spec:
            txt+=f"""V{n} i{n} 0 PWL(0 0 {t}m 0 {t+.3}m {v})
R{n} i{n} {n} {rm+(88 if n=='q2' else 0)}m
C{n} {n} 0 {c}u
I{n} {n} 0 """
            txt+='pulse(0 .56 8m .1u .1u 4u 20m)\n' if n=='q2' else 'pwl(0 0 8m 0 8.001m .5 8.5m .5 8.501m 1 9m 1 9.001m 0)\n'
        d=run(f'loss-{e}-{rm}',txt+'.tran 1u 10m\n.end\n')
        for n,v,t,c,vl in spec:
            low=d[f'v({n})'][d['time']>=.008].min()
            rows.append([n,e,rm,v,edge(d,n,vl),sample(d,n,8.4),low,1000*(low-vl)])
    save('loss','rail corner path_mohm set_V threshold_ms sample8p4_V min_V margin_mV',rows)
def boot():
    rows=[]
    for i,(e,l) in enumerate(product([-1,0,1],[-10,-1,0,1,10])):
        txt=f"""ADC, SD detect, RESET_L, switch bounce
Vref r 0 PWL(0 0 .3m 1.8)
R605 r adc {10*(1-.01*e)}k
R606 adc 0 {23.2*(1+.01*e)}k
C603 adc 0 1n
Ileak adc 0 PWL(0 0 .3m {l}u)
R604 adc mask 100
R607 r rec 10k
C604 rec 0 1n
R711 r cd 100k
C706 cd 0 1n
R707 cd cdb 100
R207 r reset 10k
R208 reset key 100
Cr reset 0 {200+e*40}n
Rp r reset {['10k','47k','1e10'][e+1]}
Vc p 0 PWL(0 0 5m 0 5.0001m 1 5.05m 1 5.0501m 0 5.1m 0 5.1001m 1 6m 1 6.0001m 0)
S1 mask 0 p 0 contact
S2 cdb 0 p 0 contact
S3 key 0 p 0 contact
.model contact sw(ron=.1 roff=100meg vt=.5 vh=.1)
.tran .5u 11m
.end
"""
        d=run('adc-'+str(i),txt)
        code=lambda ms:4095*sample(d,'adc',ms)/1.8
        rows.append([e,l,code(4),code(5.04),code(5.09),code(5.99),sample(d,'rec',4),edge(d,'cd',1.26,6)-6,edge(d,'reset',.54,5,True)-5,edge(d,'reset',1.26,6)-6])
    save('boot','corner leak_uA idle press bounce held REC_V CD70_ms RESETlow_ms RESET70_ms',rows)
def rc():
    rows=[]
    for c in (30,50,75,100,150,200,300,400):
        txt='I2C and DDC pullups, independent, no translator\nV v 0 PWL(0 0 1n 1)\n'
        for r in (1800,2200,4700,20000):
            txt+=f'R{r} v n{r} {r}\nC{r} n{r} 0 {c}p\n'
        d=run('rise'+str(c),txt+'.tran 2n 15u\n.end\n')
        for r in (1800,2200,4700,20000):
            tr=(edge(d,'n'+str(r),.7)-edge(d,'n'+str(r),.3))*1e6
            rows.append([r,c,tr,tr<=1000,tr<=300])
    save('rise','ohm pF tr_ns under1us under300ns',rows)
def xtal():
    rows=[]
    for ref,model,f,cl,p in [('601','X252024MOB4SI',24,12,18),('1801','NX2520SA_26',26,8,10),('2501','X322512MSB4SI',12,20,20),('2901_3101','LIMING_25M',25,12,18),('3601','QT252S_37M4',37.4,18,18)]:
        txt='Differential BVD load screen\n.include models/buckingham.lib\n'
        loads=[p/2+k for k in [1,3,5,7,9,10]]+[cl]
        for i,c in enumerate(loads):
            txt+=f'V{i} n{i} 0 AC 1\nX{i} n{i} 0 BP_{model}\nC{i} n{i} 0 {c}p\n'
        d=run('xtal'+ref,txt+f'.ac lin 4001 {f*999500} {f*1000500}\n.end\n')
        freq=d['frequency'].real
        fp=[freq[np.argmin(abs(d[f'i(v{i})']))] for i in range(len(loads))]
        for c,x in zip(loads,fp):rows.append([ref,f,p,c,c-p/2,cl,x,(x-fp[-1])/f])
    save('xtal','ref MHz pin_pF load_pF stray_pF CL_pF peak_Hz shift_vs_CL_ppm',rows)
if __name__=='__main__':
    memory();boot();rc();xtal()
