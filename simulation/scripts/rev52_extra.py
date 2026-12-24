from rev52 import *
def startup():
    rows=[]
    for i,(slope,c,wait,rmr) in enumerate([(17.34,1581,100,90),(17.34,1208,1000,70),(17.34,1581,5,70),(10,1900,20,90),(25,1208,200,90)]):
        stop=31+slope+wait
        tx=f"""P44 soft start and VDC, nominal D201 clamp assumed 0.3 V
Vrail rail 0 PWL(0 0 1m 0 {1+slope}m 5.1 {30+slope}m 5.1 {31+slope}m 0 {stop}m 0 {stop+slope}m 5.1)
Csys rail 0 {c}u
C203 rail rc 4.7u
Bclamp 0 rc i=max(0,-v(rc)-.30)/5
R203 rc vdc 200k
R204 vdc 0 200k
C204 vdc 0 1n
R4405 rail pgth 27k
R4406 pgth 0 10k
R4407 rail good 22k
R4408 good 0 22k
Sgood good 0 pgth 0 pp
.model pp sw(ron=1e12 roff=100 vt=1.145 vh=.055)
B18 b8 0 v=min(1.8,v(rail))
Bhold held 0 v=2.34
Rmr1 b8 good {rmr}k
Rmr2 held good {rmr}k
.save v(vdc) v(good) v(rail) v(pgth) i(Vrail)
.tran 10u {stop+slope+20}m
.end
"""
        d=run('start-'+str(i),tx)
        ts=d['time']*1000
        row=[slope,c,wait,rmr,max(d['v(vdc)'][ts<stop]),max(d['v(vdc)'][ts>stop]),-min(d['i(vrail)'][ts<slope+1]),sample(d,'good',slope+10),sample(d,'good',stop-1),edge(d,'good',1.64),edge(d,'good',.54,30+slope,True)]
        rows.append(row)
    save('startup','rise_ms C_uF gap_ms MR_kohm VDCfirst_V VDCnext_V charge_A goodHi_V goodLo_V goodRise_ms goodFall_ms',rows)
def moretc():
    rows=[]
    for name in ['OV','shortDip','brown','reset','unplug','nochange','Cflt','S0off','Aflt']:
        txt=(OUT/f'tc-{name}-20.cir').read_text()
        if name not in ('unplug','nochange'):
            tx='Vplug plug 0 PWL(0 0 40.003m 0 40.0031m 1)'
            txt=change(txt,[('Vplug plug 0 0\n',tx+'\n')])
        d=run('peer-'+name,txt)
        rows.append([name,*[sample(d,n,t) for t in [40.5,45,90,114] for n in ('gate','vbus','i(vpeer)')]])
    save('peer','case gate40p5 bus40p5 pc40p5_A gate45 bus45 pc45_A gate90 bus90 pc90_A gate114 bus114 pc114_A',rows)
    rows=[]
    for n in ('normal','unplug','brown','nochange','pre','OV','unpowered'):
        d=readraw(OUT/f'tc-{n}-20.raw')['time']
        rows.append([n,sample(d,'rail',30),sample(d,'gate',38),sample(d,'gate',44),sample(d,'vbus',44)])
    save('rails','case rail30 gate38 gate44 bus44',rows)
def cc():
    rows=[]
    for i,ib in enumerate((64,80,96)):
        txt=f"""CC Rp current source with passive 510/120k sensing
Icc 0 cc {ib}u
Bmax cc 0 i=max(0,v(cc)-3.3)/10
R4701 cc m 510k
R4702 m 0 120k
Rd cc ctrl 5.1k
Vrd ctrl 0 0
.dc Vrd -0.25 3.3 .001
.end
"""
        d=run('cc'+str(i),txt)
        for v in (0,.2,.4,1.65,3.3):
            j=np.argmin(abs(d['v(ctrl)']-v))
            rows.append([ib,v,d['v(cc)'][j],d['v(m)'][j]])
    save('cc','uA offset_V CC_V monitor_V',rows)
def limits():
    rows=[]
    for tag,top,bot,tol in [('USB',100,10,.001),('BUCK4',56,8.66,.01),('BUCK8',34.8,11,.001),('PRE',39.2,10,.001),('LAN',34.8,12,.001)]:
        for e in (-1,0,1):
            up=top*(1+tol*e);down=bot*(1-.001*e)
            fall=.405*(1+.02*e)*(1+up/down)+25e-6*e*up
            rise=fall*(1+.015+.015*e)
            rows.append([tag,e,fall,rise])
    save('supervisors','input corner trip_V release_V',rows)
if __name__=='__main__':startup();limits();cc();moretc()
