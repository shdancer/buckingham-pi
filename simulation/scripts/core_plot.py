"""Small evidence sheet for A0 transient and polarity checks."""
from core_util import *
from html import escape
out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1160 785" width="1160" height="785"><rect width="1160" height="785" fill="#f2f5f9"/><g font-family="PingFang SC, sans-serif" fill="#173447">']
def label(x,y,s,size=14,w=400,fill='#173447',anchor='start'):
    out.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{w}" fill="{fill}" text-anchor="{anchor}">{escape(s)}</text>')
label(32,42,'A0  /  45 页基线    ·    局部波形与模型核对',25,600)
label(32,71,'竖轴为电压 V，横轴为时间 ms。各图的激励单独设定，不能按同一时间轴拼接。',15)
def panel(k,title,sub,ts,te,vm,traces):
    x=26+561*(k%2);y=92+338*(k//2)
    out.append(f'<rect x="{x}" y="{y}" rx="12" width="544" height="322" fill="white"/>')
    label(x+20,y+32,title,18,600);label(x+20,y+57,sub,13)
    a=x+52;b=y+106
    for j in range(5):
        q=b+172-j*43
        out.append(f'<path d="M{a} {q}h461" stroke="#dce3ec"/>')
        label(a-7,q+4,f'{vm*j/4:g}',12,400,'#526470','end')
        label(a+j*115,q+j*43+21,f'{ts+(te-ts)*j/4:g}',12,400,'#526470','middle')
    for j,(name,src,n) in enumerate(traces):
        c=['#3563ae','#d04630','#00836c','#9664a6'][j]
        label(x+20+j*128,y+85,name,13,600,c)
        t=np.linspace(ts,te,1201)
        d=readraw(OUT/(src+'.raw'))['time']
        u=np.interp(t,d['time']*1000,d[f'v({n})'])
        pts=' '.join(f'{a+(i/1200)*461:.2f},{b+172-172*max(0,p)/vm:.2f}' for i,p in enumerate(u))
        out.append(f'<polyline points="{pts}" stroke="{c}" stroke-width="2.1" fill="none"/>')
panel(0,'01   TPS2553 使能修复前后','同一网表，EN 从 0 升至 3 V。旧模型误判使能，仅用于诊断。',0,6,6,[('EN','diagnostics/fixed-ports-typ','en'),('旧模型 A1','diagnostics/prior-ports-typ','o0'),('修复后 A1','diagnostics/fixed-ports-typ','o0')])
panel(1,'02   PHY 模拟供电掉电','TI 模型，输入从 21 ms 起用 0.1 ms 归零，观察两路输出残压。',17,25,2.4,[('IN','down-ti21','pre'),('1.8 V 输出','down-ti21','out18'),('0.85 V 输出','down-ti21','out85')])
panel(2,'03   无线快速重插','BUCK8 保持，VBAT 断开 5 ms。快放仅为候选电路。',14,24,3.6,[('VBAT','sw-off5','b4'),('VDDIO 原图','sw-off5','w'),('VDDIO 快放','sw-alt5','w')])
panel(3,'04   UFS 典型启动','外部斜坡 0.3 ms，TI 开关模型。未模拟颗粒或协议。',2.8,5.6,3.6,[('IO 1.2 V','sw-typ','io'),('VCCQ2','sw-typ','q'),('VCC','sw-typ','cc')])
(OUT/'summary.svg').write_text(''.join(out)+'</g></svg>')
