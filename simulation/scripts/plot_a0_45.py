"""Plot the actual EDA exports and local ngspice discharge traces, no resimulation."""
from pathlib import Path
from html import escape
import numpy as np
from run_a0_45 import OUT, eda

lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="1050" viewBox="0 0 1120 1050">',
         '<rect width="1120" height="1050" fill="#f4f6f9"/>',
         '<g font-family="PingFang SC,Microsoft YaHei,sans-serif" fill="#132943">']


def label(x,y,t,size=15,ink='#162e48',anchor='start',bold=False):
    lines.append(f'<text x="{x}" y="{y}" fill="{ink}" font-size="{size}" text-anchor="{anchor}" font-weight="{600 if bold else 400}">{escape(t)}</text>')


def graph(top, title, note, x, xmax, xtick, ymin, ymax, ticks, curves, limits=()):
    lines.append(f'<rect x="26" y="{top}" width="1068" height="296" rx="14" fill="white"/>')
    label(52,top+32,title,19,bold=True)
    label(52,top+57,note,14,'#445970')
    X = lambda t: 92 + 955*t/xmax
    Y = lambda v: top+249 - (v-ymin)/(ymax-ymin)*148
    for val in ticks:
        lines.append(f'<path d="M92 {Y(val)} h955" stroke="#dfe7ef"/>')
        label(81,Y(val)+5,str(val),13,'#546c85','end')
    for v in range(0,xmax+1,xtick):
        label(X(v),top+273,str(v),13,'#546c85','middle')
    for val,word in limits:
        lines.append(f'<path d="M92 {Y(val)} h955" stroke="#be3b3e" stroke-dasharray="5 4"/>')
        label(1045,Y(val)-4,word,12,'#a83941','end')
    for i,(name, data, color) in enumerate(curves):
        pos = 96+i*310
        lines.append(f'<path d="M{pos} {top+81} h26" stroke="{color}" stroke-width="3"/>')
        label(pos+33,top+86,name,14,color)
        pts = ' '.join(f'{a:.2f},{b:.2f}' for a,b in zip(X(x),Y(data)) if 91.9<=a<=1047.1)
        lines.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2.4" stroke-linejoin="round"/>')

blue,green,red='#1962a0','#007c70','#c14c31'
label(32,41,'Buckingham Pi    /    A0 电源保护筛查',27,bold=True)
label(33,68,'45 页修订版    ·    嘉立创 NGspice 与本机 ngspice 47    ·    以下均为指定激励下的等效模型波形',15,'#48617a')
d = eda('surge')
graph(86,'01   SYS_5V 后端注入    ·    电压 / V，时间 / µs',
      '嘉立创导出。12 A 峰值、300 µC，起点 5.491 V 的两条曲线仅计聚合物电容，单颗取 376 µF。',
      d['time']*1e6,80,10,5.1,6.62,[5.2,5.5,6,6.5],
      [('标称容量，起点 5.223 V',d['v(nominal)'],blue),('两颗，起点 5.491 V',d['v(late)'],green),('一颗，起点 5.491 V',d['v(single)'],red)],
      [(6,'U3702 绝对上限'),(6.5,'PMIC 绝对上限')])
d = eda('typec')
graph(394,'02   Type-C 许可与对端电流    ·    时间 / ms',
      '嘉立创导出。18–20 ms 接入能吸电的 5.0 V 对端，回路 0.2 Ω。正电流从板端流出。5、23、33 ms 有外加泄放。',
      d['time']*1e3,46,2,-.35,5.45,[0,1,2,3,4,5],
      [('VBUS / V',d['v(vbus)'],blue),('C_GATE / V',d['v(gate)'],green),('对端电流 / 100 mA',(d['v(cable)']-d['v(peer)'])/.0199,red)])
h, raw = (OUT/'bias.raw').read_bytes().split(b'Binary:\n')
keys = [s.split()[1] for s in h.decode().split('Variables:\n')[1].splitlines()]
d = dict(zip(keys,np.frombuffer(raw,dtype='d').reshape((-1,len(keys))).T))
graph(702,'03   U3702 两种偏置接法    ·    电压 / V，时间 / ms',
      '本机 ngspice。10 ms 撤 EN，11–12 ms 撤 IO_PRE。偏置不足时停止主动放电，未计体二极管和外部负载。',
      d['time']*1e3,22,2,-.12,3.6,[0,1,2,3],
      [('IO_PRE_3V3',d['v(io)'],blue),('原接法输出，设 1.19 ms',d['v(existing)'],green),('改接后输出，假设 2.15 ms',d['v(tied)'],red)])
label(34,1027,'仅用于筛查风险。限值线不代表实测裕量，改接方案尚未写回原理图。',14,'#495d75')
lines.append('</g></svg>')
(OUT/'summary.svg').write_text('\n'.join(lines))
