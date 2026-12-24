"""Factory fixed-bias AC sweep and per-net capacitance accounting."""
import json
from core_util import *

def csvdata(path):
    with path.open(encoding='utf-8-sig') as f: return list(csv.reader(f))[1:]
parts={row[0]:row for row in csvdata(OUT/'placements.csv')}
pins={i['props']['Designator']:[a['net'] for a in i['pinInfoMap'].values()] for i in json.loads((OUT/'source.json').read_text())['components'].values()}
def caps(net):
    for ref,p in pins.items():
        if not ref.startswith('C') or sorted(p)!=sorted([net,'GND']):continue
        val=parts[ref][2]
        if 'DNP' in val:continue
        v,u=re.match(r'([\d.]+)([unp])',val).groups()
        yield ref,parts[ref][4],float(v)*{'u':1,'n':.001,'p':1e-6}[u]

def sweep():
    ac=['Factory AC, independent ports at indicated bias, 25 C']
    cases=[]
    for part,_,bias,temp,_,simple,precise in csvdata(SIM/'models/samsung-bias.csv'):
        for model in (simple,precise):
            n=len(cases)
            ac += [f'.include models/vendor/Samsung/{model}',f'V{n} p{n} 0 {bias} AC 1',f'X{n} p{n} 0 {model[:-6]}']
            cases.append([part,float(bias),model.split('_')[1]])
    d=run('mlcc-full','\n'.join(ac+['.ac dec 50 100 100Meg','.end\n']))
    f=d['frequency'].real
    c={}
    rows=[]
    for n,case in enumerate(cases):
        y=-d[f'i(v{n})'];z=1/abs(y)
        vals=[(y.imag/(2*np.pi*f)*1e6)[np.argmin(abs(f-f0))] for f0 in (100,1000,10000)]
        rows.append(case+vals+[f[z.argmin()],z.min()])
        if case[2]=='Precise': c[tuple(case[:2])]=vals[1]
    save('bias','part bias_V model uF_100Hz uF_1kHz uF_10kHz Zmin_Hz Zmin_ohm',rows)
    rows=[];detail=[]
    for net,v,goal in [('CPU_BIG',.85,130),('CPU_LIT',.85,88),('LOGIC',.75,88),('GPU',.75,66),('NPU',.75,90)]:
        nom=eq=other=0
        for ref,part,u in caps('VDD_'+net+'_S0'):
            if net in ('GPU','NPU') and u<22:continue
            nom+=u
            ce=c.get((part,v))
            if ce is None:other+=u
            else:eq+=ce
            detail.append([net,ref,part,u,v,ce])
        rows.append([net,goal,nom,eq,other,eq+other,.8*eq+other])
        print(rows[-1])
    save('pdn_parts','net ref part nominal_uF bias_V uF_1kHz',detail)
    save('pdn','net guide_uF nominal_uF matched_uF unmatched_nom_uF mixed_uF mixed_minus20_matched_uF',rows)
    lt=OUT/'c4203.raw'
    if lt.exists():
        head,raw=lt.read_bytes().split('Binary:\n'.encode('utf-16le'))
        assert '2\tI(Vrail)' in head.decode('utf-16le')
        data=np.frombuffer(raw,dtype='complex128').reshape((-1,5))
        j=np.argmin(abs(data[:,0].real-1000))
        clt=-data[j,2].imag*1e6/(2*np.pi*data[j,0].real)
        print('C4203 uF',clt,c['CL21A226MAQNNNE',.85])
        save('c4203_cross','LTspice_1kHz_uF ngspice_1kHz_uF',[[clt,c['CL21A226MAQNNNE',.85]]])
if __name__=='__main__':sweep()
