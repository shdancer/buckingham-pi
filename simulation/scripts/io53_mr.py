"""Compare Q4903 fitted and absent with the same MOS, rail and load assumptions."""
import os
from itertools import product
if __name__=='__main__': os.environ['BP_RESULT']='io53-mr'
else: os.environ.setdefault('BP_RESULT','io53-mr')
from core_util import OUT, SIM, save, sample, edge, np
from io53_cec import circuit, solve

def mos(i,g,d,vt,scale):
    return f"""
.model q{i} nmos(level=1 kp=2 vto={vt-.015811} rs=.02 rd=.08)
M{i} {d} {g} 0 0 q{i} W=10u L=10u
Cg{i} {g} 0 {55.3*scale}p
Cx{i} {g} {d} {5.37*scale}p
Cd{i} {d} 0 {4.31*scale}p
"""

def build(fit,corner,load,enable,hold,vs='3.3',usb='5.1',vt=1.4,clamp=False):
    scale,v1,v2,v3,rmr={'typ':(1,.75,.75,.75,90),'slow':(2,.5,.5,1,70),
                         'early':(1,1,1,.5,90)}[corner]
    t=circuit(3.3,usb,vt=vt,clamp=clamp,delay=180)
    if fit:
        t=t.replace('X4902 sns usb usb','X4902 sns mr usb')
    return t.replace('Vs s 0 3.3',f"""Vs supply 0 {vs}
Ven ctrl 0 {enable}
R3705 ctrl en 10k
R3706 en 0 100k
Vhold hold 0 {hold}
Smain supply s hold 0 power
.model power sw(ron=.001 roff=1e12 vt=.5 vh=.01)
Cbulk s 0 41.2u
R3714 s io 0.1
C3726 io 0 100n
Rload s 0 {3.3/load if load else 1e12}
R4906 s 0 270
R4903 s g 4.7k
R4904 s d 47
R4905 s d 47
Rmr usb mr {rmr}k
Cmr mr 0 5p
{mos(4901,'en','g',v1,scale)}
{mos(4902,'g','d',v2,scale)}
{mos(4903,'g','mr',v3,scale) if fit else ''}
""").replace('Vinj inj s','Vinj inj io').replace('.save v(gate)',
            '.save v(gate) v(io) v(mr) v(en) v(g) v(d)')

def when(d,n,level,fall=True):
    x=edge(d,n,level,.020,fall)
    return x*1000-20 if np.isfinite(x) else 'none'

def shutdown():
    rows=[]
    for fit,c,load,lead in product([0,1],['typ','slow','early'],[0,.25,.5,1,2],[0,5,'held']):
        # t=20 us = PLDO4 starts to fall. Rail switch opening is a separate stimulus.
        e='3' if lead=='held' else 'pwl(0 3 20u 3 20.01u 0)'
        h=20 if lead=='held' else 20+lead
        t=build(fit,c,load,e,f'pwl(0 1 {h}u 1 {h+.01}u 0)')
        d=solve(f'down-{fit}-{c}-{load}-{lead}',t,'.01u','240u')
        delta=d['v(tx)']-d['v(io)']
        bleed=(d['v(s)']-d['v(d)'])/23.5
        rows.append([fit,c,load,lead,when(d,'en',.8),when(d,'g',1,False),
                     when(d,'mr',1.53),when(d,'gate',.8),max(delta),
                     sum(np.diff(d['time'])[delta[:-1]>.3])*1e6,
                     max(bleed)*1e3,sample(d,'s',.22),min(d['v(g)']),max(d['v(mr)'])])
    save('down','Q4903 corner initial_A opening_us EN0p8_us G1_us MR30_us gate0p8_us TX_over_IO_V above0p3_us bleed_mA S200_V Gmin_V MRmax_V',rows)

