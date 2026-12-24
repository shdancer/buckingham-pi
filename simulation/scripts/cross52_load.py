"""Loaded USB checks on 52p logic. No second VBUS supply, no reverse conduction."""
import os
os.environ['BP_RESULT']='cross52'
from core_util import SIM,run,edge,sample,save,change
from hashlib import sha256
import re
base=SIM/'results/rev52'
assert sha256((base/'source.json').read_bytes()).hexdigest()=='857f628073814087e574323f220f388628073758c36c113b9963b8855643f9a2'
def load_path(txt):
    # Conduction simplified. Use a loaded port discharging much faster than
    # the OV interval. Don't use this model with external VBUS or backfeed.
    assert 'Vplug plug 0 0\n' in txt
    return re.sub(r'(?s)\.subckt BP_TPS259470A .*?\.ends BP_TPS259470A',r'''.subckt BP_TPS259470A vin en ov out g
Vhi hi g 1
Sov hi inhibit ov g ovlo
Rpd inhibit g 1meg
.model ovlo sw(ron=1 roff=1e12 vt=1.145 vh=0.055)
Bgo go g v=(min(v(en,g),v(vin,g)/2.25)>1.2 ? 1-v(inhibit,g) : 0)
Ct ramp g 1n
Bt g ramp i=(v(go,g)>0.5 ? min(2u,(6-v(ramp,g))/100) : -v(ramp,g)/1k)
Bpath vin out i=(v(go,g)>0.5 ? min(.935,max(0,(min(v(vin,g),v(ramp,g))-v(out,g))/.045)) : 0)
.ends BP_TPS259470A''',txt)
def setup(tag,rcable,amps):
    txt=load_path((base/f'tc-{tag}-20.cir').read_text())
    txt=change(txt,[('Rload vbus 0 1meg',f'Rcord vbus sink {rcable}\nRdevice sink 0 {5.1/amps}'),('.save v(gate)', '.save v(sink) v(gate)')])
    return txt
def test(name,txt):
    d=run(name,txt)
    return [sample(d,'sink',39),sample(d,'gate',42),sample(d,'armed',42),sample(d,'sink',40.99),sample(d,'sink',50),sample(d,'sink',114)]
def cases():
    for amps in [.1,.5,.9]:
        for tag in ['normal','reverse','brown','reset','OV','mid']:
            txt=setup('OV' if tag=='mid' else tag,.20,amps)
            if tag=='mid':
                txt=change(txt,[('41.0001m 5.1)','41.0001m 4.7 44m 4.7 44.0001m 5.1)')])
            yield tag,amps,txt
if __name__=='__main__':
    rows=[]
    for tag,amps,txt in cases():
        r=test(f'loaded-{tag}-{amps}',txt)
        assert r[0]>4.75 and (r[-2]>4.75)==(tag in ('normal','reverse','mid'))
        if tag=='mid':assert r[3]<.2 and r[1]>1.23
        rows.append([tag,amps]+r)
    save('normal_load','case target_A sink39_V gate42_V armed42_V sink40p99_V sink50_V sink114_V',rows)
