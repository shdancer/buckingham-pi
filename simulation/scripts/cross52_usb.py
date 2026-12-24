"""Explore a shared USB cut-off before receiving the revised export. Passive model."""
import os
os.environ['BP_RESULT']='cross52'
from core_util import *
import itertools
def dc():
    rows=[]
    for total,ron,shared in itertools.product([1.975,2.875,3.475],[0,5.81,8.4,45],[0,5,10]):
        pre=4.977-total*(ron+shared)*.001
        rows.append([total,ron,shared,pre,pre-.9*.135,pre-.9*.175,pre-.5*.135,pre-.9*.045 if total>2 else '',pre-.9*.125 if total>2 else '',pre-.075*.165,total**2*ron])
    save('usb_drop','load_A switch_mohm shared_mohm rail_V A1_V A1_40m_V A23_V C_V C_80m_V HD_75mA_V switch_mW',rows)

def fault(hi=1.224* (1+34.8*1.001/9.99)+.003484, r=8.4, label='usb_fault',add=(0,22,47,100),delays=(1.2,2)):
    # No A-port loads to help absorb the fault. Start fully on and unloaded.
    lines=['Vdc dc 0 PWL(0 5.223 1u 5.223 1.01u 12)', '.model ctl sw(ron=1u roff=1e12 vt=.5 vh=.01)']
    rows=[]
    for raw,extra in itertools.product([20,45],add):
        x=str(len(rows))
        lines.extend([f'Rd{x} dc n{x} .1',f'L{x} n{x} raw{x} 4.7u',f'Cin{x} raw{x} 0 {raw}u',f'R{x} raw{x} s{x} {r}m',f'S{x} s{x} o{x} ctl{x} 0 ctl',f'Vctl{x} ctl{x} 0 1',f'Cout{x} o{x} 0 2.5u',f'Rload{x} o{x} 0 100k'])
        if extra:lines.extend([f'Rex{x} o{x} c{x} 20m',f'Cex{x} c{x} 0 {extra}u'])
        rows.append((raw,extra))
    txt='\n'.join([label]+lines+['.options method=gear reltol=1e-5','.tran 2n 90u 0 2n','.end',''])
    d=run(label+'-on',txt)
    out=[]
    for delay in delays:
        wave=txt
        cuts=[]
        for i,row in enumerate(rows):
            t=edge(d,'raw'+str(i),hi)*1e3+delay
            cuts.append(t)
            wave=change(wave,[(f'Vctl{i} ctl{i} 0 1\n',f'Vctl{i} ctl{i} 0 PWL(0 1 {t}u 1 {t+.001}u 0)\n')])
        res=run(label+'-'+str(delay),wave)
        for i,(raw,extra) in enumerate(rows):
            t=cuts[i]
            out.append([raw,extra,hi,r,delay,t-1,max(res[f'v(o{i})']),max(res[f'v(raw{i})']),sample(res,f'i(l{i})',t/1e3)])
    save(label,'raw_uF add_uF trip_V R_mohm lag_us cut_us max_V raw_peak_V IL_cut_A',out)
    return out
if __name__=='__main__':
    dc()
    for row in fault(): print(np.round(row,3))
