"""Export compact A0 waveforms. Full-precision metrics stay in separate CSVs."""
import csv
import re
from pathlib import Path

import numpy as np
from core_util import SIM, readraw

ROOT = SIM / 'reports/A0'
RESULT = SIM / 'results'


def thin(x, y, tolerance):
    """Keep the endpoints and extrema. Bound vertical error on monotone time axes."""
    keep = {0, len(x) - 1, int(y.argmax()), int(y.argmin())}
    pending = list(zip(sorted(keep), sorted(keep)[1:]))
    while pending:
        i, j = pending.pop()
        if j <= i + 1:
            continue
        if x[i] == x[j]:
            keep.update([i + int(y[i:j+1].argmin()), i + int(y[i:j+1].argmax())])
            continue
        line = y[i] + (y[j] - y[i]) * (x[i+1:j] - x[i]) / (x[j] - x[i])
        err = abs(y[i+1:j] - line)
        k = int(err.argmax())
        if err[k] > tolerance:
            mid = i + 1 + k
            keep.add(mid)
            pending.extend([(i, mid), (mid, j)])
    return sorted(keep)


def compact(match):
    pts = match[1].split()
    x, y = np.array([p.split(',') for p in pts], dtype=float).T
    return 'points="' + ' '.join(pts[i] for i in thin(x, y, .1)) + '"'


def plot():
    for folder, name in [('core-45', 'core'), ('a0-45', 'protection')]:
        src = (RESULT / folder / 'summary.svg').read_text(encoding='utf-8')
        (ROOT / '45' / (name + '.svg')).write_text(
            re.sub(r'points="([^"]+)"', compact, src), encoding='utf-8')

    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1016" viewBox="0 0 1080 1016">',
           '<title>Buckingham Pi A0 · Type-C、前级故障和网口供电</title>',
           '<rect width="1080" height="1016" fill="#f1f5f8"/>',
           '<g font-family="PingFang SC,Microsoft YaHei,sans-serif">']
    table = []
    blue, teal, orange = '#255aa5', '#047468', '#bf4719'

    def label(x, y, text, size=15, color='#21354b', weight=400, anchor='start'):
        svg.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" '
                   f'fill="{color}" font-weight="{weight}">{text}</text>')

    def panel(n, title, note, unit, xticks, yticks, series):
        top = 88 + n * 304
        svg.append(f'<rect x="22" y="{top}" width="1036" height="288" rx="10" fill="white"/>')
        label(48, top + 32, title, 20, weight=600)
        label(48, top + 58, note, 15)
        def X(t):
            return 100 + 860 * (t-xticks[0]) / (xticks[-1]-xticks[0])
        def Y(v):
            return top + 245 - 137 * (v-yticks[0]) / (yticks[-1]-yticks[0])
        for value in yticks:
            svg.append(f'<path d="M100 {Y(value)}h860" stroke="#d8e2ea"/>')
            label(85, Y(value)+5, str(value), 14, anchor='end')
        for tick in xticks:
            label(X(tick), top+270, str(tick), 14, anchor='middle')
        label(990, top+270, unit)
        label(58, top+94, 'V', 13, weight=600)
        for i, (name, file, key, offset, color) in enumerate(series):
            d = readraw(RESULT / (file + '.raw'))['time']
            t = d['time'] * (1e3 if unit == 'ms' else 1e6) - offset
            valid = (t >= xticks[0]) & (t <= xticks[-1])
            x, y = t[valid], d[f'v({key})'][valid]
            if min(y) < yticks[0]-.001 or max(y) > yticks[-1]+.001:
                raise ValueError((file, min(y), max(y)))
            ix = thin(x, y, .0005)
            for k in ix:
                table.append([n+1,file,key,unit,offset,f'{x[k]:.10g}',f'{y[k]:.10g}'])
            coords = ' '.join(f'{X(x[k]):.2f},{Y(y[k]):.2f}' for k in ix)
            svg.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="2.6" stroke-linejoin="round"/>')
            label(102+i*300, top+89, name, 15, color, 600)

    label(30, 40, 'Buckingham Pi  /  A0    保护与掉电波形', 26, weight=600)
    label(31, 67, '局部电路仿真   ·   每张图独立计时   ·   图中数值为给定激励下的模型结果')
    panel(0,'01   Type-C 过压恢复时的 VBUS','40 ms 起输入从 5.1 V 升至 5.8 V，再经 4.7 V 回到 5.1 V。请求保持高，负载 10.4 Ω。','ms',
          [38,40,42,44,46,48,50],[0,2,4,6],
          [('52 页   自动恢复','cross52/loaded-mid-0.5','vbus',0,orange),
           ('53 页   检出后保持关断','rev53/tc-mid-20-100-3-1p-1.8','vbus',0,teal)])
    panel(1,'02   前级高侧短路后的受保护节点','53 页，12 V 故障源，4.7 µH，RAW 取 20 µF。两路分别测试，采用较晚门限和典型开断延迟。','µs',
          [0,4,8,12,16,20,24],[5.2,5.3,5.4,5.5],
          [('USB_5V   12.2 mΩ','rev53/USB-1','o0',1,blue),
           ('SYS_5V   28.2 mΩ','rev53/SYS-1.2','o0',1,teal)])
    panel(2,'03   网口掉电时的残压与复位','53 页，撤使能为零时刻。保持侧 4.8 µF、10 µA，QOD 丢失，假设复位钳位延后 20 µs，无外部回供。','ms',
          [0,10,20,30,40,50,60,70,80,90,100],[0,1,2,3,3.5],
          [('VCC_3V3_S0','rev53/keep-abrupt','s',10,blue),
           ('LAN_KEEP','rev53/keep-abrupt','keep',10,teal),
           ('PHY0_RST_L','rev53/keep-abrupt','rst',10,orange)])
    svg.append('</g></svg>')
    (ROOT / '53/summary.svg').write_text('\n'.join(svg)+'\n', encoding='utf-8')
    with (ROOT / '53/traces.csv').open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['panel','source','node','unit','time_origin','relative_time','voltage_V'])
        w.writerows(table)


if __name__ == '__main__':
    plot()
