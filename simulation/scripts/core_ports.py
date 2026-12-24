from core_util import *
def usb_text(k=1,r=.08,t=1,volts=5.1):
    txt=f"""Three A outputs + HDMI, TI generic model test
.include models/compat/TPS2553_ps.lib
Vsource v 0 PWL(0 0 .3m {volts})
Rbus v bus .001
Ven en 0 PWL(0 0 1m 0 1.01m 3)
Vlogic vlogic 0 3.3
"""
    for i,(rilim,cap,load) in enumerate([(24.9,220,.9),(40.2,220,.5),(40.2,220,.5),(200,1,.055)]):
        en='en' if i<3 else 'bus'
        txt+=f"""Xu{i} bus 0 {en} 0 oc{i} il{i} o{i} TPS2553_TRANS
Rl{i} il{i} 0 {rilim}k
Rf{i} vlogic oc{i} 10k
Rc{i} o{i} c{i} {r}
Cc{i} c{i} 0 {cap*k}u
Cb{i} o{i} 0 100n
Rb{i} o{i} 0 1meg
Ii{i} o{i} 0 PULSE(0 {load} 7m 20u 20u 2m 20m)
"""
    txt+=f""".options method=gear itl4=150 reltol=.002
.save v(bus) i(Vsource) v(o0) v(o1) v(o2) v(o3) v(oc0) v(oc1) v(oc3)
.tran {t}u 11m
.end
"""
    return txt

def usb(tag,k=1,r=.08,t=1,volts=5.1):
    d=run('ports-'+tag,usb_text(k,r,t,volts),True,80)
    row=[tag,k,r,volts,-min(d['i(vsource)'][d['time']<.006]),*[edge(d,'o'+str(i),volts*.9) for i in range(4)],*[sample(d,'o'+str(i),8) for i in range(4)]]
    assert np.isfinite(row[4:]).all() and min(row[9:])>volts-.2 and sample(d,"o0",.9)<.05
    print(row,flush=True)
    return row
def logic():
    d=run('level','''NVMe logic level shifters with artificial commands
.include models/compat/SN74LVC1T45_ps.lib
Va va 0 1.8
Vb vb 0 3.3
Vreset cmd 0 pulse(0 1.8 1u 2n 2n 2u 8u)
Rdrive cmd rst 50
R2705 rst 0 10k
R2706 perst 0 4.7k
XU2701 va 0 rst vb va perst SN74LVC1T45
Cperst perst 0 20p
Vreq ctl 0 pulse(0 1 1.4u 2n 2n 1u 8u)
Sreq req 0 ctl 0 ss
.model ss sw(ron=10 roff=1g vt=.5 vh=.1)
R2707 va ar 47k
R2708 vb req 10k
Creq req 0 20p
Car ar 0 20p
XU2702 va 0 ar vb 0 req SN74LVC1T45
.save v(ar) v(perst) v(req) v(rst)
.tran 0.5n 5u
.end
''',True)
    rows=[[t,*[sample(d,n,t/1000) for n in ('rst','perst','req','ar')]] for t in [.5,1.3,2,3,4.5]]
    print(rows,flush=True)
    save('level','t_us Areset_V Bperst_V Breq_V Areq_V',rows)
if __name__=='__main__':
    for op in [logic,lambda:save('ports','case Cscale ESR_ohm Vin_V peak_A A1_ms A2_ms A3_ms HDMI_ms A1_V A2_V A3_V HDMI_V',[usb('typ'),usb('min',.8,.2,1,4.978),usb('max',1.2,.03,1,5.223)])]:
        op()
