"""Verified 53-page local export. Compare with 52-page circuits, do not replace them."""
import os
legacy = os.environ.get('BP_REPLAY_53') == '1'
os.environ['BP_RESULT']='rev53' if legacy else 'rev53-fixed'
from core_util import *
import hashlib,itertools
from review_change import parts
base=SIM/'results/rev52'
for name,h in [('source.json','d0bdd1bc07b2a39a1b9a0fdc83544212a2a4c53b45ffcc47b67c43649b2d8b68'),('bom.csv','a271a29aa286a55a43d9feb2324ba01fcda7246aed83f602153211362aac59ff')]:
    assert hashlib.sha256((SIM/'results/rev53'/name).read_bytes()).hexdigest()==h
p=parts(SIM/'results/rev53')
assert p['U5301'][0]=='TPS259480LYWPR' and p['U2601'][0]==p['U2604'][0]=='TPS259470ARPWR'
assert p['U5302'][1]==dict(zip('12345','C_MR_OK GND C_AUX_REF C_AUX_RC VCC_3V3_S3'.split()))
assert p['D5302'][1]=={'1':'C_AUX_RC','2':'C_AUX'} and p['D5201'][1]=={'1':'LAN_KEEP','2':'LAN_CHG'}
assert p['R4906'][0]=='270Ω'
def setv(deck,source,signal):
    pat='(?m)^V'+source+' '+source+' 0 .*$'
    assert re.search(pat,deck)
    return re.sub(pat,'V'+source+' '+source+' 0 '+signal,deck)

def tc(tag,delay=20,cap=100,auxdelay=3,isat='1p',vdd=1.8):
    src=tag if tag in ('normal','reverse','pre','Ra','Vconn','stale','unplug','reset','Cflt','brown','nochange') else 'normal'
    txt=(base/f'tc-{src}-20.cir').read_text()
    # Keep legacy logic, replace path equation, load only with a sink in non-peer cases.
    txt=txt.replace('-v(out,g)-0.017)/0.045','-v(out,g))/0.045')
    if src not in ['pre','nochange','unplug']:
        txt=txt.replace('Rload vbus 0 1meg','Rload vbus 0 10.4')
    if tag in ('mid','miss','early','direct','both'):
        t=34 if tag=='early' else 40
        end='5.1' if tag=='direct' else '4.7 44m 4.7 44.0001m 5.1'
        txt=setv(txt,'usb',f'PWL(0 5.1 {t}m 5.1 {t+.0001}m 5.8 {t+1}m 5.8 {t+1.0001}m {end})')
    if tag in ('normaloff','retry','retry2'):
        t={'normaloff':90,'retry':45,'retry2':70}[tag]
        txt=setv(txt,'req',f'PWL(0 0 32m 0 32.0001m 1.8 40m 1.8 40.0001m 0 {t}m 0 {t+.0001}m 1.8)')
    if tag in ('mid','direct','both','pg','miss','early','aoc','nofirst','flt53','SHORT','briefPG'):
        txt=setv(txt,'req','PWL(0 0 32m 0 32.0001m 1.8 100m 1.8 100.0001m 0 108m 0 108.0001m 1.8)')
    def pulse(t,dt):
        return f'PWL(0 0 {t}m 0 {t+.0001}m 1 {t+dt}m 1 {t+dt+.0001}m 0)'
    aux='PWL(0 1 70m 1 70.0001m 0)' if tag=='nofirst' else '0'
    if tag in ('mid','both','direct','early','auxshort'):
        aux=pulse(34.002 if tag=='early' else 40.002,.005 if tag=='auxshort' else 1)
    if tag=='direct':aux='PWL(0 0 40.002m 0 40.0021m 1)'
    bad=pulse(40.0143,1) if tag in ('both','pg','flt53') else '0'
    if tag=='briefPG':bad=pulse(40.0143,.005)
    if tag=='early':bad=pulse(34.0143,1)
    # AUXOFF open-drain asserted low during ramp, low on actual gate off.
    # Start delay via an RC reaching 1-exp(-1), reset quickly on gate low.
    add=f"""Vbad bad 0 {bad}
Vauxloss auxloss 0 {aux}
Vaok aok 0 {'PWL(0 3.3 40m 3.3 40.0001m 0 41m 0 41.0001m 3.3)' if tag=='aoc' else '3.3'}
R5311 aok mr 10k
Rmr s3 mr 90k
Spg mr 0 bad 0 sw1
R5306 s3 aux 4.7k
R5307 aux ref53 10k
R5308 s3 ref53 22k
R5309 mr ref53 200k
R5310 latch arc 200k
C5305 arc 0 {cap}n
D5302 aux arc bas
.model bas D(is={isat} n=1.45 rs=1 cjo=2p)
X5302 ref53 arc mr s3 0 BP_TLV9021
Bstart start 0 v=(v(gate)>1.2 ? 1 : 0)
Rage start age {auxdelay}k
Cage age 0 1u
Bnot no 0 v=1-v(start)
Soff age 0 no 0 sw1
Bdrive drv 0 v=(min(v(age),v(start))<.63212 ? 1 : v(auxloss))
Saux aux 0 drv 0 sw1
Bmr trip 0 v=(v(mr)<1.65 ? 1 : 0)
Vone un 0 1
Rtim un hold {delay}k
Ctim hold 0 1u ic=0
Shold hold 0 trip 0 pull
.model pull sw(ron=.15 roff=1e12 vt=.5 vh=.01)
Bstop stop 0 v=(v(hold)<.63212 ? 1 : 0)
Sstop rail 0 stop 0 sw1
"""
    txt=setv(txt,'vdd',str(vdd)).replace('.save v(gate)',add+'.save v(aux) v(arc) v(ref53) v(mr) v(hold) v(latch) v(gate)')
    txt=txt.replace('.tran 3u 116m 0 3u','.tran 2u 116m 0 2u')
    name=f'tc-{tag}-{delay}-{cap}-{auxdelay}-{isat}-{vdd}'
    if not legacy:
        from fixed53 import update_tc
        txt=update_tc(txt,tag,delay)
        name=name.replace('tc-SHORT-', 'tc-noalert-')
        if tag=='SHORT': tag='noalert'
    d=run(name,txt)
    def fall(n,l):return edge(d,n,l,33,True)
    row=[tag,delay,cap,auxdelay,isat,vdd,edge(d,'gate',1.2),edge(d,'aux',2),fall('mr',.99),fall('gate',1.2),edge(d,'rail',2,40.01),* [sample(d,n,t) for t in (39,50,95,114) for n in ('gate','vbus')],sample(d,'arc',39),sample(d,'mr',40.5)]
    print(tag,*np.round(row[6:],3),flush=True)
    return row

def types():
    rows=[]
    for c in [(t,) for t in 'normal reverse pre Ra Vconn mid both pg aoc SHORT nofirst early direct miss auxshort briefPG normaloff retry retry2 brown reset Cflt unplug stale nochange'.split()]+[('nofirst',12,80,3,'10p',1.836),('nofirst',28,120,3,'.1p',1.764),('mid',28,120,4,'.1p',1.764),('normaloff',28,120,4,'10p',1.764)]:
        rows.append(tc(*c))
        save('tc','case reset_ms cap_nF aux_delay_ms Is vdd gate_on_ms aux_high_ms MRlow_ms gate_off_ms railagain_ms gate39 bus39 gate50 bus50 gate95 bus95 gate114 bus114 rc39 mr40p5',rows)
if __name__=='__main__':types()
