"""PMIC enable, dual pre-regulation, PHY LDO order, and loss of IN."""
from core_util import *
a=(VAL/'analog-rails.cir').read_text()
rails=(VAL/'rails.cir').read_text()
def startup(tag,ss,slot,tr,nr,current,en,pg,v4,cr,load,pu=1e10,fast18=False):
    ext=a[a.index('R801'):a.index('* Combined')].replace('BP_TMI3112H',f'BP_TMI3112H tss={ss}m')
    ext+=f"""R807 ext 0 100k
R804 ext enb 10k
XU802 sys enb fn vn 0 BP_TMI3112H tss={ss}m
R805 vn fn 100k
R806 fn 0 110k
C806 vn fn 100p
Cn vn 0 24.1u
Vext ext 0 PWL(0 0 1m 0 1.001m 5)
C1 p1 0 5.8u
C2 p2 0 4.8u
C3 p3 0 4.7u
C4 p4 0 4.7u
Cn4 n4 0 5.7u
C8 b8 0 75.8u
C9 b9 0 89u
C6 b6 0 145.5u
Rint b8 reset {pu}
Vcmd cmd 0 pulse(0 1 11m 100u 100u 6m 30m)
Xpldo pre cmd 0 BP_LOAD ihigh={load}
Xn vn cmd 0 BP_LOAD ihigh=1.5
"""
    pm=change(rails[rails.index('Vrun'):rails.index('Vpress')],[('1 1m','1 4.5m'),('sys vp vn run ext','sys pre vn run pmext'),('vp4=3',f'vp4={v4} slot={slot}m trise={tr}m'),('200n',f'{cr}n')])
    phy=a[a.index('XU4201'):a.index('* Synthetic')]+a[a.index('C4201'):a.index('.tran')]
    phy=change(phy,[('en85','p1'),('pull','p4'),(' 10n',f' {nr}n'),('BP_TPS7A91',f'BP_TPS7A91 ven={en} inr={current}u pgfall={pg}')])
    if fast18:phy=change(phy,[(f'nr18 0 {nr}n','nr18 0 9n')])
    txt=a[:a.index('Vext')]+ext+pm+phy+""".save v(reset) v(p1) v(p2) v(p3) v(p4) v(pre) v(vn) v(ain) v(n4) v(b8) v(b9) v(b6) v(out85) v(out18) v(nv85) v(nv18) v(en18) v(pg85)
.tran 2u 19m
.end
"""
    d=run('seq-'+tag,txt)
    rst=edge(d,'reset',1.26)
    end=max(edge(d,n,v*.95) for n,v in [('b6',.61),('b8',1.8),('b9',1.1),('p1',1.8),('p2',1.8),('p3',1.2),('p4',v4),('n4',.85),('out85',.85),('out18',1.8)])
    t85=edge(d,'nv85',.80)
    row=[tag,ss,slot,tr,nr,current,en,pg,v4,cr,load,pu,edge(d,'pre',2)-1,edge(d,'vn',1.05)-1,t85,edge(d,'en18',en)-t85,edge(d,'nv18',.18)-t85,edge(d,'nv18',1.71),end,rst,rst-end,sample(d,'nv85',13),sample(d,'nv18',13),sample(d,'pre',13),sample(d,'vn',13),sample(d,'ain',rst)]
    print(tag,np.round(row[12:],4),flush=True)
    return row
def shutdown(tag,t0,r,ti=False):
    txt=(VAL/'compat/tps7a91.cir').read_text() if ti else a[:a.index('Vext')]+a[a.index('XU4201'):]
    if ti:txt=re.sub('Vpre .*\n','',txt)
    txt=change(txt,[('XU4201',f'Vpre pre 0 PWL(0 0 1.1m 2.168 {t0}m 2.168 {t0+r}m 0)\nXU4201'),('.tran 2u 27m','.save v(pre) v(out85) v(out18) v(en18) v(en85) v(pg85)\n.tran 2u 35m')])
    d=run('down-'+tag,txt,ti)
    row=[tag,t0,r,edge(d,'en18',.4,18,True)-18]+[max(d['v('+n+')']-d['v(pre)']) for n in ['out85','out18']]+[sample(d,n,t0+r) for n in ['out85','out18']]
    print(tag,np.round(row[3:],4),flush=True)
    return row
if __name__=='__main__':
    rows=[startup(*args) for args in [('typ',1,1,.3,10,6.2,.75,.889,3,200,.4),('fast',.7,.96,.1,9,9,.4,.82,3.3,160,1.1,10000),('slow',1.3,1.04,1,11,4,1.1,.93,3,240,1.1),('early',1.3,.96,1,11,4,.4,.82,3.3,160,1.1,10000,True),('late',1.3,.96,1,11,4,1.1,.93,3,160,1.1,10000)]]
    save('seq','case SS_ms slot_ms tr_ms nr_nF inr_uA ven_V pgfall P4_V Crst_nF load_A Rint_ohm Pready_ms Nready_ms nv85_ms EN_after85_ms nv18_10_after85_ms nv18_95_ms last95_ms RESET70_ms margin_ms nv85_V nv18_V pre_V vn_V adc_V',rows)
    rows=[shutdown('t%d-r%s'%(t,r),t,r) for t in (18,20,21,23,25,26) for r in (.1,1,3,5)]
    for t in (18,21,25): rows.append(shutdown('ti'+str(t),t,.1,True))
    save('down','case IN_fall_ms ramp_ms ENlow_after18_ms max85minusIN_V max18minusIN_V residual85_V residual18_V',rows)
