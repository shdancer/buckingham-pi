"""Q3403, pull networks, supervisor and an external 3.3 V/27k CEC peer."""
from itertools import product
import os
os.environ.setdefault('BP_RESULT','io53')
from core_util import run, save, edge, sample, np

def circuit(s,usb,vt=1.4,vf=1.5,pd=0,corner=0,old=False,leak=0,clamp=False,
            peer='0',tx='0',bias='',peer_r='27k',delay=None):
    e=corner
    td=delay or (300+120*e)
    vit=.405*(1+.02*e)
    hyst=.015*(1+e)
    gate='Rlegacy usb gate .01' if old else f"""
R4907 s sns {75000*(1+.001*e)}
R4908 sns 0 {12000*(1-.001*e)}
Csns sns 0 5p
Isns sns 0 {25*e}n
C4903 usb 0 100n
* R4909 100k to USB_5V represented by td.
X4902 sns usb usb gate 0 BP_SUP53 td={td}m vit={vit} hyst={hyst}
R4910 usb gate {10000*(1+.01*e)}
R4911 gate 0 {200000*(1-.01*e)}
Bgl gate 0 i={.4*e}u*tanh(v(gate)/.1)
"""
    # Leak resistor is a sensitivity ONLY, not an IDSS temperature model.
    return f"""CEC gate and body, distinct local and external pullups
.include models/buckingham.lib
.include models/custom/protection53.lib
Vs s 0 {s}
Vusb usb 0 {usb}
{gate}
X3403 hd gate lv BP_2SK3018_SLK vt={vt} vf={vf}
Rleak hd lv {3.3e6 if leak else 1e13}
Resd hd 0 {66e6 if leak else 1e13}
R3408 s lv 27k
R3407 lv tx 100
Cpad tx 0 20p
Cline hd 0 200.3p
Vpeer peer 0 3.3
Rpeer peer hd {peer_r}
Vrx rx 0 {peer}
Vtx cmd 0 {tx}
Srx hd return rx 0 drive
Vreturn return 0 0
Stx tx 0 cmd 0 drive
.model drive sw(ron=20 roff=1e12 vt=.5 vh=.05)
{bias or f'Rpd tx 0 {pd*1000 or 1e12}'}
Bcl tx inj i={ 'max(0,v(tx,inj)-.45)/20' if clamp else '0' }
Vinj inj s 0
.options method=gear reltol=.0002
.save v(gate) v(hd) v(tx) v(s) v(usb) v(lv) i(vpeer) i(vreturn) i(vinj)
"""

def solve(tag,t,step,stop):
    return run(tag,t+f'.tran {step} {stop} 0 {step}\n.end\n')

def static():
    rows=[]
    for mode,vt,vf,pd in product(['on','old','s0off','off','usboff','wait','alone'],[.8,1.4,2],[.9,1.5],[0,10,47,100]):
        if mode not in ('on','alone') and pd: continue
        if mode=='alone' and (vf!=1.5 or vt!=1.4):continue
        for leak in ([0,1] if mode in ('off','s0off','usboff') else [0]):
            s=3.3 if mode in ('on','usboff','wait','alone') else 0
            u=0 if mode in ('usboff','off') else 5.1
            if mode=='wait': s='pwl(0 0 2u 3.3)'
            t=circuit(s,u,vt,vf,pd,old=mode=='old',leak=leak,
                      peer='pulse(0 1 80u 20n 20n 70u 500u)',
                      tx='pulse(0 1 230u 20n 20n 70u 500u)',
                      peer_r='1e12' if mode=='alone' else '27k')
            d=solve(f'cec-{mode}-{vt}-{vf}-{pd}-{leak}',t,'.1u','380u')
            tx=sample(d,'tx',.075)
            if mode=='on' and not pd: assert tx>3.25 and sample(d,'tx',.14)<.1 and sample(d,'hd',.29)<.1
            if mode=='s0off' and not leak: assert abs(tx)<.001
            rows.append([mode,vt,vf,pd,leak,sample(d,'gate',.075),tx,sample(d,'hd',.075),
                         -1e6*sample(d,'i(vpeer)',.075),sample(d,'tx',.14),
                         1e6*sample(d,'i(vreturn)',.14),sample(d,'hd',.29),
                         sample(d,'tx',.375),sample(d,'hd',.375)])
    save('cec','state vt_V vf_V PD_k_or_off leak gate_V TXidle_V HDidle_V peer_idle_uA TXrxLow_V peer_sink_uA HDtxLow_V TXend_V HDend_V',rows)

def sequencing():
    rows=[]
    for e,sfirst,soff in product([-1,0,1],[True,False],[True,False]):
        v=5.1 if not e else (4.75 if e>0 else 5.25)
        def rail(start,stop,volts):
            return f'pwl(0 0 {start}m 0 {start+1}m {volts} {stop}m {volts} {stop+1}m 0)'
        s=rail(1 if sfirst else 10,460 if soff else 470,3.3)
        u=rail(10 if sfirst else 1,470 if soff else 460,v)
        d=solve(f'seq-{e}-{int(sfirst)}-{int(soff)}',circuit(s,u,corner=e),'5u','480m')
        rt=75000*(1+.001*e)
        gain=1+rt/(12000*(1-.001*e))
        fall=.405*(1+.02*e)*gain+25e-9*e*rt
        rise=fall+.405*(1+.02*e)*gain*.015*(1+e)
        start=edge(d,'usb',1.7) if sfirst else edge(d,'s',rise)
        td=edge(d,'gate',2)-start
        if abs(td-300-120*e)>.15: raise ValueError((e,sfirst,soff,td))
        rows.append([e,'s' if sfirst else 'usb','s' if soff else 'usb',v,
            fall,rise,td,sample(d,'gate',8),sample(d,'gate',450),
            edge(d,'gate',.8,460,True)-460,sample(d,'tx',466),sample(d,'hd',466),
            sample(d,'tx',477)])
    save('sequence','corner first_up first_down USB_V fall_V rise_V delay_ms gate8_V gate450_V off0p8_ms TX466_V HD466_V TX477_V',rows)

