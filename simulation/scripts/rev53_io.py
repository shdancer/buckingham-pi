"""S0 and LAN_KEEP with two physical reset loads. Sweep low-bias assumptions."""
from rev53 import *
def lan(tag,c,keep,isat,icc,feed,clamp,qod=0):
    start=3.316
    txt=f"""LAN discharge {tag} (uA and uF)
Vsrc src 0 {start}
Ven en 0 PWL(0 1 10m 1 10.0001m 0)
Smain src s en 0 sw1
Sgate g 0 en 0 sw1
.model sw1 sw(ron=.025 roff=1e12 vt=.5 vh=.01)
Cout s 0 {c}u
Roc s 0 22.313k
Rssd s 0 110k
R4906 s 0 272.7
R4903 s g 4.7k
Cgate g 0 61p
M4902 d g 0 0 n W=10u L=10u
.model n nmos(level=1 kp=2 vto=.98 rd=.08 rs=.02)
R4904 s d 47
R4905 s d 47
R5206 s chg 22
D5201 chg keep bas
.model bas d(is={isat} n=1.45 rs=1 cjo=2p)
C5202 keep 0 {keep}u
R5207 keep 0 47k
Bicc keep 0 i={icc}u*tanh(v(keep)/.2)
Ifeed 0 s {feed}u
R5203 s pg 10k
Vtrip low 0 PWL(0 0 9.99m 0 9.9901m 1)
Bvalid valid 0 v=v(low)*.5*(1+tanh((v(s)-.8)/.02))
Cpg pg 0 10p
Spg pg 0 valid 0 pgm
.model pgm sw(ron=100 roff=1e12 vt=.5 vh=.01)
Bnorm norm 0 v=v(pg)/max(.01,v(keep))
Binv strength 0 v=(v(keep)>{clamp} ? v(keep) : 0)
Sinv strength hold 0 norm hyst
Rhold hold 0 1meg
.model hyst sw(ron=10 roff=1e12 vt=-.35 vh=.12)
R2923 s rst 4.7k
C2902 rst 0 100n
R5204 rst x 22
M5201 x hold 0 0 n W=10u L=10u
R3123 s rst1 4.7k
C3102 rst1 0 100n
R5205 rst1 x1 22
M5202 x1 hold 0 0 n W=10u L=10u
Vgpio gpio 0 PWL(0 1 9.994m 1 9.9941m 0)
Sgpio rst 0 gpio 0 sw1
Sgpio1 rst1 0 gpio 0 sw1
Bqod s 0 i=(v(en)<.5 ? {qod}*v(s)/230 : 0)
.save v(s) v(keep) v(pg) v(rst) v(rst1) v(hold)
.options method=gear reltol=.0001
.tran 3u 130m 0 3u
.end
"""
    # Hold the SoC reset through the test handoff, mirroring a valid low reset.
    if tag=='abrupt':txt=txt.replace('9.99m 0 9.9901m 1','10.02m 0 10.0201m 1').replace('9.994m 1 9.9941m 0','10m 1 10.0001m 0')
    if tag=='solo':txt=txt.replace('D5201 chg keep bas','Rold s keep .001').replace('C5202 keep 0 4.8u','C5202 keep 0 .1u')
    if not legacy:
        from fixed53 import update_lan
        txt=update_lan(txt,tag)
    d=run('keep-'+tag,txt)
    idx=d['time']>=.010
    t=edge(d,'keep',1.65,start=10,fall=True)
    return [tag,c,keep,isat,icc,feed,clamp,qod,sample(d,'keep',9.99),t-10,sample(d,'s',t) if np.isfinite(t) else '',*[sample(d,'s',10+x) for x in (1,5,10,100)],max(d['v(rst)'][idx]),max(d['v(rst1)'][idx]),max(d['v(pg)']-d['v(keep)'])]
def main():
    args=[('solo',41.3,4.8,'1p',10,0,1.65),('nom',41.3,4.8,'1p',10,0,1.65),('abrupt',41.3,4.8,'1p',10,0,1.65),('qod',41.3,4.8,'1p',10,0,1.65,1)]
    args.extend((f'cap{c}-{i}-{f}',c,2.3,'.1p',i,f,1.65) for c,i,f in itertools.product((41.3,49.56),(10,100),(0,100,500)))
    rows=[lan(*a) for a in args]
    save('keep','case s_uF keep_uF is iq_uA feed_uA cutoff_V qod initial_V keep_ms S_at_end_V s1 s5 s10 s100 reset0_max reset1_max max_pg_minus_keep',rows)
    for r in rows[:4]+rows[-3:]:print(r[0],np.round(r[8:],5))
if __name__=='__main__':main()
