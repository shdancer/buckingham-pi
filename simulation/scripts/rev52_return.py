"""LM66100 sensitivity to hand-imposed thresholds, finite isolation delay and hot restart."""
from rev52 import *
def restart():
    rows=[]
    for gap in (.1,1,5):
        for turn,opend in ((.08,.04),(.15,.065),(.25,.09)):
            tag=f'return-{gap}-{turn}'
            tx=(OUT/'iso-bias.cir').read_text()
            at=21.1+gap
            # CE-to-VIN comparator hypothesis, no switch until the forward differential is met.
            tx=re.sub('(?m)^Vraw .*$',f'Vraw raw 0 PWL(0 0 1m 2.29 21m 2.29 21.1m 0 {at}m 0 {at+1}m 2.29)',tx)
            tx=re.sub('(?m)^Vcut .*$',f'''Vcut1 oldcut 0 PWL(0 1 21.00353m 1 21.00354m 0)
Bpermit trig 0 v=(v(raw,pre)>{turn} ? (time>0.0211 ? 1 : 0) : 0)
Sarm one store trig 0 trip
.model trip sw(ron=1k roff=1e12 vt=.5 vh=.05)
Vone one 0 1
Cremember store 0 {opend/0.693147}u
Rleak store 0 1gig
Bcut cut 0 v=max(v(oldcut),(v(store)>.5 ? 1 : 0))''',tx)
            tx=re.sub('(?m)^Vctrl .*$',f'Vctrl mon 0 PWL(0 1 2.1m 1 2.101m 0 21.033m 0 21.034m 1 {at+2.15}m 1 {at+2.151}m 0)',tx)
            tx=tx.replace('26m 1.8 26.1m 0','40m 1.8 40.1m 0').replace('25m 3 25.1m 0','39m 3 39.1m 0').replace('1u 28m','1u 38m')
            tx=tx.replace('v(en85) v(en18)','v(en85) v(en18) v(cut)')
            d=run(tag,tx)
            ix=d['time']>.0211
            rows.append([gap,turn,opend,edge(d,'cut',.5,21.1),edge(d,'out18',1.71,21.1),d['i(vdiode)'][ix].max(),min(d['v(pre)'][ix]),max((d['v(out18)']-d['v(pre)'])[ix])])
    save('restart','gap_ms VON_abs_V delay_ms connect_ms out18_95_ms reconnect_peak_A INmin_V max18minusIN_V',rows)
def margins():
    rows=[]
    for source in (1.746,1.764,1.782,1.8):
        txt=f"""BUCK8 upper release corner G01 2 percent, Vhys 3 percent
V8 b8 0 PWL(0 0 1m {source})
R5104 b8 sense 34.8348k
R5105 sense tap 9.99k
R5106 tap 0 999
Iin sense 0 25n
Bcmp result 0 v=(v(sense)>.405*1.02*1.03 ? 1 : 0)
.tran 1u 2m
.end
"""
        d=run(f'pg-{source}',txt)
        rows.append([source,sample(d,'sense',2),sample(d,'result',2),edge(d,'result',.5)])
    save('pg','supply_V sense_V released trip_ms',rows)
if __name__=='__main__':margins();restart()
