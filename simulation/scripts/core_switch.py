"""UFS, IO and wireless sequencing from four independent TPS22918 channels."""
from core_util import *
def ramp(n,v,t,r,off=15,gap=None):
    sig=f'V{n} p{n} 0 PWL(0 0 {t}m 0 {t+r}m {v}'
    if off:
        sig+=f' {off}m {v} {off+.1}m 0'
        if gap:sig+=f' {off+.1+gap}m 0 {off+.1+gap+r}m {v}'
    return sig+')\n'
def simulate(tag,r=.3,c=1,src=0,v=1.8,gap=None,fast=False):
    txt='A0 P19, 36, 37. External command waveforms, ideal upstream + explicit path R\n.include models/compat/TPS22918_ps.lib\n'
    txt+=ramp('8',v,2,r,None)+ramp('4',3.3,4,r,15,gap)+ramp('1',1.8,2,.1 if fast else r,14)+ramp('3',1.2,3,r,13)+ramp('a',3,4,.1 if fast else r,12)
    txt+=f"""R8 p8 b8 {max(src,.0001)}
R4 p4 b4 {max(src,.0001)}
R1807 p3 io 100m
C1809 io 0 100n
R1901 p3 eq 2.2k
R1902 eq 0 100k
C1903 eq 0 {100*c}n
R1903 pa ec 10k
R1904 ec 0 100k
C1909 ec 0 {100*c}n
R3601 b4 ew 47k
C3609 ew 0 {100*c}n
R3707 p1 es 10k
R3708 es 0 100k
C3715 es 0 {10*c}n
C8 b8 0 21.2u
C4 b4 0 32.2u
Iq q 0 pulse(0 .56 9m .1u .1u 4u 60m)
Ic cc 0 pulse(0 .4 9m .1u .1u 4u 60m)
"""
    for ref,vin,en,out,ct,cout in [(1901,'b8','eq','q',220,5.17),(1902,'b4','ec','cc',220,5.17),(3601,'b8','ew','w',1000,1.1),(3703,'b8','es','s',220,13.6)]:
        txt+=f'X{ref} {vin} {en} ct{ref} {out} qo{out} 0 TPS22918_TRANS\nRq{ref} qo{out} {out} 1m\nCt{ref} ct{ref} 0 {ct}p\nCo{ref} {out} 0 {cout}u\n'
    txt+='.options rshunt=1e12 method=gear reltol=.003 abstol=1n vntol=5u itl4=150\n.save v(io) v(q) v(cc) v(b4) v(b8) v(ew) v(w) v(s) v(eq) v(ec) v(es)\n.tran 2u 32m\n.end\n'
    if tag.startswith("alt"):
        txt=change(txt,[(f'C3715 es 0 {10*c}n',f'C3715 es 0 {220*c}n'),(f'C1903 eq 0 {100*c}n',f'C1903 eq 0 {220*c}n'),(f'C1909 ec 0 {100*c}n',f'C1909 ec 0 {470*c}n'),('R3601 b4 ew 47k','R3601 b4 ew 47k\nDtest ew dd Dtest\nRtest dd b4 1k\n.model Dtest D(Is=10n N=1.05 Rs=1)')])
    d=run('sw-'+tag,txt,True,90)
    def fall(n,l,t):return edge(d,n,l,t,True)-t
    def low(n):return d['v('+n+')'][(d['time']>=.009)&(d['time']<.009005)].min()
    row=[tag,r,c,src,v,edge(d,'s',.18)-edge(d,'b8',1.62),edge(d,'q',.3)-edge(d,'io',1.14),edge(d,'q',1.7)-edge(d,'q',.3),edge(d,'cc',2.7)-edge(d,'cc',.3),edge(d,'cc',.3)-edge(d,'q',1.7),low('q'),low('cc'),fall('q',.3,13),fall('cc',.3,12),edge(d,'s',1.62),fall('s',.3,14),edge(d,'w',.18)-edge(d,'b4',2.97),edge(d,'w',1.62)-edge(d,'w',.18),fall('w',.18,15),sample(d,'w',15.099+(gap or 10)),sample(d,'ew',15.099+(gap or 10))]
    print(tag, np.round(row[5:],4),flush=True)
    return row
if __name__=='__main__':
    rows=[]
    for args in [('typ',),('quick',.1,.8),('slow',1,1.2),('skew',1,.8,0,1.8,None,True),('long',1.5,.8,0,1.8,None,True)]+[('off'+str(g),.3,1,0,1.8,g) for g in (1,3,5,8,10,12)]+[('alt'+str(g),.3,1,0,1.8,g) for g in (1,3,5)]+[('altLong',1.5,.8,0,1.8,None,True),('altSlow',1,1.2),('altSkew',1,.8,0,1.8,None,True)]:
        rows.append(simulate(*args))
        save('sw','case ramp_ms RCscale Rsrc_ohm B8_V B890_to_S10_ms IO95_to_Q03_ms Qrise_ms VCCrise_ms Q17_to_VCC03_ms Qmin_V VCCmin_V Qoff_ms VCCoff_ms S0_162_ms S0off_ms VBAT90_to_W10_ms Wrise_ms Woff_ms Wpre_V ENpre_V',rows)
