# Buckingham Pi A0 仿真归档

归档保留正式网表、对应 BOM、量测表和关键波形。电压与时序均为指定激励下的局部电路结果。设计改版前先核对输入指纹，实际波形与模型的适用边界见各版报告。

| 版本 | 正式输入 | 设计记录 | 复核材料 |
|---|---|---|---|
| 45 页 · 961 位号 | [网表](../../netlists/A0/45/source.json) · [BOM](../../netlists/A0/45/bom.csv) | `203f764` · [电源保护](../../a0-45.md) · [时序及接口](../../core-45.md) | [保护波形](45/protection.svg) · [时序波形](45/core.svg) · [量测表](45/metrics.csv) |
| 52 页 · 1,090 位号 | [网表](../../netlists/A0/52/source.json) · [BOM](../../netlists/A0/52/bom.csv) | 中间版本，按 SHA-256 定位 · [改版报告](../../rev52.md) | [逐项变化](52/diff.csv) · [测试清单](52/runs.csv) |
| 52 页交叉复核 | 与上一行相同 | [模型纠错及适用范围](../../cross52.md) | [普通负载](cross52/normal_load.csv) · [电荷注入](cross52/charge.csv) · [双求解器对照](cross52/compare.csv) |
| 53 页 · 1,123 位号 | [网表](../../netlists/A0/53/source.json) · [BOM](../../netlists/A0/53/bom.csv) | `d224fc0` · [复测报告](../../rev53.md) | [变更](53/changes.csv) · [112 份测试](53/runs.csv) · [32 个峰值](53/compare.csv) |

**历史结果的使用范围**　52 页原始表中，过压后向对端输出 339 mA 的旧结论已撤回。判断依据见[门限及反向阻断复核](../../cross52.md)。53 页 U5301 采用 TPS259480L，交叉复核目录中的 TPS25981 预选算例只供追溯。

![过压恢复、单点故障与网口掉电](53/summary.svg)

[波形采样点](53/traces.csv)列出源网表、节点、时间单位和零点偏移。折线按电压插值误差 0.5 mV 精简，保留各条曲线的整体极值。45 页两张图按图形坐标精简。定量比较使用对应量测表，不能从图中读取最短可检脉宽。图表生成见 [plot_archive.py](../../scripts/plot_archive.py)，重新绘图需本地原始波形及 45 页原图。历史 repeat.csv 的摘要对应当时的完整文件，图像精简后以归档清单为准。

## 核对归档

在仓库根目录执行以下命令。默认只读，用 Python 标准库核对[归档清单](manifest.json)内的文件摘要与各版位号、引脚和网络数量。

```sh
python3 -B simulation/scripts/archive_a0.py
```

[原厂文件索引](../../models/manifest.csv)以 `simulation/models/vendor/` 为起点，包含版本或原厂下载包编号、来源入口、相对路径和 SHA-256。原厂网页可能更新，实际版本以摘要为准。三星需在 WebLib 按具体型号、温度、偏压和模型类型选择。异厂或不同后缀的对照模型标为 `reference-only`。仓库不含原厂库、转换副本、第三方手册或完整求解数据。

## 从新克隆复跑 53 页历史版

当前修正版及补测请看[最新记录](../../recheck.md)。

需要 Python 3.10+、NumPy、支持 XSPICE 和 PSpice 兼容模式的 ngspice。原记录使用 ngspice 47。只需一份外部库，从 [TI SLVM425](https://www.ti.com/lit/zip/SLVM425) 对应的 SLVM425B 压缩包提取 `tps2553_trans.lib`，放在 `simulation/models/vendor/TI/TPS2553/tps2553_trans.lib`。文件用于 A2、A3 与 HDMI 对照。准备脚本核对原文件摘要后，调用原适配函数生成本地副本。

```sh
python3 -B simulation/scripts/archive_a0.py --prepare-53
BP_REPLAY_53=1 python3 -B simulation/scripts/run_rev53.py
```

第一条命令从快照恢复本地输入，生成 25 份 Type-C 与一份 USB 基线网表，不覆盖内容不同的已有输入。第二条会重写本机 `simulation/results/rev53/` 的运行输出。加 `--lt` 可在原 Mac LTspice 环境重做双求解器核对。只检查本地已生成的 ngspice 结果用 `BP_REPLAY_53=1 python3 -B simulation/scripts/run_rev53.py --check`。旧版的全套厂商库和运行输出不参与这条复跑路径。

已在只含待提交文件的干净目录中校验这条路径。补入经哈希验证的 TPS2553 原厂库后，26 份依赖网表与旧版一致，112 份 ngspice 网表运行完成。另用 LTspice 核对 32 个峰值。生成的 14 份结果 CSV（含差异表与双求解器对照，不含 BOM 和绘图采样点）在本机与归档逐字节一致。

## 复查历史版本

- `python3 -B simulation/scripts/archive_a0.py --restore` 将三版输入、45 页位号表及本地厂商文件校验清单恢复到原脚本读取的位置。若需要核对全部 194 个外部文件，另加 `--check-vendor`。
- 45 页保护用例对应 `203f764` 的工程和 BOM。原始嘉立创导出波形仅保存在本地。[45 页第二轮](../../core-45.md)与 [52 页复测](../../rev52.md)还需按原记录准备完整外部库及上一轮生成的测试电路。52 页没有对应的独立设计提交，保留了该次正式导出和 BOM。
- SHA-256 用于检查文件是否变化。归档没有包含所有外部软件、温度参数和实物寄生，不能据此判定硬件符合性。
