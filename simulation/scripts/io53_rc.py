"""Final A0 CEC RC input. Same surrounding circuits as the MR comparison."""
from itertools import product
import os
os.environ['BP_RESULT']='io53-rc'
from core_util import SIM, OUT, save, sample, edge, np, change
from archive_a0 import verify
from review_change import parts,bom
from io53_mr import build,solve,when,slopes,recovery

def audit():
    p=SIM/'netlists/A0/53-io-mr'
    q=SIM/'netlists/A0/53-io-rc'
    verify(p/'source.json','64898a8c2fc4bb27352f56a34fa2b5d5fda9054d84c788f1d794936052f80b28')
    verify(p/'bom.csv','47f847b6c889ec86604cb9b2a553e3e62b6393da780ebbb17a513943e1de7851')
    verify(q/'source.json','d646145f434f16ba40ccce9c637fd93f6a8206c72aa62127d9b02c7d162b218a')
    verify(q/'bom.csv','fb9b5b440c5bbff756752e847b9cb9fcda5d6b522d2588b832e15e525c311f84')
    a=parts(p)
    assert a['Q4903'][1]['3']=='CEC_MR_N'
    a['Q4903'][1]['3']='CEC_TRIP'
    a['C4904']=('1n',{'1':'CEC_MR_N','2':'GND'})
    a['R4912']=('1.2k',{'1':'CEC_TRIP','2':'CEC_MR_N'})
    b=parts(q)
    x=bom(p)
    assert a==b and bom(q)==dict(x,C4904=x['C204'],R4912=x['R3409'])
    nets=[net for _,pins in b.values() for net in pins.values()]
    assert (len(b),len(nets),len(set(nets)-{''}),nets.count(''))==(1134,4057,687,274)
    assert OUT==SIM/'results/io53-rc'

def filtered(*args,rc=0,ratio=.5,**kwargs):
    return change(build(*args,**kwargs),[
        ('M4903 mr g','M4903 trip g'),('Cx4903 g mr','Cx4903 g trip'),
        ('Cd4903 mr','Cd4903 trip'),('.save v(gate)', '.save v(trip) v(gate)'),
        ('Cmr mr 0 5p',f"""Cmr mr 0 5p
R4912 trip mr {1200*(1+.01*rc)}
C4904 mr 0 {1+.2*rc}n"""),
        ('BP_SUP53 td=',f'BP_SUP53 mratio={ratio} td=')])

def power():
    rows=[]
    for load,c,ctrl in product([.5,1,2],['typ','slow','early'],['sync','held','pull']):
        for rc,ratio in [(0,.5),(1,.3),(-1,.7)]:
            e='pwl(0 3 20u 3 20.01u 0)' if ctrl=='sync' else '3'
            t=filtered(True,c,load,e,'pwl(0 1 20u 1 20.01u 0)',rc=rc,ratio=ratio)
            if ctrl=='pull':
                t+="""
Vfail fail 0 pwl(0 0 20u 0 20.01u 1)
S4901 en 0 fail 0 drain
.model drain sw(ron=100 roff=1e12 vt=.5 vh=.01)
"""
            d=solve(f'cut-{load}-{c}-{ctrl}-{rc}',t,'.015u','100u')
            diff=d['v(tx)']-d['v(io)']
            rows.append([load,c,ctrl,rc,ratio,when(d,'g',1,False),
                         when(d,'mr',1.53),when(d,'gate',.8),max(diff),
                         sum(np.diff(d['time'])[diff[:-1]>.3])*1e6,
                         min(d['v(mr)']),max(d['v(mr)']),max(d['v(trip)']-d['v(mr)'])])
    save('cut','initial_A corner mode RC MR_ratio G1_us MR30_us gate0p8_us TX_over_IO_V above0p3_us MRmin_V MRmax_V TRIP_over_MR_V',rows)

def retry():
    rows=[]
    for c,usb,width,rc in product(['typ','slow'],[0,5.1],[1,5,100,1000],[-1,0,1]):
        end=20+width
        t=filtered(True,c,.1,'3','pwl(0 1 20u 1 20.01u 0)',usb=usb,rc=rc)
        t+=f"""
Vfail fail 0 pwl(0 0 20u 0 20.01u 1 {end}u 1 {end+.01}u 0)
S4901 en 0 fail 0 drain
.model drain sw(ron=100 roff=1e12 vt=.5 vh=.01)
"""
        d=solve(f'retry-{c}-{usb}-{width}-{rc}',t,'.01u' if width<1000 else '.05u',f'{end+5}u')
        rows.append([c,usb,width,rc,sample(d,'s',end/1000),min(d['v(mr)']),
                     max(d['v(mr)']),min(d['v(trip)']),when(d,'gate',.8),d['v(gate)'][-1]])
    save('retry','corner USB_V hold_us RC residual_S0_V MRmin_V MRmax_V TRIPmin_V gate0p8_us gate_end_V',rows)

def release():
    rows=[]
    for c,rc in product(['typ','slow'],[-1,0,1]):
        d=solve(f'release-{c}-{rc}',filtered(True,c,0,'pwl(0 0 20u 0 20.01u 3)','1',rc=rc),'.02u','200u')
        rows.append([c,rc,min(d['v(mr)']),min(d['v(trip)']),when(d,'mr',3.57,False),
                     sample(d,'mr',.2)])
    save('release','corner RC MRmin_V TRIPmin_V MR70_us MR200_V',rows)

if __name__=='__main__':
    audit()
    power()
    retry()
    release()
    slopes(filtered)
    recovery(filtered)
    for name,count in [('cut',81),('retry',48),('release',6),('slope',54),('recovery',10)]:
        rows=(OUT/(name+'.csv')).read_text(encoding='utf-8-sig').splitlines()[1:]
        if len(rows)!=count or any(',nan' in row for row in rows):
            raise ValueError(name)
    print('199 runs in',OUT)
