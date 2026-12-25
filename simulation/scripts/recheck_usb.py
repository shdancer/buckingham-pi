"""Additional current direction, switch and reset regression on corrected 53-page decks."""
import os
os.environ['BP_RESULT']='recheck'
from core_util import *
from fixed53 import LIB,between
from archive_a0 import check
from review_change import parts

FIX=SIM/'results/rev53-fixed'
def deck(tag):
    return (FIX/f'tc-{tag}-20-100-3-1p-1.8.cir').read_text()

def test_logic():
    rows=[]
    for ck in [0,1.8]:
        text=f"""D flip-flop static retention, async clear, D changes and power loss
{LIB}
Vdd p 0 PWL(0 1.8 14 1.8 14.001 0 15 0 15.001 1.8)
Vd d 0 PWL(0 1.8 .01 1.8 .01001 0 10 0 10.001 1.8)
Vclr clr 0 PWL(0 0 .1m 0 .10001m 1.8 11 1.8 11.001 0 12 0 12.001 1.8)
Vck ck 0 PWL(0 0 1m 0 1.00001m 1.8 2m 1.8 2.00001m {ck}
+ 12.5 {ck} 12.501 0 13 0 13.001 1.8 16 1.8 16.001 0 16.5 0 16.501 1.8)
Xff ck d clr q p 0 BP_LVC74
.options method=gear reltol=.0001 trtol=15
.tran 100u 17 0 500u
.end
"""
        d=run('ff-'+str(ck),text)
        values=[sample(d,'q',ms) for ms in (.5,5,9000,11500,12400,13500,14500,15500,16900)]
        assert [v>.9 for v in values]==[False,True,True,False,False,True,False,False,True],values
        rows.append([ck]+values)
    save('ff','hold_ck initial capture at9s clear release new_edge off restored final_edge',rows)
    rows=[]
    for us in (100,500):
        t=change(deck('normal'),[('.tran 2u 116m 0 2u',f'.tran 20u 10 0 {us}u')])
        d=run(f'dwell-{us}',t)
        w=d['time']>.05
        assert d['v(gate)'][w].min()>1.2 and d['v(vbus)'][w].min()>4.75
        rows.append([us,min(d['v(gate)'][w]),min(d['v(vbus)'][w])])
    save('dwell','max_step_us min_gate_V min_VBUS_V',rows)
    for en in (0,1):
        t=(FIX/'power-5.1-0.02-0.cir').read_text()
        if not en:t=change(t,[('Ven en 0 PWL(0 0 11m 0 11.01m 1.8)','Ven en 0 0')])
        d=run(f'aen-{en}',t.replace('46m','33m'),True)
        vals=[sample(d,'o'+n,32) for n in '012']
        assert all(v>4.75 if en else abs(v)<.01 for v in vals),vals
        print('A EN',en,vals)
    rows=[]
    for tag in ['normal','pre','unplug','nochange','miss','mid','brown','direct','noalert','stale','reset']:
        d=readraw(FIX/f'tc-{tag}-20-100-3-1p-1.8.raw')['time']
        rows.append([tag,edge(d,'vbus',4,41)-41, *[sample(d,n,ms) for ms in (75,114)
                     for n in ('gate','vbus','i(vpeer)','i(vusb)')]])
    save('direction','case next4V_after41_ms gate75 bus75 intoPeer75_A USB75_A gate114 bus114 intoPeer114_A USB114_A',rows)