def coupling():
    rows=[]
    for fit,c,case in product([0,1],['typ','slow','early'],['usbOff','usbOn','shortEN','recover','cold']):
        en='3'
        usb='5.1'
        vs='3.3'
        if case=='usbOff':usb='pwl(0 5.1 20u 5.1 21u 0)'
        if case=='usbOn':usb='pwl(0 0 20u 0 21u 5.1)'
        if case=='shortEN':en='pwl(0 3 20u 3 20.01u 0 25u 0 25.01u 3)'
        if case=='recover':en='pwl(0 0 20u 0 20.01u 3)'
        if case=='cold':
            en='pwl(0 0 20u 0 20.01u 3)'
            vs='pwl(0 0 25u 0 1025u 3.3)'
        t=build(fit,c,0,en,'1',vs,usb)
        d=solve(f'couple-{fit}-{c}-{case}',t,'.01u' if case!='cold' else '.1u',
                '80u' if case!='cold' else '1100u')
        g=d['v(g)'];mr=d['v(mr)']
        rows.append([fit,c,case,min(g),max(g),min(mr),max(mr),mr[-1],max(d['v(en)']),
                     max((d['v(s)']-d['v(d)'])/23.5)*1e3,d['v(gate)'][-1]])
    save('coupling','Q4903 corner case Gmin_V Gmax_V MRmin_V MRmax_V MRend_V ENmax_V bleed_mA gate_end_V',rows)

def slopes(builder=build):
    rows=[]
    for c,fall,threshold,load in product(['typ','slow','early'],[1,100,1000],[.5,.8,1.1],[.5,1]):
        # Scan switch trip points in the ON pin transition band, no assumed internal delay.
        t=builder(True,c,load,f'pwl(0 3 20u 3 {20+fall}u 0)','0')
        t=t.replace('Smain supply s hold 0 power','Smain supply s en 0 power')
        t=t.replace('vt=.5 vh=.01',f'vt={threshold+.001} vh=.001')
        d=solve(f'slope-{c}-{fall}-{threshold}-{load}',t,'.02u' if fall<1000 else '.1u',f'{fall+150}u')
        diff=d['v(tx)']-d['v(io)']
        opened=when(d,'en',threshold)
        off=when(d,'gate',.8)
        rows.append([c,fall,threshold,load,opened,when(d,'mr',1.53),off,off-opened,
                     max(diff),sum(np.diff(d['time'])[diff[:-1]>.3])*1e6,
                     max((d['v(s)']-d['v(d)'])/23.5)*1e3])
    save('slope','corner PLDO4_fall_us switch_trip_V initial_A opened_us MR30_us gate0p8_us lag_us TX_over_IO_V above0p3_us bleed_mA',rows)

def spike():
    rows=[]
    for c,cap,usb,step in product(['typ','slow'],[0,10,22,47],[0,5.1],[.2,1]):
        # Cmr includes 5p of MR input even when cap=0.
        t=build(True,c,0,'pwl(0 0 20u 0 20.01u 3)','1',usb=usb)
        t=t.replace('Cmr mr 0 5p',f'Cmr mr 0 {5+cap}p')
        d=solve(f'spike-{c}-{cap}-{usb}-{step}',t,f'{step}n','33u')
        mr=d['v(mr)']
        rows.append([c,cap,usb,step,min(mr),max(mr),
                     sum(np.diff(d['time'])[mr[:-1]<-.1])*1e9,
                     when(d,'mr',3.57,False)])
    save('spike','corner extra_pF usb_V step_ns MRmin_V MRmax_V below_minus100mV_ns MR70_us',rows)

def recovery(builder=build):
    rows=[]
    for case,td in product(['cycle','dip','usb','warm','sag'],[180,420]):
        e='3'
        vs='3.3'
        usb='5.1'
        if case in ('cycle','dip'):e='pwl(0 3 1m 3 1.001m 0 5m 0 5.001m 3)'
        if case=='usb':usb='pwl(0 5.1 1m 5.1 2m 0 5m 0 6m 5.1)'
        if case in ('cycle','sag'):vs='pwl(0 3.3 1.005m 3.3 2m 0 5.01m 0 6.01m 3.3)'
        t=builder(True,'typ',0,e,'1',vs,usb).replace('td=180m',f'td={td}m')
        if case=='warm':
            t=t.replace('Rpd tx 0 1000000000000.0','Spd tx 0 pd 0 bias\nVpd pd 0 pwl(0 0 1m 0 1.001m 1 5m 1 5.001m 0)\n.model bias sw(ron=10k roff=1e12 vt=.5 vh=.05)')
        d=solve(f'restore-{case}-{td}',t,'10u',f'{td+15}m')
        ready=edge(d,'gate',2,5)
        if case=='warm':
            assert not np.isfinite(ready) and sample(d,'hd',3)<1.5
        else:
            assert td+4.9<ready<td+6.2,(case,ready)
        rows.append([case,td,sample(d,'mr',3),sample(d,'gate',3),sample(d,'hd',3),
                     ready if np.isfinite(ready) else 'held',d['v(gate)'][-1],d['v(hd)'][-1]])
    save('recovery','case delay_ms MR3_V gate3_V HD3_V gate2_ms gate_end_V HD_end_V',rows)

