"""Guarded 52-page extracts. All generated decks stay outside source control."""
import os
os.environ['BP_RESULT']=os.environ.get('BP_REV52_DIR','rev52')
from core_util import *
import hashlib,json
old=SIM/'results/core-45'
def check(file,digest):
    if hashlib.sha256((OUT/file).read_bytes()).hexdigest()!=digest:raise ValueError('Review revision '+file)
check('source.json','857f628073814087e574323f220f388628073758c36c113b9963b8855643f9a2')
check('bom.csv','f053a26885dc3f01346813a617aaa40a7028ce6feedb7c78da53af9cdd3330aa')
def extract(path):
    data=json.loads((path/'source.json').read_text())
    return {i['props']['Designator']:(i['props']['Value'] or i['props'].get('Manufacturer Part',''),{p:v['net'] for p,v in i['pinInfoMap'].items()}) for i in data['components'].values()}
a,b=extract(old),extract(OUT)
def add_oc_pulldowns(src):
    return src.replace('Vlogic vlogic','R4608 oc0 0 100k\nR4609 oc1 0 100k\nR4610 oc2 0 100k\nVlogic vlogic')

def audit():
    rows=[]
    for ref in sorted(set(a)|set(b)):
        l,r=a.get(ref,('',{})),b.get(ref,('',{}))
        rows.append([ref,'added' if ref not in a else 'removed' if ref not in b else 'same' if l==r else 'changed',l[0],r[0],json.dumps(l[1]),json.dumps(r[1])])
    save('diff','ref status old_value new_value old_pins new_pins',rows)
    assert all(a[i]==b[i] for i in 'U1 U2601 U2602 U2603 U3401 R2601 R2602 R2603 R3413 C2602 C2605 C2608'.split())
    for tag in ('min','typ','max'):
        src=(old/f'ports-{tag}.cir').read_text()
        src=add_oc_pulldowns(src)
        d=run('usb-'+tag,src,True)
        assert sample(d,'o0',.9)<.05 and sample(d,'o0',6)>4.9
        print(tag,'A1',sample(d,'o0',8),'OC',sample(d,'oc0',8))
    # Actual placement lookup for added caps, same Samsung bias data.
    with (OUT/'bom.csv').open(encoding='utf-8-sig') as f:
        bom={r:row[5] for row in list(csv.reader(f))[1:] for r in row[1].split()}
    with (old/'placements.csv').open(encoding='utf-8-sig') as f: orig={row[0]:row for row in list(csv.reader(f))[1:]}
    pp=[]
    for ref,(val,pins) in b.items():
        if ref in orig and a[ref][0]==val:val=orig[ref][2]
        pp.append([ref,'',val,'',bom.get(ref,orig.get(ref,['']*5)[4])])
    save('placements','ref page value status part',pp)
    assert all(bom['C'+str(n)]=='CL21A476MQYNNNE' for n in range(945,952))
    import core_pdn
    core_pdn.sweep()


    for case,k in [('bias',1),('name',1),('high',1.2)]:
        for slope in (.05,.1,.3,1):
            key=f'bank-1-{case}-{slope}'
            run(key,(old/(key+'.cir')).read_text())
    from core_margin import fb
    fb()
    # Changes on FB6/9 concern only the 0.1% rows in fb.csv.
def template(tag):return (VAL/'a0-45'/(tag+'.cir')).read_text()
def protection():
    rows=[]
    for tag,edits,ns in [
      ('surge',[(' n=2 cap',' n=3 cap'),('ceramic=172u','ceramic=171u')],'nominal derated polymer late single early cold stress no_tvs'),
      ('raw',[('available=832u','available=1208u'),('out x 10m','out x 6.667m'),('available=376u','available=376u leg=20m'),('available=1208u','available=1208u leg=6.667m'),('out x 6.667m','out x {leg}')],'weak typ low delayed single ov'),
      ('hold',[('cap=832u','cap=1208u'),('n x 10m','n x 6.667m'),('13m 5.1','18.34m 5.1'),('R2201 vbus 0 10k','R2201 vbus 0 10k\nR2202 vbus 0 10k')],'u10 u50 u100 vdc'),
      ('stress',[('832u','1208u'),('0.030','0.003')],'sys'),
      ('ov-recovery',[],''),("reverse",[("Rbleed ext 0 10k","Rbleed ext 0 5k")],''),('bias',[],'tied')]:
        d=run(tag,change(template(tag),edits))
        for n in ns.split():rows.append([tag,n,max(d['v('+n+')'])])
        if tag=='hold':rows.extend([[tag,'VDC88fall_ms',edge(d,'vdc',.88,20,True)], [tag,'VBUS05after_ms',edge(d,'vbus',.5,1,True)-1]])
        if tag=='stress':rows.append([tag,'peak_A',-sample(d,'i(vraw)',7)])
    save('protection','deck metric value',rows)
    print(rows)
    rows=[]
    for k,loop in enumerate((.003,.01,.03)):
        for load in (3.5,3.8):
            txt=template('power')
            main=load*5.223+3*3.391
            aux=[3*3.377+x*5.223 for x in (3.475,4.640,3.349)]
            txt=re.sub('Vmain main 0 .*',f'Vmain main 0 {main}',txt)
            txt=re.sub('Vaux aux 0 .*',f'Vaux aux 0 PWL(0 {aux[0]} 2m {aux[0]} 2.01m {aux[1]} 4m {aux[1]} 4.01m {aux[2]})',txt)
            txt=txt.split('Xtwo')[0].replace('w1 entry\n',f'w1 entry loop={loop}\n')+'.tran 5u 7m\n.end\n'
            d=run(f'power-{k}-{load}',txt)
            for t,q in zip((1,3,6),aux):rows.append([loop,load,t,main/9.35,q/9.35,(main+q)/9.35,*[sample(d,n,t) for n in ('a1','w1','ma1','ax1')]])
    save('power','loop_ohm sys_A time_ms main11_A aux11_A total11_A source1164_A contact_W main_V aux_V',rows)
if __name__=='__main__':audit();protection()
