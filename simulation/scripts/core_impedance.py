"""Pre-layout sensitivity at a lumped observation port, not a field solver."""
from core_util import *
from core_pdn import caps,csvdata
nets=[
('VDD_CPU_BIG_S0',.85,2,[25,35,110]),
('VDD_CPU_LIT_S0',.85,1,[35,50,180]),
('VDD_LOGIC_S0',.75,1,[30,45,140]),
('VDD_NPU_S0',.75,2,[30,45,140]),
('VDD_GPU_S0',.75,1,[35,50,140]),
('VDD_DDR_S0',.85,0,[35,45,150]),
('VDDQ_DDR_S0',.61,0,[30,45,150]),
('VDD2_DDR_S3',1.1,0,[30,30,40]),
('VDDQ_DRAM_S0',.61,0,[30,30,40])]
sm={(a[0],float(a[2])):a[-1] for a in csvdata(SIM/'models/samsung-bias.csv')}
def case(extra,ind):
    inc=set()
    txt=[]
    for j,(net,v,count,goal) in enumerate(nets):
        txt.extend([f'I{j} 0 sense{j} AC 1',f'Lcommon{j} sense{j} cap{j} {ind}n',f'Rsrc{j} far{j} reg{j} .01',f'Lsrc{j} reg{j} 0 10n',f'Rlink{j} cap{j} link{j} .01',f'Llink{j} link{j} far{j} 2n'])
        bank=list(caps(net))
        if j in (6,8):
            if j==8:bank.extend(caps(nets[6][0]))
            else:bank.extend(caps(nets[8][0]))
        bank+=[('new'+str(i),'CL21A476MQYNNNE',47) for i in range(count*extra)]
        for k,(ref,part,u) in enumerate(bank):
            n=f'{j}a{k}'
            far=ref.startswith(('C3','C4')) or (j==8 and ref.startswith('C16')) or (j==6 and ref.startswith('C17'))
            node=('far' if far else 'cap')+str(j)
            txt+=[f'L{n} {node} x{n} .3n']
            if part.startswith('GRM033'):
                mdl=part[:-1]
                inc.add(f'.include models/vendor/Murata/{mdl}.mod')
            elif part.startswith('CL'):
                lib=sm[(part,v)] if (part,v) in sm else sm[(part,.85)]
                inc.add(f'.include models/vendor/Samsung/{lib}')
                mdl=lib[:-6]
            else:
                assert part=='GRM188R61A106KE69D'
                txt += [f'R{n} x{n} a{n} 10m',f'Le{n} a{n} b{n} .5n',f'C{n} b{n} 0 7u']
                continue
            txt+=[f'X{n} x{n} 0 {mdl}']
    d=run(f'z-{extra}-{ind}','\n'.join(['Decoupling branch sensitivity, AC 1A per independent replica',*sorted(inc),*txt,'.save '+' '.join(f'v(sense{i})' for i in range(len(nets))),'.ac dec 300 100k 100Meg','.end\n']))
    f=d['frequency'].real
    for j,(net,v,count,goal) in enumerate(nets):
        z=abs(d[f'v(sense{j})'])*1e3
        for a,b,g in zip([.1,1,30],[1,30,100],goal):
            ix=np.flatnonzero((f>=a*1e6*.9999999)&(f<=b*1e6*1.0000001))
            idx=ix[np.argmax(z[ix])]
            yield [net,extra,ind,a,b,g,z[idx],f[idx]/1e6,z[idx]/g]
if __name__=='__main__':
    save('impedance','net extra7 shared_nH from_MHz to_MHz target_mohm max_mohm at_MHz ratio',[row for extra in (0,1) for ind in (.03,.1,.3) for row in case(extra,ind)])
