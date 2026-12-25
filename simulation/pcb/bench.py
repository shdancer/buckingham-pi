"""Pre-route fixtures only. Write decks and output under ignored results/pcb/bench."""
import math
import os
import sys
from pathlib import Path
import numpy as np
from paths import SIM, OUT, write

sys.path.insert(0,str(SIM/'scripts'))
os.environ['BP_RESULT']='pcb/bench'
from core_util import run, OUT as DEST


def usb_esd():
    # Odd mode of an ideal symmetric 90-ohm differential pair.
    # One matched line on either side. Arbitrary phase delays, identical in all runs.
    rows = []
    for cap in (.18,.20,.245,.30):
        d=run(f'esd-{cap}', f"""A1 per-conductor shunt C, matched odd mode
Vin src 0 dc 0 ac 1
Rs src a 45
T1 a 0 p 0 z0=45 td=180p
Cio p 0 {cap}p
T2 p 0 b 0 z0=45 td=30p
Rl b 0 45
.save v(a) v(b)
.ac lin 1000 10Meg 10Gig
.end
""")
        f=d['frequency'].real
        s21=2*d['v(b)']
        s11=2*d['v(a)']-1
        x=2*np.pi*f*45*cap*1e-12
        check=2/(2+1j*x)*np.exp(-2j*np.pi*f*210e-12)
        if not np.allclose(s21,check,atol=1e-7,rtol=1e-7) or not np.allclose(
                abs(s11)**2+abs(s21)**2,1,atol=1e-7,rtol=1e-7):
            raise ValueError('Transmission line reference mismatch')
        for hz in (2.5e9,5e9,10e9):
            i=int(np.argmin(abs(f-hz)))
            rows.append((cap, f[i]/1e9, -20*math.log10(abs(s21[i])),
                         -20*math.log10(abs(s11[i])), abs(s11[i])))
    write(DEST/'esd.csv','C_pF GHz insertion_loss_dB return_loss_dB abs_reflection',rows)


def typec():
    # Same low-voltage assumptions as docs/port-protection-a0.md.
    # Both swept resistances include their respective ground return.
    rows=[]
    for common in (2,5,10,13):
        for branch in (1,5,10,15,20):
            d=run(f'c-{common}-{branch}',f"""Type-C supply loop sensitivity
Vraw raw 0 4.977
R5301 raw p 20m
Rshared p bus {common}m
Iother bus 0 2.575
R2604 bus pre 45m
Rbranch pre plug {branch}m
Rcontact plug load 80m
Iport load 0 .9
.save v(bus) v(plug) v(load)
.op
.end
""")
            v=d['v(load)'][0]
            calc=4.977-3.475*(20+common)*.001-.9*(45+branch+80)*.001
            if abs(v-calc)>1e-7:
                raise ValueError('KVL mismatch')
            rows.append((common,branch,d['v(bus)'][0],d['v(plug)'][0],v,
                         (v-4.75)*1e3,3.475**2*common+.9**2*branch))
    write(DEST/'typec.csv','shared_mohm branch_mohm bus_V precontact_V load_V margin_mV copper_mW',rows)


if __name__=='__main__':
    if DEST != OUT/'bench':
        raise RuntimeError('Run as a standalone process')
    usb_esd()
    typec()
    print('4 AC and 20 DC fixtures checked in',DEST)
