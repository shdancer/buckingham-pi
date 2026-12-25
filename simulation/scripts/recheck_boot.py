"""P0: physical RC, GPIO and reset stimuli. No SoC/OTP or oscillator macro."""
import os
os.environ['BP_RESULT']='recheck'
from core_util import *
from archive_a0 import check
from review_change import parts
from fixed53 import LIB
FIX=SIM/'results/rev53-fixed'
SW='.model sw sw(ron=10 roff=1e12 vt=.5 vh=.05)\n'

def boot():
    rows=[]
    for k,c in enumerate([160,200,240]):
        for ramp in (.3,5):
            t=f"""A0 power key, reset, TSADC and PMIC interrupt
{SW}
Vcca vcca 0 pwl(0 0 {ramp}m 5)
Vio io 0 pwl(0 0 3m 0 {3+ramp}m 1.8 80m 1.8 80.1m 0 81.1m 0 {81.1+ramp}m 1.8)
Rint vcca key 45k
C207 key 0 100n
R209 key button 100
Vpress press 0 pwl(0 0 10m 0 10.001m 1 10.101m 1 10.102m 0 10.202m 0 10.203m 1 35m 1 35.001m 0)
Sk button 0 press 0 sw
R207 io rst 10k
Rgpio io rst {[10,50,1e9][k]}k
Cr rst 0 {c}n
Vpermit reset 0 pwl(0 1 15m 1 15.001m 0 80m 0 80.001m 1 94m 1 94.001m 0)
Spmic rst 0 reset 0 sw
R201 rst ts .001
St ts 0 thermal 0 sw
Vthermal thermal 0 pulse(0 1 50m 1u 1u 2m 1)
Vman man 0 pulse(0 1 60m 1u 1u 1m 1)
R208 rst push 100
Sm push 0 man 0 sw
* U2.19 polarity is programmable. Compare strong drive, weak bias and floating release.
Virq irq 0 pulse(0 1 70m 1u 1u 1m 1)
"""
            for i,r in enumerate(['50','10k','50k','1e12']):
                t+=f'R{i} io int{i} {r}\nC{i} int{i} 0 30p\nSi{i} int{i} 0 irq 0 sw\n'
            d=run(f'powerkey-{c}-{ramp}',t+'.options method=gear\n.tran 2u 100m 0 2u\n.end\n')
            row=[c,ramp,edge(d,'key',1.5,35)-10.203,edge(d,'key',3.5,35)-35,
                 edge(d,'rst',1.26,15)-15,(edge(d,'rst',.54,50,True)-50)*1000,
                 (edge(d,'rst',.54,60,True)-60)*1000,edge(d,'rst',1.26,94)-94,
                 sample(d,'rst',81),*[sample(d,'int'+str(i),71.02) for i in range(4)]]
            assert row[2]>20 and row[8]<.05 and row[9]>1.7 and row[11]>1.7 and row[12]<.1
            rows.append(row)
    save('powerkey','reset_nF ramp_ms continuous_low_to30_ms key70_ms cold_rst_ms thermal_us switch_us restart_ms rst81_V INTdrive_V INT10k_V INT50k_V INTfloating_V',rows)


def lan():
    rows=[]
    base=(FIX/'keep-nom.cir').read_text()
    for td in [12,20,28]:
        for order in ['mr','io','s0','gpio']:
            # Controlled S0 rise then opening. PHY core residual bound after regulator stops.
            vio='59m 1.8 59.1m 0' if order=='io' else '61m 1.8 61.1m 0'
            vmr='59m 3 59.1m 0' if order=='mr' else '61m 3 61.1m 0'
            gpio='58m 0 58.01m 1 61m 1 61.01m 0' if order=='gpio' else '59m 0'
            edits={'Vsrc': 'src 0 pwl(0 0 4m 0 5m 3.316)',
                   'Ven':'en 0 pwl(0 1 60m 1 60.001m 0)',
                   'Vio':f'io 0 pwl(0 0 2m 0 3m 1.8 {vio})',
                   'Vmr':f'mr 0 pwl(0 0 3m 0 4m 3 {vmr})',
                   'Vgpio':f'gpio 0 pwl(0 1 7m 1 7.001m 0 {gpio})'}
            t=base
            for key,value in edits.items():
                t,n=re.subn('(?m)^'+key+' .*$',key+' '+value,t)
                assert n==1
            t=t.replace('BP_SUP53\n',f'BP_SUP53 td={td}m\n')
            # Same 5.2 uF per core. R is unknown; sweep equivalent residual loads.
            extra=SW+'Vcore core 0 pwl(0 0 5m 0 6m 1)\n'
            for i,r in enumerate((100,1000,10000,100000)):
                extra+=f'Sc{i} core n{i} en 0 sw\nCc{i} n{i} 0 5.2u\nRd{i} n{i} 0 {r}\n'
            t=t.replace('.save',extra+'.save v(n0) v(n1) v(n2) v(n3)').replace('130m','165m')
            d=run(f'phy-{order}-{td}',t)
            x=d['time']
            ix=(x>=.060)&(x<=.066)
            rises=[edge(d,n,2,7)-edge(d,'s',2.97) for n in ('rst','rst1')]
            row=[td,order,*rises,max(d['v(rst)'][ix]),max(d['v(rst1)'][ix]),
                 sample(d,'s',160),*[sample(d,f'n{i}',160) for i in range(4)]]
            assert np.isfinite(rises).all() and abs(rises[0]-rises[1])<.001
            assert min(rises)>10
            if order in ('mr','io','gpio'): assert max(row[4:6])<.05
            rows.append(row)
    save('phy','td_ms first rst0_after_valid_ms rst1_after_valid_ms rst0_peak_V rst1_peak_V s100_V core100R core1k core10k core100k',rows)


