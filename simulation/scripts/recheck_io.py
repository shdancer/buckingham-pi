"""P1: supply ordering, external loads and one-sided power. No data signalling."""
import os
os.environ['BP_RESULT']='recheck'
from core_util import *
from review_change import parts
from archive_a0 import check
from itertools import product
from fixed53 import LIB
SW='.model sw sw(ron=20 roff=1e12 vt=.5 vh=.05)\n'
TI='.include models/compat/'
def nvme():
    rows=[]
    static=[]
    for a,b in [(1,5),(5,1)]:
        for offa,offb in [(20,25),(25,20)]:
            for cmd in [2,10]:
                t=f"""NVMe U2701 and U2702, accelerated microsecond sequencing
{TI}SN74LVC1T45_ps.lib
Va va 0 pwl(0 0 {a}u 0 {a+1}u 1.8 {offa}u 1.8 {offa+1}u 0)
Vb vb 0 pwl(0 0 {b}u 0 {b+1}u 3.3 {offb}u 3.3 {offb+1}u 0)
Vctrl ctrl 0 pwl(0 0 {cmd}u 0 {cmd+.01}u 1)
Bcmd cmd 0 v=v(va)*v(ctrl)
Rdrive cmd rst 50
R2705 rst 0 10k
R2706 perst 0 4.7k
XU2701 va 0 rst vb va perst SN74LVC1T45
Cperst perst 0 20p
Vreq ctl 0 pulse(0 1 12u 2n 2n 2u 80u)
Sreq req 0 ctl 0 sw
{SW}
R2707 va ar 47k
R2708 vb req 10k
Creq req 0 20p
Car ar 0 20p
XU2702 va 0 ar vb 0 req SN74LVC1T45
.save v(ar) v(perst) v(va) v(vb) i(Va) i(Vb)
.tran 1n 30u 0 1n
.end
"""
                # The converted TI macro cannot be trusted at zero bias.
                # Keep its fixed-rail checks separate from the isolation envelope.
                if (a,offa,cmd)==(1,20,2):
                    for x,y in [(1.8,0),(0,3.3),(1.8,3.3)]:
                        q=re.sub('(?m)^Va .*',f'Va va 0 {x}',t)
                        q=re.sub('(?m)^Vb .*',f'Vb vb 0 {y}',q)
                        z=run(f'nv-{x}-{y}',q.replace('30u','5u'),True)
                        static.append([x,y,sample(z,'ar',.004),sample(z,'perst',.004)])
                t=change(t,[(TI+'SN74LVC1T45_ps.lib',
                    'Bvalid valid 0 v=(min(v(va),v(vb))>1.65 ? 1 : 0)'),
                    ('XU2701 va 0 rst vb va perst SN74LVC1T45',
                     'Bout out 0 v=(v(rst)>.5*v(va) ? v(vb) : 0)\nSo out perst valid 0 sw'),
                    ('XU2702 va 0 ar vb 0 req SN74LVC1T45',
                     'Breturn back 0 v=(v(req)>.5*v(vb) ? v(va) : 0)\nSr ar back valid 0 sw')])
                d=run(f'nvme-{a}-{offa}-{cmd}',t)
                row=[a,b,offa,offb,cmd,edge(d,'perst',2)*1000, sample(d,'perst',.004),
                     sample(d,'perst',.016),sample(d,'ar',.013),sample(d,'ar',.016),
                     sample(d,'perst',.024),sample(d,'ar',.024)]
                assert row[7]>3 and row[8]<.3 and row[9]>1.6,row
                rows.append(row)
    save('nv_static','A_V B_V CLKREQ_A PERST_B',static)
    save('nvme','Aon_us Bon_us Aoff_us Boff_us cmd_us perst2V_us perst4 perst16 req13 req16 perst24 req24',rows)


