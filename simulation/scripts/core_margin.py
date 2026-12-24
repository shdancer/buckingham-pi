from core_util import *
from itertools import product

def fb():
    rows=[]
    for tol,e in product((.01,.001),(-1,0,1)):
        v=.5+e*.005
        txt=f"""DC equivalent ideal feedback, compare 1 and 0.1 percent
Vfb fb 0 {v}
R401 b9 n9 {120*(1+tol*e)}k
R402 n9 0 {100*(1-tol*e)}k
R403 b6 n6 {22*(1+tol*e)}k
R404 n6 0 {100*(1-tol*e)}k
E9 b9 0 fb n9 1e7
E6 b6 0 fb n6 1e7
R9 b9 v2 .02
R6 b6 vq .02
I2 v2 0 0
F6 vq 0 Vmeter 1
Vmeter vm 0 0
Itest 0 vm 0
.dc Itest 0 1.5 .01
.end
"""
        txt=txt.replace('I2 v2 0 0','F2 v2 0 Vmeter 1')
        d=run(f'fb-{tol}-{e}',txt)
        rows.append([tol,e,d['v(b9)'][0],d['v(b6)'][0],d['v(v2)'][100],d['v(vq)'][100]])
    save('fb','tol corner FB9_V FB6_V VDD2_1A20m_V VDDQ_1A20m_V',rows)
def usb_truth():
    txt='''Enable gate truth check
.include models/compat/TPS2553_ps.lib
Va a 0 pulse(0 1 2u 1n 1n 2u 6u)
Vb b 0 pulse(0 1 1u 1n 1n .998u 2u)
Xn a b y XNOR2_BASIC_GEN
.tran 1n 4u
.end
'''
    d=run('xnor',txt,True)
    rows=[[sample(d,n,t/1000) for n in ('a','b','y')] for t in (.5,1.5,2.5,3.5)]
    assert [round(row[-1]) for row in rows]==[1,0,0,1]
    save('xnor','A B Y',rows)
def bias_load():
    rows=[]
    for g in (500,5000,50000):
        for r in (0,10,20,30):
            txt=(OUT/'buck--1-10.cir').read_text().replace('BP_TMI3255S vref=',f'BP_TMI3255S gmout={g} vref=')
            txt=change(txt,[('shunt ssd 10m',f'shunt ssd {max(.01,r)}m'),('.tran .5u 8m','.save v(ssd) v(bssd)\n.tran 1u 6m')])
            d=run(f'gm-{g}-{r}',txt)
            rows.append([g,r,sample(d,'bssd',6),sample(d,'ssd',6)])
    save('gm','gm_S extra_mohm preShunt_V slot_V',rows)
if __name__=='__main__':fb();usb_truth();bias_load()
