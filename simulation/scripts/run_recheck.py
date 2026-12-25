"""Run the corrected matrix and P0/P1 tests. Raw data stays in results/."""
import argparse
import csv
import os
import re
import subprocess
import sys
from pathlib import Path
from archive_a0 import SIM, VENDOR, check, install, verify
from prepare_compat import ti_logic, ti_power

GROUPS = dict(ff=2,dwell=2,aen=2,joint=9,powerkey=6,phy=12,strap=18,hub=3,
              nv=3,nvme=8,ufs=3,sd=6,hdmi=12,bus=36,wl=6,pull=24,paths=4,
              wake=6,io33=12,xtal=15)
EXTRA=SIM/'results/recheck'
FIX=SIM/'results/rev53-fixed'

def execute(script,*args):
    env=os.environ.copy()
    env.pop('BP_REPLAY_53',None)
    env.pop('BP_REV52_DIR',None)
    subprocess.run([sys.executable,'-B',str(SIM/'scripts'/script),*args],
                   env=env,cwd=SIM,check=True)


def verify_extra():
    os.environ['BP_RESULT']='recheck'
    from core_util import readraw
    rows=[]
    for prefix,expected in GROUPS.items():
        decks=sorted(EXTRA.glob(prefix+'-*.cir'))
        if prefix=='io33':
            decks=[p for p in decks if p.stem.count('-')==3]
        if len(decks)!=expected:
            raise ValueError((prefix,len(decks),expected))
        for f in decks:
            log=f.with_suffix('.log').read_text(errors='ignore')
            if re.search('aborted|timestep too small|fatal error|^Error|singular matrix',log,re.I|re.M):
                raise ValueError(f)
            d=readraw(f.with_suffix('.raw'))
            if prefix=='xtal':
                freq=d['frequency']['frequency']
                if len(freq)!=8001:raise ValueError(f)
                rows.append([f.name,len(freq),'ac'])
            else:
                t=d['time']['time']
                match=re.search(r'(?im)^\.tran\s+\S+\s+([0-9.]+)([umn]?)\b',f.read_text())
                if not match or abs(t[-1]-float(match[1])*{'u':1e-6,'n':1e-9,'m':1e-3,'':1}[match[2]])>1e-10:
                    raise ValueError(f)
                rows.append([f.name,len(t),t[-1]])
    with (EXTRA/'runs.csv').open('w',encoding='utf-8-sig',newline='') as out:
        w=csv.writer(out,lineterminator='\n')
        w.writerow(['deck','points','end_s_or_ac'])
        w.writerows(rows)
    print(len(rows),'supplemental ngspice decks verified')


def main():
    if not __debug__:raise RuntimeError('Run without -O to enable engineering checks')
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--check',action='store_true',help='validate completed solves only')
    ap.add_argument('--lt',action='store_true',help='include LTspice comparison')
    args=ap.parse_args()
    if not args.check:execute('archive_a0.py','--prepare-53')
    hashes=check(False,False)
    for part,name,convert in [('TPS22918','TPS22918_TRANS.LIB',ti_power),
                              ('SN74LVC1T45','SN74LVC1T45.LIB',ti_logic)]:
        key='TI/'+part+'/'+name
        verify(VENDOR/key,hashes[key])
        lib=SIM/'models/compat'/(part+'_ps.lib')
        if not args.check:install(lib,convert(part).encode())
        if lib.read_bytes()!=convert(part).encode():raise ValueError(lib)
    execute('run_rev53.py',*sys.argv[1:])
    if not args.check:
        for suffix in ('usb','boot','io','domains'):
            execute('recheck_'+suffix+'.py')
    verify_extra()

if __name__=='__main__': main()
