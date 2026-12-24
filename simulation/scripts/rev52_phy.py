from rev52 import *
def hold(tag,vin,r,cap,fall,delay,trip,loads,disp,ti=False):
    # Determine LM66100 turn-off from zero crossing plus reverse threshold and time independently.
    # Force reverse interval at the near-no-load crossing as a conservative sensitivity.
    t=21
    txt=(VAL/('compat/tps7a91.cir' if ti else 'analog-rails.cir')).read_text()
    sub=txt[txt.index('XU4201'):txt.index('* Stress')]
    sub=change(sub,[('Vp1 en85 0 PWL(0 0 3m 0 3.1m 1.8 20m 1.8 20.1m 0)','Vp1 p1 0 PWL(0 0 3m 0 3.1m 1.8 26m 1.8 26.1m 0)'),('18m 3 18.1m 0','25m 3 25.1m 0'),('pre 0 22u',f'pre 0 {cap}u')])
    lib='models/compat/TPS7A91_ps.lib' if ti else 'models/buckingham.lib'
    # Fast withdrawal with no early warning, or MR asserted before upstream removal.
    oc=t+fall*.035/vin+delay*.001
    off=t+fall*(1-1.9926/vin)+trip*.001 if trip>=0 else t+trip*.001
    txt=f"""52 PHY isolation and discharge, forced upstream disturbance
.include {lib}
{ sub }
Vraw raw 0 PWL(0 0 1m {vin} {t}m {vin} {t+fall}m 0)
Vdiode raw sw 0
Vcut cut 0 PWL(0 1 {oc}m 1 {oc+.00001}m 0)
S5001 sw pre cut 0 iso
.model iso sw(ron={r} roff=1e9 vt=.5 vh=.02)
C5002 pre 0 .1u
Ictrl pre 0 10u
R5001 p1 en85 10k
Vctrl mon 0 PWL(0 1 2.1m 1 2.101m 0 {off}m 0 {off+.001}m 1)
S5002 en85 0 mon 0 inhib
.model inhib sw(ron=100 roff=1e10 vt=.5 vh=.05)
R5004 pre g85 10k
R5006 pre g18 10k
Cgate1 g85 0 121p
Cgate2 g18 0 61p
S5001q g85 0 en85 0 nm
S5003q g18 0 en18 0 nm
S5005 en18 0 g85 0 nm
.model nm sw(ron=.7 roff=1e10 vt={disp} vh=.02)
R5005 out85 bleed85 10
R5007 out18 bleed18 10
S5002q bleed85 0 g85 0 nm
S5004q bleed18 0 g18 0 nm
* Stress sinks disappear at upstream fault. No negative current forced into a dead output.
Vdraw load 0 PWL(0 0 12m 0 12.1m 1 {min(21,off)-.001}m 1 {min(21,off)}m 0)
B85 out85 0 i={loads*.2}*v(load)*min(1,max(0,v(out85)/.4))
B18 out18 0 i={loads*.52}*v(load)*min(1,max(0,v(out18)/.9))
.save v(pre) v(raw) v(en85) v(en18) v(g85) v(g18) v(out85) v(out18) i(Vdiode)
.options method=gear itl4=200 reltol=.003 abstol=1n vntol=5u rshunt=1e12
.tran 1u 28m 0 1u
.end
"""
    d=run('iso-'+tag,txt,ti)
    ix=d['time']>.019
    row=[tag,vin,r,cap,fall,delay,trip,loads,disp,edge(d,'out85',.8),edge(d,'out18',1.71),sample(d,'pre',15),sample(d,'out18',15),*[max((d['v('+n+')']-d['v(pre)'])[ix]) for n in ('out85','out18')],-min(d['i(vdiode)'][ix]),*[edge(d,n,.3,19,True)-21 for n in ('out85','out18')],sample(d,'pre',22)]
    print(tag,np.round(row[9:],5),flush=True)
    return row
if __name__=='__main__':
    rows=[]
    for tag,r,c,fall,delay,trip,load,vt in [('nom',.141,22,.1,2,20,0,.75),('bias',.21,14,.1,2,20,1,1),('early',.21,14,.1,2,-100,1,1),('late',.21,11,.1,5,50,1,1),('hard',.141,14,.01,2,20,1,1),('slow',.141,14,1,2,20,1,1),('gradual',.21,14,5,2,20,1,1)]:
        for ti in (False,True):
            rows.append(hold(tag+('-ti' if ti else ''),2.29 if load else 2.34,r,c,fall,delay,trip,load,vt,ti))
            save('iso','case VIN R_ohm each_uF fall_ms reverse_us assert_us stress vt_V ready85_ms ready18_ms INload_V out18load_V max85_V max18_V rev_peak_A t85below03_ms t18below03_ms IN22_V',rows)
