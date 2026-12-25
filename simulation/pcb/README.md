# A0 PCB 仿真准备

原理图基线为 [53 页 RC 版](../io53-rc.md)，网表 d646145f，BOM fb9b5b44。第一次只读检查的 PCB1.epcb2 指纹为 3f2cf36539f1，只有 DOCHEAD 和 META。设计会话中未保存的几何不在本次检查范围内。下列数值来自封装表、设计约束和理想化夹具，实际 PCB 的布线、压降、眼图和温升均待验证。

## 在布线过程中使用

1. **叠层和布局确定时**　从实际订单记录叠层编号、各层用途与厚度、成品铜厚、介质厚度和 Dk/Df 对应频率、阻焊、蚀刻补偿、孔径和孔铜。用[嘉立创阻抗计算器](https://jlcpcb.com/pcb-impedance-calculator)按参考层、同层铜间距、线宽和线距核算，记录板厂承诺范围和自行扫描的公差。H1R6 模板数据仅供比较。先检查 DDR 扇出、近端电容电流环、连续地、参考层切换、回流孔和电源颈缩。
2. **DDR 和高速接口成组布完时**　对保存的副本提取端点间路径，合并串联器件前后两段。分别保留板线、用到的过孔段、串件和封装内长度，检查过孔残桩、平面开槽、绕线自耦合、相邻干扰线、连接器和 ESD 分支。对 Type-C 的两种方向分别核查。不要直接把[左侧网络面板](https://prodocs.lceda.cn/cn/pcb/side-panel-left-net/)的导线总长当作点到点长度。若用[时间等长](https://prodocs.lceda.cn/cn/pcb/design-time-equal-length/)导入引脚数据，先确认单位与版本，不能再重复加封装。
3. **主要铺铜完成时**　以重铺后的铜皮、挖空、热焊盘、孔铜和地回流求电阻网络，做满载、热态、单故障压降与每个过孔电流分配。优先 U1302 → U5301 → U2604 → J2201、J1201 → DC_BUS、SYS_5V → PMIC、U3702 → 双网及 Hub、SSD、UFS。电阻、铜耗和热边界分开报告。再将板上提取的频变阻抗或 R/L 更新到原 ngspice 电源保护模型，复测启动、负载阶跃、过压、反灌、掉电与重试。
4. **走线基本完成时**　留存同版 PCB 文件、原理图及 PCB 网表、DRC、飞线统计、叠层和[ODB++ v8](https://prodocs.lceda.cn/cn/pcb/export-odb-plus-plus/)，另存 Gerber 与钻孔交叉核对。各次结果绑定版本及模型指纹。设计规则检查、静态网络一致性、仿真和实测单独记录。没有材料参数或完整回流几何时仅报告灵敏度。

## 本地运行

从仓库根目录运行，依赖 Python 3.10+、openpyxl、NumPy 和 ngspice 47。工具不连接运行中的编辑器。工作簿为本地 reference/hardware/RK3576_Package_PinLength_V1.0.xlsx，按球号读取第 03 页的 µm 列，同时校验 mil 列。输入来源与版本见[本地资料索引](../../reference/README.md)和[瑞芯微资料镜像](https://github.com/hqnicolas/RK3576-hardware-design)。

~~~sh
python3 -B simulation/pcb/paths.py
python3 -B simulation/pcb/test_paths.py
python3 -B simulation/pcb/bench.py
~~~

[路径工具](paths.py)默认只读 design/Buckingham-Pi/pcb/PCB1.epcb2，可用 --pcb 指向另存的副本。在 simulation/results/pcb/ 下按 PCB 哈希前缀保存 inventory.json、paths.csv、skew.csv、geometry.csv 和 measurement-template.csv。原始求解、封装长度及导出物留在本地。参考 EasyEDA Format v1.5.0 的 PCB、LINE、ARC、VIA 定义。读取单 PCB 的普通保存记录，按 ticket 和 client 选择当前版本，处理删除。只支持带网络的铜层直线、DOT 圆弧和过孔清单。未实现焊盘连通图、区域填充、电源网格、中心圆弧、协作撤销或自动路径提取，需与实际导出复核。

- 已按当前网表建立 167 条路径，含 68 条 LPDDR4X 直连、87 条跨串件路径。126 项相对比较中 115 项有 U1 侧数据与限值，余下 11 项为 Hub 下行和网口 MDI，需另核器件约束。UFS_REF_SRC 缺 U1 封装长度，留空。长度比较暂以 P 线作为时钟和选通参考，未计对端封装与不同介质传播速度。
- 在副本中填写 measurement-template.csv，只保留已复核的行。planar_mil 是该路径不含过孔与器件的端点间走线，used_via_mil 是实际经过的垂直长度，series_mil 是可确认的串件等效长度。无串件时填 0，未知不填整行。通过 --measured 传入副本，自动核对 PCB 哈希。正差表示 A 侧较长。within_screen 只表示这项长度初筛在限值内。实际时序需按各段传播延迟重算，并复查对间长度、间距和整条通道。
- 例如 LP4X_DQS1P_B 与 N 的 U1 封装差为 +33.00 mil，LP4X_DQS0P_B 与 N 为 +16.75 mil，PCIe0 REFCLK 为 −26.00 mil。保留补偿空间，根据封装和过孔重新算，不能将表中差值直接当成蛇形线长度。

## 关键目标

依据本地 RK3576 硬件设计指南 V1.1 第 144 页、表 3-19、3-21 至 3-23、3-25、3-26、3-31、3-38。阻抗目标均按 ±10% 初筛，具体叠层和量产公差待确认。

| 通道 | 目标阻抗 | 长度检查 |
|---|---|---|
| LPDDR4X | DQ/DMI 45 Ω，地址控制 50 Ω，DQS/CLK 差分 90 Ω | 对内 ≤5 mil，字节内相对 DQS、地址控制相对 CLK ≤90 mil，DQS 相对 CLK ≤230 mil |
| PCIe0 | 数据差分 85 Ω，参考时钟差分 100 Ω | 对内分别 <6、<12 mil，长度 <6 in |
| UFS、HDMI | 差分 100 Ω | 对内 <6 mil，对间分别 <100、<480 mil，长度 <4 in |
| USB 3、USB 2 | 差分 90 Ω | 对内分别 <6、<20 mil，长度 <6 in |
| RGMII、SD/SDIO | 单端 50 Ω | 按收发组对相应时钟 <120 mil，长度分别 <5、<4 in |

电源完整性按表 3-7 至 3-15，从负载球附近的电源与地端口看入，分 0.1–1、1–30、30–100 MHz 检查。CPU 大核为 25/35/110 mΩ，LPDDR4X 颗粒 VDD2、VDDQ 均为 30/30/40 mΩ。沿用[九组前期扫描](../core-45.md)的目标，换用本版装配与偏压降额，重提取安装、公共回路和 R1702 两侧耦合。不能沿用第 45 页版的等效电感和电容数量判定通过。

## 已跑的 24 组参考电路

[bench.py](bench.py)用 ngspice 扫描，另外以传输线解析式及直流回路方程校验。输出在 simulation/results/pcb/bench。它们用于检查方法和找布局敏感项。

- **Type-C 压降。** 按[端口预算](../../docs/port-protection-a0.md)取 4.977 V、总电流 3.475 A、C 口 0.9 A、公共开关 20 mΩ、支路开关 45 mΩ、触点回路 80 mΩ。若按 4.75 V 筛查，可供铜路与其他误差分配 45 mV。把两段各自的回流计入，电阻单位 mΩ 时，压降为 3.475 × R公共 + 0.9 × R支路，单位 mV。20 组中两段各 10 mΩ 时约 4.75125 V，支路改为 15 mΩ 时约 4.74675 V。未计温升、负载阶跃与纹波。地平面存在多路互阻时要直接求各端口电位。
- **USB-A 高速 ESD。** [Nexperia 表 6](https://assets.nexperia.com/documents/data-sheet/PESD5V5C1BL.pdf)给 D2401–04 的器件 0 V、1 MHz 典型 0.245 pF，最大 0.30 pF。布线表 3-26 给出 I/O 对地 ≤0.20 pF，另有 Type-C 正文 0.30 pF。请标记为待核对项。D2201/02、D3301/02 的 ESD73034D-ES 本地 Rev.1.5 表 4 对地最大 0.20 pF。4 组 AC 夹具假设完全对称的 90 Ω 差分线，奇模每支 45 Ω，两段无损线时延假设 180/30 ps，单处并联常数电容。2.5 GHz 时 0.20/0.30 pF 的回波损耗约 23.0/19.5 dB，插入损耗约 0.022/0.049 dB。MHz 级电容值外推无法代替 GHz 封装、焊盘、接地孔或完整通道模型，不能判眼图失败。

## 求解工具边界

- 嘉立创负责网络、层叠、DRC、等长和几何导出。[专业版电路仿真说明](https://prodocs.lceda.cn/cn/simulation/introduction/)说明 IBIS 不能直接输入。Mac 已有 ngspice，可建立[传输线与分布参数电路](https://ngspice.sourceforge.io/docs/ngspice-46-manual.pdf#page=124)。需要从实际布线取得参数。
- 过孔换层、BGA 逃线、连接器与 ESD 局部结构可考虑 [openEMS 端口模型](https://docs.openems.de/en/latest/concepts/ports.html)，逐端口激励并做网格收敛和参考面校验。本机尚未安装，未验证从 ODB++ 自动转换。全板电源平面可用经验证的网格求解，或有授权时用 [SIwave DC IR](https://ansyshelp.ansys.com/public/Views/Secured/Electronics/v242/en/Subsystems/SIwave/Content/ComputingDCSimulations.htm) 交叉核对。
- 本地 reference 暂未找到 .ibs 或 .sNp 文件。缺少匹配的驱动、接收、封装和连接器模型时，先交付拓扑、回流、阻抗、串扰及反射的条件分析。眼图、训练、EMI、温升和并发性能仍需相应模型与样板验证。