def ufs():
    rows=[]
    for ramp,rc in [(.1,.8),(.3,1),(1,1.2)]:
        t=f"""UFS power window versus external reset and reference-valid markers
{TI}TPS22918_ps.lib
V8 b8 0 pwl(0 0 2m 0 {2+ramp}m 1.8)
V4 b4 0 pwl(0 0 4m 0 {4+ramp}m 3.3)
V3 p3 0 pwl(0 0 3m 0 {3+ramp}m 1.2 13m 1.2 13.1m 0)
Va pa 0 pwl(0 0 4m 0 {4+ramp}m 3 12m 3 12.1m 0)
R1901 p3 eq 2.2k
R1902 eq 0 100k
C1903 eq 0 {100*rc}n
R1903 pa ec 10k
R1904 ec 0 100k
C1909 ec 0 {100*rc}n
X1901 b8 eq ctq q qoq 0 TPS22918_TRANS
Rq qoq q 1m
Ctq ctq 0 220p
Coq q 0 5.17u
X1902 b4 ec ctc cc qoc 0 TPS22918_TRANS
Rc qoc cc 1m
Ctc ctc 0 220p
Coc cc 0 5.17u
Iq q 0 pulse(0 .56 9m .1u .1u 4u 60m)
Ic cc 0 pulse(0 .4 9m .1u .1u 4u 60m)
.options rshunt=1e12 method=gear reltol=.003 abstol=1n vntol=5u itl4=150
.save v(q) v(cc) v(p3) v(b4) v(ec)
.tran 1u 16m 0 1u
.end
"""
        d=run(f'ufs-{ramp}',t,True)
        q,c=edge(d,'q',1.7),edge(d,'cc',2.7)
        for clk,rst in [(5,5.5),(6,8),(8,10)]:
            rows.append([ramp,rc,q,c,q-edge(d,'q',.3),c-edge(d,'cc',.3),edge(d,'ec',1)-edge(d,'b4',3.135),
                         clk,rst,rst-max(clk,q,c),min(d['v(q)'][(d['time']>.009)&(d['time']<.009005)])])
    save('ufs','ramp_ms RC Q_ms VCC_ms Qrise_ms Vrise_ms EN_minus_VIN95_ms CLKvalid_ms reset_release_ms margin_ms Qpulse_V',rows)


def sd():
    rows=[]
    for card,ext in product([0,47,100],[0,10000]):
        t=f"""SD switch, card in socket, 5 candidate signal pulls lumped, VCCIO commanded
.include models/buckingham.lib
Vin s 0 3.3
Ven c 0 pwl(0 0 1m 0 1.01m 1.8 9m 1.8 9.01m 0)
R708 c en 10k
R709 en 0 100k
Xsd s en card 0 BP_SGM2590D rilim=4.7k
Csd card 0 {20.1+card}u
Icard card 0 pulse(0 .8 5m 20u 20u 3m 40m)
Vio cmd 0 pwl(0 3.3 6m 3.3 6.1m 1.8 18m 1.8 18.1m 0)
Rio cmd io 1
Cio io 0 9.5u
Rext io sig {ext/5 if ext else 1e12}
Bcl sig sense i=max(0,v(sig,sense)-.45)/20
Vsense sense card 0
.options method=gear
Cs sig 0 100p
.tran 1u 30m
.end
"""
        d=run(f'sd-{card}-{ext}',t)
        rows.append([card,ext,sample(d,'card',6.5),sample(d,'io',6.5),sample(d,'card',14),
                     edge(d,'card',.3,9,True)-9,sample(d,'i(vsense)',17.9)*1000])
    save('sd','extra_uF ext_per_line_ohm_or_0_DNP card6p5 io6p5 card14 off_to03_ms inject17p9_mA',rows)


