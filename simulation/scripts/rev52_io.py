from rev52 import *
def wireless():
    rows=[]
    for case,r,c,td,g in [('typ',.3,1,1.25,1),('off3',.3,1,1.25,3),('off5',.3,1,1.25,5),('fast',.1,.8,.75,1),('slow',1,1.2,1.75,1),('skew',1,.8,.75,1),('long',1.5,.8,.75,1)]:
        base='typ' if case.startswith('off') else {'fast':'quick'}.get(case,case)
        txt=(old/('sw-'+base+'.cir')).read_text()
        p4=f' 15.1m 0 {15.1+g}m 0 {15.1+g+r}m 3.3)'
        txt=change(txt,[(' 15.1m 0)',p4),('R3707 p1 es 10k','R3707 p1 es 47k'),('R3708 es 0 100k','R3708 es 0 200k'),(f'ew 0 {100*c}n',f'ew 0 {10*c}n')])
        us=.405*(1+34.8/11);uw=.405*(1+56/8.66)
        ts=2+r*us*1.015/1.8+td;tw=4+r*uw*1.015/3.3+td
        to=15+.1*(1-uw/3.3)+.02
        ta=15.1+g+r*uw*1.015/3.3+td
        txt=txt.replace('.save',f"""Vw cw 0 PWL(0 1 {tw}m 1 {tw+.0002}m 0 {to}m 0 {to+.0002}m 1 {ta}m 1 {ta+.0002}m 0)
Vs cs 0 PWL(0 1 {ts}m 1 {ts+.0002}m 0)
S5101 iw 0 cw 0 inhibit
S5102 is1 0 cs 0 inhibit
R5103 ew iw 1k
R5107 es is1 1k
.model inhibit sw(ron=100 roff=1e12 vt=.5 vh=.05)
.save""")
        txt='\n'.join(line for line in txt.splitlines() if not re.match(r'^(X19|Rq19|Ct19|Co19|Iq |Ic )',line))+'\n'
        txt=txt.replace('v(q) v(cc) ','').replace(' 1m\nCt',' 2m\nCt')
        d=run('wl-'+case,txt,True)
        row=[case,r,c,td,g,edge(d,'w',.18)-edge(d,'b4',2.97),edge(d,'w',.18,15,True)-15,sample(d,'w',15.099+g),edge(d,'w',.18,15.1+g)-(15.1+g+r*.9),edge(d,'s',.18)-edge(d,'b8',1.62),edge(d,'s',1.62),edge(d,'s',.3,14,True)-14]
        print(row,flush=True);rows.append(row)
        save('wl','case ramp_ms RCscale CTdelay_ms gap_ms VB90_to_W10_ms Woff_ms Wpre_V restart_delay_ms B890_to_S10_ms S90_ms Soff_ms',rows)
def lan():
    rows=[]
    for tag,dly,tr,tf,vt,early,res in [('typ',1.25,2.15,1,.75,1,100),('fast',.75,1.19,.1,1,1,22),('late',1.75,2.85,1,.5,1,1e3),('abrupt',1.25,2.15,.1,.75,0,22),('lost',1.25,2.15,.1,1,0,100),('retain',1.25,2.15,1,1,1,1e6)]:
        # S0 stable before test reset release. Assert LAN shutdown via S0 1V8 removal.
        t=60+early
        release=2+dly
        trip=60+.02
        txt=f"""IO 3V3 active discharge and LAN reset switches
.include models/custom/control.lib
.include models/custom/interfaces.lib
Vio src 0 PWL(0 0 1m 0 2m 3.316 {t}m 3.316 {t+tf}m 0)
Vst connect 0 PWL(0 1 {t}m 1 {t+.0001}m 0)
Sin src io connect 0 contact
.model contact sw(ron=.001 roff=1e12 vt=.5 vh=.05)
Rin io 0 {res}
Cin io 0 46u
Vp4 pull 0 PWL(0 0 2m 0 2.1m 3 60m 3 60.1m 0)
R3705 pull en 10k
R3706 en 0 100k
Vpg m 0 PWL(0 1 {release}m 1 {release+.001}m 0 {trip}m 0 {trip+.001}m 1)
S4901 en 0 m 0 sup
.model sup sw(ron=100 roff=1e10 vt=.5 vh=.02)
X3702 io io en rail 0 BP_TPS22975 tr1090={tr}m td10=1.12m ron=25m
Cout rail 0 41.2u
Roc rail 0 22.313k
Rssd rail 0 110k
R4903 rail g 4.7k
Cgate g 0 61p
Sgate g 0 en 0 nm
Sbleed n 0 g 0 nm
R4904 rail n 47
R4905 rail n 47
.model nm sw(ron=.7 roff=1e10 vt={vt} vh=.02)
Bbody rail io i=max(0,v(rail,io)-.5)/.2
Brev rev 0 v=max(0,v(rail,io)-.5)/.2
R2923 rail rst 4.7k
C2902 rst 0 100n
Vgpio ctl 0 PWL(0 1 34m 1 34.001m 0 59m 0 59.001m 1 60m 1 60.001m 0)
Sgpio rst 0 ctl 0 contact
Vrst fault 0 PWL(0 1 29m 1 29.001m 0 60.02m 0 60.021m 1)
Bclamp lan 0 v=(v(fault)>.5 ? (.5*v(rail)*(1+tanh((v(rail)-{1.65 if tag=='lost' else 1.0})/.03))) : 0)
R5204 rst cl 22
S5201 cl 0 lan 0 nm
.save v(rail) v(en) v(io) v(rst) v(g) v(rev)
.options method=gear itl4=200
.tran 4u 170m
.end
"""
        d=run('lan-'+tag,txt)
        ix=d['time']>=.060
        row=[tag,edge(d,'rail',.3316),edge(d,'rail',2.9844)-edge(d,'rail',.3316),edge(d,'rail',.3,60,True)-60,sample(d,'rail',70),sample(d,'rail',160),max(d['v(rev)'][ix]),max(d['v(rst)'][ix]),max(0,max((d['v(rail)']-d['v(io)'])[ix]))]
        rows.append(row)
        save('lan','case rail10_ms rise_ms fall03_ms residue10_V residue100_V reverse_A reset_max_V delta_V',rows)
if __name__=='__main__':wireless();lan()
