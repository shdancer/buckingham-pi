"""A0 53-io. Run directly in a new process. No proprietary libraries required."""
from itertools import product
import os
os.environ['BP_RESULT'] = 'io53'
from core_util import OUT, SIM, run, save, edge, sample, np
from review_change import parts, bom
from archive_a0 import verify

SW = '.model sw sw(ron=20 roff=1e12 vt=.5 vh=.05)'
def audit():
    root = SIM/'netlists/A0'
    old, new = root/'53', root/'53-io'
    for path, sha, bsha in [
        (old, 'd0bdd1bc07b2a39a1b9a0fdc83544212a2a4c53b45ffcc47b67c43649b2d8b68',
         'a271a29aa286a55a43d9feb2324ba01fcda7246aed83f602153211362aac59ff'),
        (new, '14267f0ee0565b23eb131d9bb058afe806552a191374c6642cd389095ded4944',
         'ca2cde67756089f6c3861b96a91f870fbb723ee36dbc92fbe3049bab5cb18812')]:
        verify(path/'source.json', sha)
        verify(path/'bom.csv', bsha)
    a,b = parts(old),parts(new)
    x,y = bom(old),bom(new)
    nets = [n for _,pins in b.values() for n in pins.values()]
    assert (len(b),len(nets),len(set(nets)-{''}),nets.count('')) == (1131,4050,685,274)
    assert a.keys() <= b.keys() and x.keys() <= y.keys()
    extra = set('C4903 R4907 R4908 R4909 R4910 R4911 TP4901 U4902'.split())
    assert b.keys()-a.keys()==extra and y.keys()-x.keys()==extra-{'TP4901'}
    changes = {'R2921','R3121','R3412','Q3405'}
    assert {r for r in x if x[r]!=y[r]} == changes
    assert {r for r in a if a[r]!=b[r]} == changes|{'Q3403'}
    assert {r for r in a if a[r][1]!=b[r][1]} == {'Q3403'}
    assert a['Q3403'][1] == dict(b['Q3403'][1], **{'1':'USB_5V'})
    assert b['U4902'][1] == dict(zip('123456','CEC_GATE GND USB_5V CEC_CT CEC_SNS USB_5V'.split()))
    assert b['Q3405'][1] == {'1':'HPD_N','2':'GND','3':'TX_HPD'}
    for port,page in enumerate([29,31]):
        assert b[f'R{page}21']==('1.5kΩ',{'1':f'GMAC{port}_MDIO','2':f'PHY{port}_IO_1V8'})
        for j,suffix in enumerate(['D0','D1','D2','D3','CLK','CTL']):
            assert b[f'R{page}{15+j}']==('4.7k',{'1':f'PHY{port}_RX{suffix}',
                '2':f'PHY{port}_IO_1V8' if j in (0,2,3) else 'GND'})
    rows=[]
    for r in sorted(changes|extra|{'Q3403'}):
        before,pins=a.get(r,('',{}))
        delta=' '.join(f'{k}={pins.get(k,"-")}→{v}' for k,v in b[r][1].items() if pins.get(k)!=v)
        rows.append([r,before,b[r][0],delta,y[r][3] if r in y else ''])
    save('changes','ref old new pins LCSC',rows)

def ethernet():
    md,st=[],[]
    # Equivalent for both ports after checking net and BOM symmetry.
    for v,r,c,pd in product([1.62,1.8,1.98],[1485,1500,1515,1800],[20,50,100],[0,10]):
        t=f"""MDIO release with separate hypothetical unpowered input
Vio io 0 {v}
Rup io md {r}
Cline md 0 {c}p
Rpd md 0 {pd*1000 or 1e12}
Vd d 0 pulse(1 0 1u 1n 1n 5u 10u)
Sd md 0 d 0 sw
{SW}
Rtest io test {r}
Bcl test 0 i=max(0,v(test)-.45)/20
.tran 1n 3u
.end
"""
        d=run(f'md-{v}-{r}-{c}-{pd}',t)
        high=sample(d,'md',.003)
        assert abs(high-v/(1+r/(pd*1000 or 1e12)))<.0001
        md.append([v,r,c,pd,high,(edge(d,'md',1.2)*1e6-1000.55),
                   (v-sample(d,'md',0))*1e3/r,(v-sample(d,'test',0))*1e6/r])
    save('mdio','VDD_V pull_ohm pF PD_k_or_off high_V to1p2_ns pull_low_mA hypothetical_clamp_uA',md)
    for v,c,clear in product([1.62,1.8,1.98],[20,100],[-10,0,600]):
        t=f"""Straps, final part of the reset hold and rising edge, time origin shifted by 20 us
Vio io 0 {v}
Vp p 0 3.3
Vr rstctl 0 pwl(0 1 20u 1 20.001u 0)
Sr rst 0 rstctl 0 sw
{SW}
R23 p rst 4.7k
C02 rst 0 100n
Vpd pd 0 pwl(0 1 {20+clear}u 1 {20+clear+.001}u 0)
.model bias sw(ron=10k roff=1e12 vt=.5 vh=.05)
"""
        for name,rail,leak in [('hi','io',0),('weak','io',10),('lo','0',-10)]:
            t+=f"""R{name} {rail} {name} 4.7k
Rs{name} {name} soc{name} 22
C{name} {name} 0 {c}p
S{name} soc{name} 0 pd 0 bias
I{name} soc{name} 0 {leak}u
"""
        d=run(f'strap-{v}-{c}-{clear}',t+'.tran .05u 650u 0 .05u\n.end\n')
        first,last=edge(d,'rst',.8),edge(d,'rst',2)
        assert abs(sample(d,'hi',0)-v*10022/14722)<.0001
        st.append([v,c,clear,sample(d,'hi',0),sample(d,'weak',0),
                   sample(d,'weak',.020),sample(d,'weak',first),sample(d,'weak',last),
                   sample(d,'lo',last),first*1000-20,last*1000-20,
                   (edge(d,'weak',1.2)*1000-20-clear) if sample(d,'weak',0)<1.2 else 0])
    save('straps','VDD_V pF clear_rel_us default_V default_sink10u_V at_release_sink10u_V rst0p8_sink10u_V rst2_sink10u_V low_source10u_V rst0p8_us rst2_us settle1p2_us',st)

