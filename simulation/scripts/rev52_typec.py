"""Type-C analog front-end + sampled permissions. Supervisors driven by specified events."""
from rev52 import *
def src(n,val=1.8,points=()):
    points=list(points)
    if not points:return f'V{n} {n} 0 {val}\n'
    t=0;sig=f'V{n} {n} 0 PWL(0 {val}'
    for time,new in points:
        assert time>t
        sig+=f' {time}m {val} {time+.0001}m {new}'
        t=time+.0001;val=new
    return sig+')\n'
def case_text(name,td=20):
    base=template('typec')
    # Independent C_RAIL_OK timer applied at the open drain pin of U4601..03.
    txt=base[:base.index('V18 vdd')]+base[base.index('R2304'):base.index('XU4504')]+base[base.index('R4507'):base.index('Vusb usb')]+base[base.index('R2606'):base.index('* First prepowered')]
    txt+='''R2202 vbus 0 10k
R4701 cc1 m1 510k
R4702 m1 0 120k
C4701 m1 0 220p
R4703 cc2 m2 510k
R4704 m2 0 120k
C4702 m2 0 220p
R4705 vdd rl 100k
R4706 rl 0 2.2k
R4707 vdd rh 47k
R4708 rh 0 10k
X4701 m1 rl both vdd 0 BP_TLV9021
X4702 m2 rl both vdd 0 BP_TLV9021
X4703 m1 rh h1 vdd 0 BP_TLV9021
X4704 m2 rh h2 vdd 0 BP_TLV9021
R4709 both vdd 10k
R4710 h1 vdd 10k
R4711 h2 vdd 10k
Xmin both lok vdd 0 BP_LVC17
Xhi1 h1 hi1 vdd 0 BP_LVC17
Xhi2 h2 hi2 vdd 0 BP_LVC17
Bxor one 0 v=((v(hi1)>.9)!=(v(hi2)>.9) ? v(vdd) : 0)
R4611 s3 rail 12k
R4612 rail 0 56k
Srail rail 0 inhibit 0 sw1
.model sw1 sw(ron=10 roff=1e12 vt=.5 vh=.05)
Bkill kill 0 v=(v(rail)<1.4 ? v(s3) : 0)
S4601 gate 0 kill 0 sw1
Xpg rail pg vdd 0 BP_LVC17
Xpower pg rst flt power vdd 0 BP_LVC11
Xvalid power lok one valid vdd 0 BP_LVC11
Binv nb 0 v=v(vdd)-v(buf)
Xidle valid nb ok idle vdd 0 BP_LVC11
R4801 idle ar 10k
C4801 ar 0 100n
Xac ar clk vdd 0 BP_LVC17
X4806 clk vdd valid armed vdd 0 BP_LVC74
X4504 buf valid armed clr vdd 0 BP_LVC11
X4505 ck ok clr latch vdd 0 BP_LVC74
R4509 latch gate 2.2k
Sflt oc 0 fault 0 sw1
Splug vbus cable plug 0 connector
.model connector sw(ron=1m roff=1e12 vt=.5 vh=.05)
Rcable cable peer 199m
Rload vbus 0 1meg
'''
    c1=.408;c2=3.3;c1events=[];c2events=[]
    plug=0;attach=[];request=[(32,1.8)];rst=[];bad=[];usb=[];oc=[];s0=[];inhibit=[(td,0)]
    if name=='reverse':c1,c2=c2,c1
    if name=='Ra':c2=.08
    if name=='Vconn':c2=.08;c2events=[(35,5)];request+=[(38,0),(42,1.8)]
    if name=='noCC':c1=3.3
    if name=='pre':plug=1
    if name in ('unplug','simultaneous','nochange','gap5us'):
        if name!='nochange':c1events=[(40,3.3)]
        attach=[({'unplug':42,'simultaneous':40,'nochange':40,'gap5us':40.005}[name],1)]
    if name=='stale':request=[(1,1.8),(35,0),(39,1.8)]
    if name=='brief':request=[(32,1.8),(32.2,0)]
    if name=='glitch':c1events=[(40,3.3),(40.005,.408)]
    if name=='reset':rst=[(40,0),(41,1.8)]
    if name=='Cflt':oc=[(40,1),(40.2,0)]
    if name in ('Aflt','brown','S0off','S3sense','shortDip','shortSeen'):
        if name=='Aflt':bad=[(40.00015,1),(40.2+td,0)]
        if name in ('brown','shortSeen','shortDip'):
            t=40.005 if name.startswith('short') else 41
            usb=[(40,0),(t,5.1)]
            if name!='shortDip':bad=[(40.002 if name.startswith('short') else 40.020,1),(t+td,0)]
        if name=='S0off':s0=[(40,0),(41,3.3)];bad=[(40.00015,1),(41+td,0)]
        if name=='S3sense':bad=[(40.02,1),(41+td,0)]
    if name=='OV':usb=[(40,5.8),(41,5.1)]
    if name in ('Cflt','brown','reset','Aflt','S0off','S3sense'):
        request+=[(100,0),(108,1.8)]
    if name=='unpowered':c1=c2=0;plug=1
    off=name=='unpowered'
    for n,v,pts in [('vdd',1.8,[]),('s0',3.3,s0),('s3',3.3,[]),('cc1',c1,c1events),('cc2',c2,c2events),('req',0,request),('inhibit',1,inhibit+bad),('reset',1.8,rst),('fault',0,oc),('usb',5.1,usb)]:
        txt+=src(n,0 if off else v,[] if off else pts)
    txt+=src('plug',plug,attach)+src('peer',5)
    txt+=""".save v(gate) v(armed) v(valid) v(vbus) v(ok) v(buf) v(rail) v(ar) v(clk) v(oc) v(clr) v(ck) i(Vpeer) i(Vusb)
.options method=gear reltol=.0001
.tran 3u 116m 0 3u
.end
"""
    return txt

def case(name,td=20):
    d=run('tc-'+name+'-'+str(td),case_text(name,td))
    def peak(n,t1,t2):
        x=d['time']*1e3
        return max(d[n][(x>=t1)&(x<t2)])
    row=[name,td,edge(d,'gate',1.2),edge(d,'gate',1.2,39,True),sample(d,'gate',39),sample(d,'gate',75),sample(d,'gate',114),sample(d,'vbus',39),sample(d,'vbus',75),sample(d,'vbus',114),peak('i(vpeer)',39,44),sample(d,'i(vpeer)',43),sample(d,'i(vpeer)',75),sample(d,'armed',75),sample(d,'valid',75)]
    print(name,td,np.round(row[2:],5),flush=True)
    return row
if __name__=='__main__':
    rows=[]
    for tag in 'normal reverse noCC Ra Vconn pre unplug simultaneous gap5us nochange stale brief glitch reset Cflt Aflt brown S0off S3sense shortDip shortSeen OV unpowered'.split()+['normal','normal']:
        rows.append(case(tag,20 if len(rows)<23 else (12 if len(rows)==23 else 28)))
        save('typec','case delay_ms gate_on_ms gate_off_ms gate39 gate75 gate114 bus39 bus75 bus114 pc_peak_A pc43_A pc75_A armed75 valid75',rows)
