"""A0 bias, optional clamp paths and load sensitivity, no pin macro-models."""
import os
os.environ['BP_RESULT']='recheck'
from core_util import *
from archive_a0 import check
from review_change import parts
from fixed53 import LIB
from itertools import product

def bias():
    rows=[]
    # RK3576 PinOut V1.0 05.PinOut List and Datasheet V1.6 table 3-3.
    for v,r18,r33 in product([1.62,1.8],['10k','50k','1e12'],['10k','47k','100k','1e12']):
        t=f"""Pin pulls versus RX straps, NVMe CLKREQ, HPD, CEC, MDIO and IRQ
.include models/buckingham.lib
Vphy phy 0 {v}
V18 host 0 1.8
V33 s 0 3.3
V5 usb 0 5.1
Rstrap phy rx 4.7k
Rseries rx pad 22
Rmac pad 0 {r18}
Cpad pad 0 30p
Rnv host req 47k
Rreq req 0 {r18}
Rmd phy md 1.8k
Rmacmd md 0 {r18}
Rmd2 phy md2 1.5k
Rmacmd2 md2 0 {r18}
R2303 host irq 2.2k
Rirq irq 0 {r18}
Vhpd hd 0 pwl(0 0 1u 0 1.001u 5)
R3409 hd hin 1.2k
R3410 hin 0 47k
R3411 s hn 47k
R3412 s txh 47k
X4 hn hin 0 BP_2SK3018_SLK
X5 txh hn 0 BP_2SK3018_SLK
Ch txh 0 20p
Rhd txh 0 {r33}
R3407 txc lv 100
R3408 s lv 27k
Rcec txc 0 {r33}
X3 cec usb lv BP_2SK3018_SLK
Rext s cec 27k
Cext cec 0 200p
.tran 10n 100u
.end
"""
        d=run(f'pull-{v}-{r18}-{r33}',t)
        row=[v,r18,r33,*[sample(d,n,.099) for n in ('rx','md','md2','req','irq','txh','txc')]]
        load=(float(r18[:-1])*1000 if r18.endswith('k') else 1e12)+22
        assert abs(row[3]-v*load/(load+4700))<1e-4
        r=float(r33[:-1])*1000 if r33.endswith('k') else 1e12
        assert abs(row[8]-3.3*r/(r+47000))<.002
        rows.append(row)
    save('pulls','Vphy PD18 PD33 RX MDIO18 MDIO15 CLKREQ_HiZ TC_INT HPD CEC',rows)


def paths():
    rows=[]
    for clamp,active in product([0,1],[0,1]):
        # Same-voltage domains are either active or off. Single aggressors tested
        # separately with receiver supply held at zero. Never an allowable rating.
        t=f"""Screen inactive-domain paths with/without a hypothetical pad clamp
.include models/buckingham.lib
Vs s 0 0
Vu usb 0 {5.1*active}
Vext display 0 3.3
Rpeer display hd 27k
Xq hd usb lv BP_2SK3018_SLK
R3408 lv s 27k
R3407 lv tx 100
Rtx tx 0 1e10
Bpad tx 0 i={clamp}*max(0,(v(tx)-.45)/20)
Cpad tx 0 20p
V18 p 0 1.8
V33 p3 0 3.3
"""
        for n,src,r in [('mdio','p','1.8k'),('rx','p','4722'),('ext','p3','4.7k'),('ext18','p','4.7k')]:
            t+=f"""R{n} {src} {n} {r}
B{n} {n} 0 i={clamp}*max(0,(v({n})-.45)/20)
C{n} {n} 0 20p
"""
        d=run(f'paths-{clamp}-{active}',t+'.tran .1u 50u\n.end\n')
        val=lambda n:sample(d,n,.049)
        rows.append([clamp,active,val('tx'),1e6*val('i(vs)'),clamp*max(0,val('tx')-.45)*5e4,
                     *[1e6*(v-val(n))/r for n,v,r in [('mdio',1.8,1800),('rx',1.8,4722),('ext',3.3,4700),('ext18',1.8,4700)]]])
        assert abs(rows[-1][-2] - clamp*1e6*(3.3-.45)/4720)<.001
    save('paths','clamp USB_live TX_CEC_V intoS0_uA intoCECpad_uA MDIO_uA RX_uA I2C33_uA I2C18_uA',rows)


def wake():
    rows=[]
    for en,pull in product(['early','ordered','retained'],[10,50]):
        # Reuse 53-page VDDIO / VBAT topology. S3 retained, VBAT collapse or normal shutdown.
        vb='15m 3.3 15.1m 0' if en!='retained' else '17m 3.3'
        shut={'early':13,'ordered':14.5,'retained':18}[en]
        release=4 if en=='early' else 8
        t=f"""WL power, external wake signals, U5101 sense and VDDIO delay
{TI}TPS22918_ps.lib
{LIB}
V8 b8 0 1.8
Vbat bat 0 PWL(0 0 3m 0 4m 3.3 {vb})
R5101 bat sns 56k
R5102 sns 0 8.66k
X5101 sns b8 b8 oc 0 BP_SUP53 td=1.25m
R5103 oc en 1k
R3601 bat en 47k
C3609 en 0 10n
X3601 b8 en ct wl qod 0 TPS22918_TRANS
Rq wl qod .002
Ct ct 0 1n
Co wl 0 1.1u
Vallow cmd 0 PWL(0 0 {release}m 0 {release+.01}m 1.8 {shut}m 1.8 {shut+.01}m 0)
Rdrv cmd we 50
R3512 we 0 10k
Rdrv2 cmd be 50
R3513 be 0 10k
Rwl we 0 {pull}k
Rbt be 0 {pull}k
Vwk pulse 0 pulse(0 1 10m .01m .01m 2m 50m)
Bwl wh 0 v=v(wl)*v(pulse)
Bbt bh 0 v=v(wl)*v(pulse)
Rw wh hostwl 50
Rb bh hostbt 50
Ch hostwl 0 30p
Cb hostbt 0 30p
Bsend wake 0 v=v(cmd)*v(pulse)
Rh wake hostsend 50
Rpd hostsend 0 {pull}k
Csend hostsend 0 30p
.options method=gear reltol=.003 itl4=200
.save v(bat) v(wl) v(we) v(be) v(hostwl) v(hostbt) v(hostsend)
.tran 1u 17m 0 1u
.end
"""
        d=run(f'wake-{en}-{pull}',t,True)
        rows.append([en,pull,edge(d,'wl',1.68),edge(d,'we',1.17)-edge(d,'wl',1.68),
                     *[sample(d,n,11) for n in ('we','be','hostwl','hostbt','hostsend')],
                     sample(d,'wl',16.5)])
    save('wake','case PD_k VDDIOvalid_ms EN_after_IO_ms WL_EN BT_EN WL_WAKE_HOST BT_WAKE_HOST HOST_WAKE_BT VDDIO_end',rows)