def transients():
    rows=[]
    for duration,width in [(1,0),(10,0),(100,0),(1000,0),(1,5),(1,50)]:
        for clamp,vt in product([False,True],[.8,1.4,2]):
            s=f'pwl(0 3.3 20u 3.3 {20+duration}u 0'
            if width:s+=f' {21+width}u 0 {22+width}u 3.3'
            d=solve(f'loss-{duration}-{width}-{vt}-{int(clamp)}',circuit(s+')',5.1,vt=vt,clamp=clamp),
                    '.02u' if duration<=100 else '.1u',f'{duration+150}u')
            diff=d['v(tx)']-d['v(s)']
            inj=d['i(vinj)']
            q=np.sum((inj[1:]+inj[:-1])*.5*np.diff(d['time']))
            off=edge(d,'gate',.8,.020,True)*1000-20
            rows.append([duration,width,vt,int(clamp),off if np.isfinite(off) else 'held',
                         max(diff),sum(np.diff(d['time'])[diff[:-1]>.3])*1e6,
                         max(inj)*1e6,q*1e9,d['v(gate)'][-1],d['v(tx)'][-1]])
    save('loss','ramp_us return_after_us_or_never vt_V clamp gate0p8_us TX_over_S0_V above0p3_us peak_uA nC gate_end_V TX_end_V',rows)

def loaded():
    rows=[]
    # Measured currents are unavailable. Resistive load becomes smaller as S0 falls.
    for current,corner,clamp,vt in product([0,.1,.25,.5,1,2],[-1,0],[False,True],[.8,1.4,2]):
        t=circuit(3.3,5.1,vt=vt,corner=corner,clamp=clamp)
        t=t.replace('Vs s 0 3.3',f"""Vs supply 0 3.3
Vhold hold 0 PWL(0 1 20u 1 20.01u 0)
Smain supply s hold 0 power
Sgate g 0 hold 0 power
.model power sw(ron=.001 roff=1e12 vt=.5 vh=.01)
Cbulk s 0 41.2u
R3714 s io 0.1
Cio io 0 100n
Rload s 0 {3.3/current if current else 1e12}
R4906 s 0 270
R4903 s g 4.7k
Cgate g 0 61p
M4902 d g 0 0 bleed W=10u L=10u
.model bleed nmos(level=1 kp=2 vto=.98 rd=.08 rs=.02)
R4904 s d 47
R4905 s d 47""").replace('Vinj inj s','Vinj inj io').replace('.save v(gate)', '.save v(io) v(gate)')
        d=solve(f'load-{current}-{corner}-{vt}-{int(clamp)}',t,'.05u','400u')
        diff=d['v(tx)']-d['v(io)']
        inj=d['i(vinj)']
        q=np.sum((inj[1:]+inj[:-1])*.5*np.diff(d['time']))
        off=edge(d,'gate',.8,.02,True)
        assert np.isfinite(off)
        rows.append([current,corner,vt,int(clamp),off*1000-20,sample(d,'io',off),
                     max(diff),sum(np.diff(d['time'])[diff[:-1]>.3])*1e6,max(inj)*1e6,q*1e9])
    save('loaded','initial_A corner vt_V clamp gate0p8_us IO_at_off_V TX_over_IO_V above0p3_us peak_uA nC',rows)

def restart():
    rows=[]
    for s0,usb in [('3.3','5.1'),('pwl(0 0 1m 3.3)','pwl(0 0 1m 5.1)'),
                   ('pwl(0 3.3 1m 3.3 2m 0 5m 0 6m 3.3)','5.1'),
                   ('3.3','pwl(0 5.1 1m 5.1 2m 0 5m 0 6m 5.1)')]:
        for clear in [20,200]:
            name=('warm' if s0=='3.3' and usb=='5.1' else 'cold' if s0.startswith('pwl(0 0') else 'usb' if s0=='3.3' else 's')
            bias=f"""Vpd pd 0 pwl(0 0 .1m 0 .101m 1 {clear}m 1 {clear+.001}m 0)
Spd tx 0 pd 0 bias
.model bias sw(ron=10k roff=1e12 vt=.5 vh=.05)"""
            d=solve(f'restart-{name}-{clear}',circuit(s0,usb,bias=bias,delay=180),'5u','220m')
            gate=edge(d,'gate',2)
            rows.append([name,clear,gate if np.isfinite(gate) else 'held',
                         sample(d,'hd',.9),sample(d,'hd',15),sample(d,'tx',195),
                         sample(d,'hd',195),sample(d,'hd',210)])
            assert sample(d,'hd',210)>3.25
    save('restart','case clear_ms gate2_ms HD0p9_V HD15_V TX195_V HD195_V HD210_V',rows)
