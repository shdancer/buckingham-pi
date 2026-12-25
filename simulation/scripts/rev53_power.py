from rev53 import *
def fault():
    rows=[]
    for rail in ['USB','SYS']:
        ls=[f'{rail} high side short; cut at OV + lag','Vdc dc 0 PWL(0 5.223 1u 5.223 1.01u 12)', '.model ctl sw(ron=1u roff=1e12 vt=.5 vh=.01)']
        cfg=[]
        for l,raw,r in itertools.product([4.7,1],[20,45],([12.2,20] if rail=='USB' else [28.2,45])):
            bulk,cer,esr=(376,10,20) if rail=='USB' else (1128,80,20/3)
            x=str(len(cfg));cfg.append([l,raw,r])
            ls.extend([f'Rd{x} dc n{x} .1',f'L{x} n{x} raw{x} {l}u',f'Cin{x} raw{x} 0 {raw}u',f'R{x} raw{x} s{x} {r}m',f'S{x} s{x} o{x} ctl{x} 0 ctl',f'Vctl{x} ctl{x} 0 1',f'Rcer{x} o{x} m{x} .003',f'Cout{x} m{x} 0 {cer}u',f'Rload{x} o{x} 0 100k',f'Rex{x} o{x} c{x} {esr}m',f'Cex{x} c{x} 0 {bulk}u'])
        txt='\n'.join(ls+['.options method=gear reltol=1e-5','.tran 2n 100u 0 2n','.end',''])
        d=run(rail+'-on',txt)
        trip,lag=(5.522,1) if rail=='USB' else (5.491,1.2)
        for delay in [lag,5]:
            wave=txt; cuts=[]
            for i,row in enumerate(cfg):
                t=edge(d,'raw'+str(i),trip)*1e3+delay
                cuts.append(t)
                wave=change(wave,[(f'Vctl{i} ctl{i} 0 1\n',f'Vctl{i} ctl{i} 0 PWL(0 1 {t}u 1 {t+.001}u 0)\n')])
            res=run(rail+'-'+str(delay),wave)
            for i,(l,raw,r) in enumerate(cfg):
                t=cuts[i]
                y=res[f'v(raw{i})']
                rows.append([rail,l,raw,r,trip,delay,t-1,max(res[f'v(o{i})']),max(y),sample(res,f'i(l{i})',t/1e3),max(res[f'i(l{i})']),max(y)/4.48])
    save('fault','rail L_uH raw_uF R_mohm trip_V lag_us cut_us protected_V raw_peak_V IL_cut_A IL_peak_A OVpin_V',rows)
    for rail in ['USB','SYS']:
        for lag in [1 if rail=='USB' else 1.2,5]:
            print(rail,lag,[(l,*(round(max(row[k] for row in rows if row[0]==rail and row[5]==lag and row[1]==l),4) for k in [7,8,10])) for l in [4.7,1]])

def rail():
    rows=[]
    for v,common,extra in itertools.product([4.977,5.1,5.223],[.0122,.020],[0,.005,.010]):
        tag=f'power-{v}-{common}-{extra}'
        # dV/dt follower with clipping. Device current below 1.9 V unverified.
        # Secondary ports use the same board-adjusted TI library as before.
        txt=(base/'usb-typ.cir').read_text()
        txt=txt[txt.index('.include'):].split('Vsource')[0]+txt[txt.index('R4608'):txt.index('Xu0')]+txt[txt.index('Rf0'):txt.index('Ii1')]+txt[txt.index('Ii1'):txt.index('.options')]
        txt=re.sub(r'(?m)^Ii[0123] .*$', '',txt)
        txt=f'''53 page ports, startup then load
Vsource inp 0 {v}
Rwire inp raw {max(extra,.00001)}
Vra ra 0 PWL(0 0 1m 0 9.16m 6)
Bcommon raw bus i=min(4.02833,max(0,(min(v(ra),v(raw))-v(bus))/{common}))
C5302 bus 0 23.5u
R5303 bus b 20m
C5303 b 0 470u
Ven en 0 PWL(0 0 11m 0 11.01m 1.8)
Vaa aa 0 PWL(0 0 11m 0 31.4m 6)
Ba1 bus o0 i=min(1.111,max(0,(min(v(aa),v(bus))-v(o0))/.045))
Vcc cc 0 PWL(0 0 34m 0 37m 6)
Bc bus typec i=min(1.111,max(0,(min(v(cc),v(bus))-v(typec))/.045))
Ctypec typec 0 4.9u
Rbleed typec 0 4782.61
Ii0 o0 0 PWL(0 0 40m 0 40.1m .9)
Ii1 o1 0 PWL(0 0 40m 0 40.1m .5)
Ii2 o2 0 PWL(0 0 40m 0 40.1m .5)
Ihd o3 0 PWL(0 0 40m 0 40.1m .055)
Iddc bus 0 PWL(0 0 40m 0 40.1m .02)
Ic typec 0 PWL(0 0 40m 0 40.1m .9)
Ivconn bus 0 PWL(0 0 43m 0 43.1m .6)
'''+txt+'''.options method=gear reltol=.0003 itl4=200
.save v(bus) i(Vsource) v(o0) v(o1) v(o2) v(o3) v(typec) v(oc1) v(oc2) v(oc3)
.tran 2u 46m 0 2u
.end
'''
        if not legacy:
            from fixed53 import update_ports
            txt=update_ports(txt)
        d=run(tag,txt,True)
        for time,load in [(42,2.875),(45,3.475)]:
            bus=v-load*(common+extra)
            row=[v,common,extra,load,bus,bus-.9*.045,bus-.5*.135,bus-.9*.125,bus-.075*.165,*[sample(d,n,time) for n in ['bus','o0','o1','o2','o3','typec']],-sample(d,'i(vsource)',time),edge(d,'bus',.9*v),edge(d,'o0',.9*v),-min(d['i(vsource)'][d['time']<.010]),-min(d['i(vsource)'][(d['time']>.010)&(d['time']<.033)])]
            rows.append(row)
            assert abs(row[9]-row[4])<.003,(tag,row)
        save('rails','Vraw common_R share_R load_A calc_bus calc_A1_C calc_A23 calc_C80m calc_HD30m bus A1 A2 A3 HDMI C Iraw tbus90_ms tA190_ms peak_pre10_A peak_Astart_A',rows)
def power():
    rows=[]
    for a in (3.475,4.801,3.510):
        for eff in (.80,.85):
            for sys in (3.5,3.8):
                main=(sys*5.223+3*3.391)/(11*eff)
                aux=(a*5.223+3*3.377)/(11*eff)
                rows.append([a,sys,eff,main,aux,main+aux,a*a*.02])
    save('budget','demand_A sys_A efficiency main_A aux_A total_A loss5301_W',rows)
if __name__=='__main__':power();fault();rail()