def coupling():
    # Common and branch current limits are quasi-static. No thermal model or prediction
    # of fault indication delay. Two policies for hard shorts, and an overload.
    rows=[]
    for mode,fold,limit in [('short',.4,4.028),('short',.6,4.028),('short',1,4.028),
                            ('shortReport',.6,4.028),('overload',.6,4.028),
                            ('overload',.6,3.609),('commonOV',.6,4.028),
                            ('localOV',.6,4.028),('reverse',.6,4.028)]:
        ov=mode=='commonOV'
        src='PWL(0 5.1 44m 5.1 44.001m 5.8 45m 5.8 45.001m 4.7 48m 4.7 48.001m 5.1)' if ov else '5.1'
        fault=mode.startswith('short') or mode=='overload'
        r=.05 if mode.startswith('short') else 3.3
        inject='PWL(0 0 44m 0 44.001m 1 48m 1 48.001m 0)' if fault else '0'
        t=deck('normal')
        # Derive AUX and power-good from the switch states, independent of Vreq.
        t=between(t,'Vusb usb 0','Vplug plug',f"""Vraw raw 0 {src}
R5303 raw ov53 34.8k
R5304 ov53 0 10k
Xover ov53 0 bad53 BP_HYST up=1.205 dn=1.095
Binput raw usb i=(v(bad53)>.5 ? 0 : min({limit},max(0,v(raw,usb)/.020)))
C5302 usb 0 23.5u
Rbulk usb bulk 20m
C5303 bulk 0 470u
Vena ena 0 PWL(0 0 2m 0 2.01m 1.8)
R2609 usb ov1 34.8k
R2610 ov1 0 10k
Va1 usb in1 0
Xa1 in1 ena ov1 a1 aux1 0 BP_TPS259470A dv=6.8n fold={fold}
Resr a1 ca .08
C2602 ca 0 220u
C2603 a1 0 100n
Verr err 0 {inject}
Sfault a1 f err 0 swf
.model swf sw(ron=.001 roff=1e12 vt=.5 vh=.01)
Rfault f 0 {r}
Vfull full 0 pwl(0 0 40m 0 40.1m 1)
Va23 demand 0 pwl(0 0 40m 0 40.1m 1.075 43m 1.075 43.1m 1.675)
Ba23 usb 0 i=v(demand)*min(1,max(0,v(usb)/4))
Bload a1 0 i=.9*v(full)*(1-v(err))*min(1,max(0,v(a1)/4))
Btype vbus 0 i=.9*v(full)*min(1,max(0,v(vbus)/4))
Bflt alarm 0 v=(v(err)*({int(mode=='shortReport')}+{int(mode=='overload')}*(i(Va1)>1.05 ? 1 : 0)))
Rfilt alarm filt 400k
Cfilt filt 0 1n
R2510 s0 oc1 10k
R4608 oc1 0 100k
Boc oc1 0 i=(v(filt)>.63212 ? v(oc1)/20 : 0)
Rpg bad53 pg53 14.3k
Cpg pg53 0 1n
""")
        t=change(t,[('Vaok aok 0 3.3','Baok aok 0 v=(v(oc1)<1.5 ? 0 : v(s3))'),
                    ('Vbad bad 0 0','Bbad bad 0 v=(v(pg53)>.63212 ? 1 : 0)'),
                    ('Rload vbus 0 10.4','Rload vbus 0 1meg'),
                    ('i(Vusb)','i(Vraw) i(Va1) v(a1) v(oc1) v(f) v(ca) v(bad)'),
                    ('.tran 2u 116m 0 2u','.tran 2u 55m 0 2u')])
        t=between(t,'Bdrive drv','Saux aux','Bdrive drv 0 v=1-v(ready)\n')
        if mode=='localOV':
            # Inject a local OV input event without bypassing the upstream cutoff.
            t=t.replace('R2606 usb ov','Vstim local 0 pwl(0 5.1 44m 5.1 44.001m 5.8 45m 5.8 45.001m 4.7 48m 4.7 48.001m 5.1)\nR2606 local ov')
        if mode=='reverse':
            t=t.replace('Vpeer peer 0 5','Vpeer peer 0 5.4').replace('Vplug plug 0 0','Vplug plug 0 PWL(0 0 44m 0 44.001m 1 45m 1 45.001m 0)')
        d=run(f'joint-{mode}-{fold}-{limit}',t)
        w=(d['time']>.044)&(d['time']<.048)
        row=[mode,fold,limit,-sample(d,'i(vraw)',43.8),d['v(usb)'][w].min(),sample(d,'a1',46),
             sample(d,'i(va1)',46),max(d['v(f)'][w])/r,max((d['v(ca)'][w]-d['v(a1)'][w])/.08),
             sample(d,'oc1',46),edge(d,'gate',1.2,44,True)-44,sample(d,'gate',50),
             sample(d,'vbus',50),-min(d['i(vpeer)'][w]),edge(d,'vbus',4,45)-45]
        print('joint',mode,np.round(row[1:],4),flush=True)
        assert row[4]>-.001 and min(d["v(a1)"])>-.001,row
        assert 3.46<row[3]<3.49 and sample(d,'gate',43)>1.2
        if mode.startswith('short'):assert row[5]<.1 and row[7]>1
        if mode in ('shortReport','overload','commonOV','localOV'):assert row[11]<.1
        rows.append(row)
    save('joint','case fold limit_A before_A minUSB_V A1_V A1_source_A peak_fault_A peak_bulk_A OC1_V gate_off_ms gate50_V VBUS50_V peak_peer_supply_A next4V_ms',rows)

if __name__=='__main__':
    check(False,False)
    b=parts(SIM/'netlists/A0/53')
    assert b['U2601'][1]['1']=='A_PWR_EN' and b['U2604'][1]['1']=='C_GATE'
    assert [b[k][0].split()[0] for k in ['C2611','C2612','C2602']]==['1n','6.8n','220uF']
    test_logic()
    coupling()
