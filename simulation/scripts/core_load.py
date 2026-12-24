"""Capacitive startup and external load envelopes. No SoC models."""
from core_util import *
from core_pdn import caps,csvdata
def capcharge():
    vals={a[0]:(float(a[2]),float(a[5])) for a in csvdata(OUT/'pdn.csv')}
    rows=[]
    for nadd in (0,1):
        for case,k in [('bias',1),('name',1),('high',1.2)]:
            for ramp in (.05,.1,.3,1):
                txt='Five PMIC capacitor banks, other loads excluded\n.include models/buckingham.lib\nVsys v 0 5\nVcmd age 0 PWL(0 0 1m 0 3m 2)\n'
                banks=[]
                for net,v,lim,count in [('CPU_BIG',.85,6.5,2),('CPU_LIT',.85,5,1),('LOGIC',.75,3,1),('GPU',.75,3,1),('NPU',.75,5,2)]:
                    prefix=net.lower()
                    nom,eff=vals[net]
                    if net in ('GPU','NPU'):
                        nom+=12.1 if net=='GPU' else 12.2
                        eff+=sum(float(a[4]) for a in csvdata(OUT/'bias.csv') if a[0]=='CL05A106MQ5NUNC' and a[2]=='Precise' and float(a[1])==.75)+(2.1 if net=='GPU' else 2.2)
                    cp=eff+nadd*count*(28.051 if v==.85 else 28.356) if case=='bias' else k*(nom+47*nadd*count)
                    txt+=f"""X{prefix} v 0 age p{prefix} BP_RAIL vset={v} tstart=0 trise={ramp}m rout=.01 imax={lim} eta=.88
V{prefix} p{prefix} {prefix} 0
C{prefix} {prefix} 0 {cp}u
"""
                    banks.append([net,prefix,cp,v,lim])
                d=run(f'bank-{nadd}-{case}-{ramp}',txt+'.tran .25u 2.5m\n.end\n')
                for net,p,cp,v,lim in banks:
                    cur=d[f'i(v{p})'].max()
                    rows.append([nadd,case,ramp,net,cp,lim,cur,edge(d,p,.95*v)-1,-d['i(vsys)'].min()])
    save('banks','extra7 caps ramp_ms rail uF limit_A peak_A to95_ms combined5Vpeak_A',rows)
def drive():
    rows=[]
    for corner,r in product_local((-1,0,1),(0,10,30,50)):
        # 3 A initial and steady checks. 0.1% feedback tolerance.
        k=corner
        txt='U2801 and U3701 independently enabled; ideal DC inputs\n.include models/buckingham.lib\nVdc dc 0 11\n'
        for i,rt,en,co,cp in [('ssd',39,3.3,23.69,24.09),('io',39.2,1.8,24.68,0)]:
            txt+=f"""V{i} cmd{i} 0 PWL(0 0 1m 0 1.1m {en})
Re{i} cmd{i} en{i} 10k
Rg{i} en{i} 0 100k
X{i} dc en{i} f{i} b{i} 0 BP_TMI3255S vref={.6+.009*k} ifb={.5*k}u tr1090={600+(-200 if k==-1 else 300*k)}u eta=.85
Rt{i} b{i} f{i} {rt*(1+.001*k)}k
Rb{i} f{i} 0 {8.66*(1-.001*k)}k
Cff{i} b{i} f{i} 20p
C{i} b{i} 0 {co}u
"""
            if i=='ssd':
                txt+=f"""Cen enssd 0 100n
R2805 bssd shunt {10-.1*k}m
Rline shunt ssd {max(.01,r)}m
Cslot ssd 0 {cp}u
Issd ssd 0 PWL(0 0 4m 0 4.1m .2 5m .2 5.005m 3 7m 3 7.005m .2)
"""
            else:txt+='Iio bio 0 PWL(0 0 4m 0 4.1m 2.36 5m 2.36 5.005m 3 7m 3 7.005m .2)\n'
        d=run(f'buck-{k}-{r}',txt+'.tran .5u 8m\n.end\n')
        rows.append([k,r,edge(d,'ssd',3.135),sample(d,'ssd',3.9),sample(d,'ssd',6),sample(d,'bssd',6),sample(d,'bio',6),-sample(d,'i(vdc)',6)])
    save('buck','corner extra_mohm SSD3135_ms SSDidle_V SSD3A_V preShunt3A_V IOpre3A_V DC11_A',rows)
    # Independent finite hold-up intervals. DC ideal source already supplying 0.2A.
    rows=[]
    for cap in (47.78,88.4):
        for delay in (.5,1,2,5):
            d=run(f'hold-{cap}-{delay}',f"""Current deficit on 2.8A step, SSD pre/post groups
Istep a 0 PWL(0 0 1u 0 1.1u 2.8 {1.1+delay}u 2.8 {1.2+delay}u 0)
Cpost a 0 {cap/2}u
R2805 b a 10m
Cpre b 0 {cap/2}u
Rdc b 0 1meg
.tran .005u 9u
.end
""")
            rows.append([cap,delay,-1000*d['v(a)'].min()])
    save('hold','total_uF deficit_us additional_mV',rows)
def product_local(a,b):
    return [(x,y) for x in a for y in b]
def sd_phy():
    rows=[]
    for ext,cur in product_local((0,10,47,100),(.2,.8)):
        d=run(f'sd-{ext}-{cur}',f"""SD card VDD not SD signal level
.include models/buckingham.lib
Vin s 0 3.3
Ven c 0 pulse(0 1.8 1m 10u 10u 8m 40m)
R708 c en 10k
R709 en 0 100k
Xsd s en out 0 BP_SGM2590D rilim=4.7k
Csd out 0 {20.1+ext}u
Icard out 0 pulse(0 {cur} 5m 20u 20u 3m 40m)
Vio io 0 PWL(0 3.3 6m 3.3 6.1m 1.8)
Cio io 0 4.8u
.tran 1u 30m
.end
""")
        rows.append([ext,cur,edge(d,'out',2.97)-1,sample(d,'out',7),sample(d,'io',7),edge(d,'out',.3,9,True)-9,sample(d,'out',14)])
    save('sd','card_uF load_A to90_ms SD_V IO_V fall03_ms after5ms_V',rows)
    rows=[]
    for hold,c in product_local((0,.5,1,3,6,10),(20,40.9,49.08)):
        txt=f"""Ethernet dual identical branches, open drain loses supply, no PHY load
Vctl ctl 0 PWL(0 1 1m 1 1.001m 0 22m 0 22.001m 1 {25+hold}m 1 {25.001+hold}m 0)
Vs src 0 PWL(0 3.3 25m 3.3 25.001m 0)
Smain src rail src 0 sw
.model sw sw(ron=.016 roff=1g vt=2 vh=.1)
Sdis rail 0 src 0 ds
.model ds sw(ron=1g roff=230 vt=2 vh=.1)
Cload rail 0 {c}u
R2923 rail rst 4.7k
C2902 rst 0 100n
Sbuf rst 0 ctl 0 od
.model od sw(ron=10 roff=1g vt=.5 vh=.1)
.tran 5u 130m
.end
"""
        d=run(f'phy-{hold}-{c}',txt)
        ix=d['time']>.025
        rows.append([hold,c,edge(d,'rst',2.31)-1,d['v(rst)'][ix].max(),edge(d,'rail',.3,25,True)-25,sample(d,'rail',35)])
    save('phy','hold_ms uF rise70_ms reset_rebound_V rail03_ms rail_10ms_V',rows)
if __name__=='__main__':
    capcharge();drive();sd_phy()