def hdmi():
    rows=[]
    for vt in [.8,1.4,2]:
        for case in ('both','s0off','usboff','off'):
            vs=3.3 if case in ('both','usboff') else 0
            vu=5.1 if case in ('both','s0off') else 0
            t=f"""HDMI low-speed controls, external peer on before board
.include models/buckingham.lib
{SW}
Vs io 0 {vs}
Vu usb 0 {vu}
Vpeer peer 0 3.3
Vplug h 0 pwl(0 0 10u 0 10.01u 5 150u 5 150.01u 0)
R3409 h hin 1.2k
R3410 hin 0 47k
R3411 io hn 47k
R3412 io txh 47k
X4 hn hin 0 BP_2SK3018_SLK vt={vt}
X5 txh hn 0 BP_2SK3018_SLK vt={vt}
Ch txh 0 20p
R3408 io lv 27k
R3407 lv tx 100
X3 hd usb lv BP_2SK3018_SLK vt={vt}
Rpeer peer hd 27k
Cec hd 0 200p
Ctx tx 0 20p
Vtx send 0 pulse(0 1 30u 10n 10n 20u 500u)
Vrx receive 0 pulse(0 1 90u 10n 10n 20u 500u)
St tx 0 send 0 sw
Sr hd 0 receive 0 sw
* DDC one line, same network for SCL and SDA. External pull is a test fixture.
Xdd usb dd BP_B5819W_JD
R3402 io lo 20k
R3401 lo cpu 100
Ccpu cpu 0 20p
R3403 dd hi 1.8k
Xd hi io lo BP_2SK3018_SLK vt={vt}
Rmonitor peer hi 4.7k
Cl hi 0 100p
.tran 20n 200u 0 20n
.end
"""
            d=run(f'hdmi-{vt}-{case}',t)
            rows.append([case,vt,sample(d,'txh',.08),sample(d,'txh',.19),
                         (edge(d,'txh',2,.01)-.01)*1000,sample(d,'hd',.04),sample(d,'tx',.10),
                         sample(d,'tx',.08),sample(d,'cpu',.08),sample(d,'i(vs)',.08)*1e6,
                         sample(d,'i(vu)',.08)*1e6])
    save('hdmi','mode vt HPD_on HPD_off HPD2V_us remote_TXlow local_RXlow CEC_idle DDC_idle signed_io_uA signed_usb_uA',rows)


def expansion():
    rows=[]
    for v,rb,ext,c in product([1.8,3.3],[2200,4700],[0,4700,2200],[50,100,200]):
        t=f"""I2C same-voltage peripheral, high-Z or optional pull-up
{SW}
Vrail rail 0 {v}
Vext ext 0 {v}
Rint rail bus {rb}
Rext ext bus {ext if ext else 1e12}
Cbus bus 0 {c}p
Vpull ctl 0 PWL(0 1 1u 1 1.001u 0)
S bus 0 ctl 0 sw
.tran 2n 6u
.end
"""
        d=run(f'bus-{v}-{rb}-{ext}-{c}',t)
        tr=(edge(d,'bus',.7*v)-edge(d,'bus',.3*v))*1e6
        rows.append([v,rb,ext,c,tr,sample(d,'bus',.0005),-1000*sum(sample(d,i,.0005) for i in ('i(vrail)','i(vext)'))])
    save('i2c','V pull_ohm extra_or_0_DNP pF rise_ns low_V sink_mA',rows)


def wireless():
    rows=[]
    for duty in (.3,.5,.7):
        for stop in (0,1):
            t=f"""Wireless external LPO and wake controls. Synthetic host clock.
Vio io 0 1.8
Vclk src 0 pulse(0 1.8 1u 5n 5n {1e6*duty/32768-.005}u {1e6/32768}u)
Vrun run 0 pwl(0 1 160u 1 160.01u {1-stop})
Blpo drive 0 v=v(src)*v(run)
Rout drive pad 50
R3511 pad lpo 22
Cl lpo 0 5p
Rl lpo 0 100k
Vwl w 0 pwl(0 0 70u 0 70.01u 1.8 210u 1.8 210.01u 0)
Vbt b 0 pwl(0 0 105u 0 105.01u 1.8 240u 1.8 240.01u 0)
Rw w we 50
Rb b be 50
R3512 we 0 10k
R3513 be 0 10k
Cw we 0 20p
Cb be 0 20p
.tran 10n 270u 0 10n
.end
"""
            d=run(f'wl-{duty}-{stop}',t)
            a=edge(d,'lpo',.9)
            width=edge(d,'lpo',.9,0,True)-a
            period=edge(d,'lpo',.9,.01)-a
            rows.append([duty,stop,max(d['v(lpo)']),width/period,1e3/period,
                         max(d['v(lpo)'][d['time']>.00017]),sample(d,'we',.18),sample(d,'be',.18)])
    save('lpo','duty stop high_V measured_duty Hz peak_sleep WL_EN BT_EN',rows)


if __name__=='__main__':
    check(False,False)
    board=parts(SIM/'netlists/A0/53')
    for k,v in [('R3511','22R'),('R3512','10k'),('R3513','10k'),('R2706','4.7k'),('R2707','47k'),('C1909','100n')]:
        assert board[k][0]==v
    for fn in (nvme,ufs,sd,hdmi,expansion,wireless):
        fn()
        print(fn.__name__,'done')