def straps():
    rows=[]
    for pull in [1500,1800]:
        for cap in [20,50,100]:
            for bias in ['1e12','47k','10k']:
                t=f"""Two PHYs symmetric passive RX/LED strap equivalents
{SW}
Vphy p 0 1.8
V33 v 0 3.3
Vctl m 0 pulse(1 0 1u 1n 1n 4u 10u)
Rmd p md {pull}
Cmd md 0 {cap}p
Smd md 0 m 0 sw
Rh p hi 4.7k
Rl lo 0 4.7k
Rhi hi hmac 22
Rlo lo lmac 22
Rweak hmac 0 {bias}
Rweak2 lmac p {bias}
Rled v ledhi 4.7k
Rled2 ledlo 0 4.7k
Iled ledhi 0 .5u
Iled2 0 ledlo .5u
.tran .5n 3u
.end
"""
                d=run(f'strap-{pull}-{cap}-{bias}',t)
                row=[pull,cap,bias,(edge(d,'md',1.2,.001)-.001)*1e6,
                     (1.8-sample(d,'md',.0005))*1e3/pull,*[sample(d,n,.002) for n in ('hi','lo','ledhi','ledlo')]]
                rows.append(row)
    save('strap','ohm pF opposing_ohm to1p2_ns low_mA HIGH_V LOW_V ledH_V ledL_V',rows)


def hub():
    rows=[]
    for delay in [2,5,20]:
        t=f"""CH334H control and strap pull networks, external active-low fault
{SW}
V33 s 0 pwl(0 0 1m 3.3 27m 3.3 27.1m 0)
Vcmd cmd 0 pwl(0 0 {1+delay}m 0 {1.001+delay}m 3.3 26m 3.3 26.001m 0)
R2306 ctl 0 10k
Rcmd cmd ctl 50
Boff off 0 v=(v(ctl)<1.5 ? 1 : 0)
Sbuf rst 0 off 0 sw
Rrst s rst 25k
Cr rst 0 20p
R2507 s self 10k
R2508 gang 0 4.7k
Ig s gang 10u
Is self 0 10u
R2510 s oc 10k
R4608 oc 0 100k
Vflt flt 0 pulse(0 1 24m .1u .1u 1m 1)
Sflt oc 0 flt 0 sw
Coc oc 0 30p
.tran 1u 28m
.end
"""
        d=run(f'hub-{delay}',t)
        rows.append([delay,edge(d,'rst',2)-1,*[sample(d,n,23) for n in ('self','gang','oc')],sample(d,'oc',24.5),sample(d,'rst',26.5)])
    save('hub','GPIO_ms release_after33_ms self_V gang_V OCidle_V OCfault_V RSTshutdown_V',rows)


if __name__=='__main__':
    check(False,False)
    b=parts(SIM/'netlists/A0/53')
    for k in ['R2921','R3121']:assert b[k][0]=='1.8kΩ'
    for j in [29,31]:
        assert [b[f'R{j}{i}'][0] for i in range(15,21)]==['4.7k']*6
    assert b['R209'][0]=='100R' and b['C207'][0]=='100n'
    for fn in (boot,lan,straps,hub):
        fn()
        print(fn.__name__,'done')