def hpd():
    rows=[]
    # Fit VTO to each Vgs(th) test point. K4 is swept, not guaranteed.
    for v,pd,corner,ramp in product([2.7,3,3.3,3.6],[0,10,47,100],['typ','sink','source','weak'],[1,100]):
        k4=.003 if corner=='weak' else .06
        sign={'typ':0,'sink':1,'source':-1,'weak':1}[corner]
        v4={0:1.4,1:2,-1:.8}[sign]
        v5={0:.75,1:.5,-1:1}[sign]
        t=f"""HDMI HPD two NMOS stages, 2.4 V high
Vs s 0 pwl(0 0 1u 0 {1+ramp}u {v})
Vh h 0 pwl(0 .4 140u .4 141u 2.4 190u 2.4 191u 0)
R09 h a {1200*(1+.02*sign)}
R10 a 0 {47000*(1-.02*sign)}
R11 s b {47000*(1-.02*sign)}
R12 s out {1500*(1+.02*sign)}
Rpd out 0 {pd*1000 or 1e12}
Bgin a 0 i={sign*.15}u*tanh(v(a)/.1)
Bgleak b 0 i={-sign}u*tanh(v(s)/.3)
Boff b 0 i=1u*tanh(v(b)/.1)
Bout out 0 i={sign*10+.1}u*tanh(v(s)/.3)
.model q4 nmos(level=1 kp={k4} vto={v4-(.0002/k4)**.5})
.model q5 nmos(level=1 kp=2 vto={v5-(.0005/2)**.5})
M4 b a 0 0 q4 W=10u L=10u
M5 out b 0 0 q5 W=10u L=10u
Cg4 a 0 45p
Cgd4 a b 5p
Cd4 b 0 20p
Cg5 b 0 55.3p
Cgd5 b out 5.37p
Cd5 out 0 24.31p
.options method=gear
.tran .02u 230u 0 .02u
.end
"""
        d=run(f'hpd-{v}-{pd}-{corner}-{ramp}',t)
        a,b,high=[sample(d,n,.18) for n in ('a','b','out')]
        low=sample(d,'out',.13)
        peak=max(d['v(out)'][d['time']<130e-6])
        r=1500*(1+.02*sign)
        check=(v-(sign*10+.1)*1e-6*r)/(1+r/(pd*1000 or 1e12))
        if abs(high-check)>.001 or low>.7 or high<2.1:
            raise ValueError((v,pd,corner,ramp,b,high,check,low))
        rows.append([v,pd,corner,ramp,peak,sample(d,'b',.13),low,a,b,high,
                     sample(d,'out',.225),edge(d,'out',2.1,.14)*1e3-140,
                     edge(d,'out',.7,.19,True)*1e3-190])
    save('hpd','S0_V PD_k_or_off fit ramp_us boot_peak_V N_unplug_V low_V input_V N_plug_V high_V removed_V rise_us fall_us',rows)

if __name__=='__main__':
    audit()
    ethernet()
    hpd()
    import io53_cec as cec
    cec.static()
    cec.sequencing()
    cec.transients()
    cec.loaded()
    cec.restart()
    for report, count in dict(changes=13,mdio=72,straps=18,hpd=128,cec=76,
                              sequence=12,loss=36,loaded=72,restart=8).items():
        lines=(OUT/(report+'.csv')).read_text(encoding='utf-8-sig').splitlines()
        if len(lines)!=count+1 or any(',nan' in s for s in lines):
            raise ValueError(report)
    print('422 runs completed in',OUT)