def bounce():
    rows=[]
    for c,cap,usb,width in product(['typ','slow'],[0,47],[0,5.1],[5,100,1000]):
        end=20+width
        t=build(True,c,.1,'3',f'pwl(0 1 20u 1 20.01u 0 {end+5}u 0 {end+5.01}u 1)',usb=usb)
        t=t.replace('Cmr mr 0 5p',f"""Cmr mr 0 {5+cap}p
Vfail fail 0 pwl(0 0 20u 0 20.01u 1 {end}u 1 {end+.01}u 0)
S4901 en 0 fail 0 drain
.model drain sw(ron=100 roff=1e12 vt=.5 vh=.01)""")
        # Stop BEFORE re-connecting the main power switch. S0 is residual charge.
        d=solve(f'bounce-{c}-{cap}-{usb}-{width}',t,'.01u',f'{end+4.9}u')
        mr=d['v(mr)']
        rows.append([c,cap,usb,width,sample(d,'s',end/1000),min(mr),max(mr),
                     when(d,'gate',.8),max(d['v(tx)']-d['v(io)'])])
    save('bounce','corner extra_pF usb_V hold_us residual_S0_V MRmin_V MRmax_V gate0p8_us TX_over_IO_V',rows)

def audit():
    from archive_a0 import verify
    from review_change import parts,bom
    p=SIM/'netlists/A0/53-io'
    q=SIM/'netlists/A0/53-io-mr'
    verify(p/'source.json','14267f0ee0565b23eb131d9bb058afe806552a191374c6642cd389095ded4944')
    verify(p/'bom.csv','ca2cde67756089f6c3861b96a91f870fbb723ee36dbc92fbe3049bab5cb18812')
    verify(q/'source.json','64898a8c2fc4bb27352f56a34fa2b5d5fda9054d84c788f1d794936052f80b28')
    verify(q/'bom.csv','47f847b6c889ec86604cb9b2a553e3e62b6393da780ebbb17a513943e1de7851')
    a=parts(p)
    a['Q4903']=('DMG1012T-7',{'1':'IO_BLEED_G','2':'GND','3':'CEC_MR_N'})
    assert a['U4902'][1]['3']=='USB_5V'
    a['U4902'][1]['3']='CEC_MR_N'
    b=parts(q)
    assert a==b and bom(q)==dict(bom(p),Q4903=bom(p)['Q3405'])
    nets=[net for _,pins in b.values() for net in pins.values()]
    assert (len(b),len(nets),len(set(nets)-{''}),nets.count(''))==(1132,4053,686,274)
    assert OUT==SIM/'results/io53-mr'

def validate():
    import re
    count=0
    for name,n in [('down',90),('coupling',30),('slope',54),('spike',32),('recovery',10),('bounce',24)]:
        rows=(OUT/(name+'.csv')).read_text(encoding='utf-8-sig').splitlines()[1:]
        if len(rows)!=n or any(',nan' in s for s in rows):
            raise ValueError(name)
        count+=len(rows)
    logs=list(OUT.glob('*.log'))
    if len(logs)!=count: raise ValueError(len(logs))
    for f in logs:
        if re.search('singular matrix|aborted|fatal error|timestep too small|^Error|^Warning',
                     f.read_text(errors='replace'),re.M|re.I):
            raise ValueError(f)
    print(count,'runs checked in',OUT)

if __name__=='__main__':
    audit()
    shutdown()
    coupling()
    slopes()
    spike()
    recovery()
    bounce()
    validate()