def u3702():
    rows=[]
    # Assemble the new bias connection. Compare no reverse path to an explicitly
    # bracketed body diode; the diode is not a TPS22975 guarantee.
    for lead,body,res in product([0,1,5],[0,1],[22,100]):
        t=f"""U3702 and U4901 using IO_PRE_3V3, approximate reverse path
{LIB}
.include models/custom/interfaces.lib
Vsource src 0 PWL(0 0 1m 0 2m 3.316)
Vallow allow 0 PWL(0 1 {10+lead}m 1 {10.001+lead}m 0)
Ssrc src io allow 0 path
.model path sw(ron=.02 roff=1e12 vt=.5 vh=.05)
Cpre io 0 46u
Rpre io 0 {res}
Vsup sup 0 1.8
Vmr good 0 PWL(0 1.8 10m 1.8 10.001m 0)
Vp4 p4 0 PWL(0 0 2m 0 2.1m 3 10m 3 10.1m 0)
R4901 io sns 56k
R4902 sns 0 8.66k
X4901 sns good sup en 0 BP_SUP53 td=1.25m
R3705 p4 en 10k
R3706 en 0 100k
X3702 io io en s 0 BP_TPS22975 tr1090=2.15m td10=1.12m ron=25m
Cout s 0 41.3u
R4906 s 0 270
R4903 s g 4.7k
Cgate g 0 61p
Sgate g 0 en 0 bleed
Sbleed n 0 g 0 bleed
R4904 s n 47
R4905 s n 47
.model bleed sw(ron=.7 roff=1e10 vt=.8 vh=.02)
Vsen s a 0
Dbody a io body
.model body d(is={'1n' if body else '1e-30'} n=1.5 rs=.2)
.tran 2u 115m 0 2u
.end
"""
        if not body:t=t.replace('Dbody a io body','Rbody a io 1e14')
        d=run(f'io33-{lead}-{body}-{res}',t)
        rows.append([lead,body,res,edge(d,'s',2.9844)-edge(d,'s',.3316),edge(d,'io',2.5,10,True)-edge(d,'en',.5,10,True),
                     max(d['v(s)']-d['v(io)']),max(d['i(vsen)']),sample(d,'s',110)])
    save('io33','lead_ms body Rpre_ohm rise_ms bias_margin_ms max_diff_V peak_return_A tail100_V',rows)


def crystals():
    rows=[]
    for m,f,p,cl in [('X252024MOB4SI',24,18,12),('NX2520SA_26',26,10,8),('X322512MSB4SI',12,20,20),
                     ('LIMING_25M',25,18,12),('QT252S_37M4',37.4,18,18)]:
        for cm in [3,5,7]:
            hub=f==12
            pin=16 if hub else 0
            stray=2 if hub else 3
            choices=[(p*k+pin)/2+stray for k in (.95,1,1.05)]+[cl]
            if hub:choices.append(pin/2+stray)
            t='Passive BVD capacitance sensitivity, no active circuit\n.include models/buckingham.lib\n'
            for j,c in enumerate(choices):
                t+=f'V{j} n{j} 0 AC 1\nX{j} n{j} 0 BP_{m} cmot={cm}f\nC{j} n{j} 0 {c}p\n'
            d=run(f'xtal-{f}-{cm}',t+f'.ac lin 8001 {f*999500} {f*1000500}\n.end\n')
            peaks=[d['frequency'].real[abs(d[f'i(v{j})']).argmin()] for j in range(len(choices))]
            rows.append([f,cm,choices[1],*[(x-peaks[3])/f for x in peaks[:3]],(peaks[-1]-peaks[3])/f if hub else ''])
    save('xtal','MHz motional_fF estimated_pF minus5_ppm nominal_ppm plus5_ppm no_external_Hub_ppm',rows)


TI='.include models/compat/'
if __name__=='__main__':
    check(False,False)
    b=parts(SIM/'netlists/A0/53')
    for pin,name in [('1U22','WL_WAKE_HOST'),('1P23','BT_WAKE_HOST'),('1E21','HOST_WAKE_BT'),
                     ('1T21','PMIC_INT_L'),('AK2','TX_HPD'),('AK3','TX_CEC')]:
        assert b['U1'][1][pin]==name
    for fn in (bias,paths,wake,u3702,crystals):
        fn()
        print(fn.__name__,'done')
