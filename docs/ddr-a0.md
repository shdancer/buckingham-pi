# A0 单颗 LPDDR4X 设计核对

2026-12-24 · [整板规格](../spec/README.md) · [原理图审阅](schematic-a0.md)

**U3 暂以 8 GB 的 K4UCE3Q4AB-MGCL 建图。2 GB 的 5 个 NC 仍是共板疑点。** 目标为同一块板和同一份启动固件支持 2、4、8 GB 自动识别。图中 4266 MT/s 为目标速率，未验证实频。候选仅用于设计核对，未批准采购或替料。

## 连接与依据

以 RK3576 PinOut V1.0 的 PinOut List Part A 和《RK3576 硬件设计指南》V1.1 §2.1.7.1–6 为准，核对 AIoT REF V1.1 第 13、29 页与 EVB1 LP4X V1.2 第 12、24 页。手册位于本地 `reference/`，颗粒资料及校验值见 `reference/components/DDR-A0/`。

| 图页 | 实现 | 复核要点 |
| --- | --- | --- |
| 14、15 | A、B 两个 x16 通道分别直连。每通道含 16 DQ、2 DMI、2 对 DQS、6 CA、1 对 CK、2 CS 和 2 CKE | 按原序逐根接线，不交换 DQ 或 CA。P 对 t，N 对 c。U1 端的 A0–5 对应 U3 的 CA0–5 |
| 16 | U1 的 1U5 到 U3 的 T11，复位电容 C1603 预留 1 nF 不装。U3 的 G2、T2 接 VDD2 | 两颗 MGCL 手册 §4.2 注 2 允许 ODT_CA 接 VDD2 或 VSS，按《指南》§2.1.7.3 选 VDD2 |
| 16 | U1 的 1R6、1J6 经 R1603、R1605 分别到 `VDDQ_DDR_S0`。U3 的 A5、A8 经 R1604、R1606 分别到 `VDDQ_DRAM_S0` | 4 只均为独立 240 Ω ±1%。R1702 将两个 VDDQ 网络相连。禁止误装为 LPDDR4 的 1.1 V 方案 |
| 16 | U1 的 2C3 取 NLDO2，2D2 经 R1601 取 PLDO1。C1601、C1602 各 1 µF 返回 2C2 | 按 AIoT 第 13 页，2C2 在芯片内接地。预留到 GND 的 R1602 默认不装 |
| 16、17 | BUCK10 供 PHY 数字核心，目标 0.85 V。BUCK8 经 R1701 供 VDD1，BUCK9 供 VDD2 并经 R1607 供 U1 的 2B2，BUCK6 供 DQ、CK 及颗粒 VDDQ | 启动时检查 PHY 数字核心 → CKE → DQ。颗粒按 VDD1 1.8 V → VDD2 1.1 V → VDDQ 0.61 V 测量。自刷新需保持 VDD1、VDD2 与 CKE 供电，按《指南》§2.1.7.2 检查 VDDQ 关断时刻 |

### 逐料差异

按三星手册 §3.0、§4.1–4.4 复核。三份资料均列 10 × 15 mm、200 球、两个 x16 通道，标称高度 0.90 ± 0.10 mm。

| 候选 | 资料 | 逐球核对结果 |
| --- | --- | --- |
| 8 GB K4UCE3Q4AB-MGCL | [Rev. 1.0，2022-04](https://atta.szlcsc.com/upload/public/pdf/source/20240712/8AC4BC41411C4EF4EE479FDBAB3EB4C0.pdf#page=10)，立创 C29073172 | 64 Gb QDP，U3 的 200 球按此定义。A5、A8 为 ZQ0、ZQ1 |
| 4 GB K4UBE3D4AA-MGCL | [Rev. 1.1，2020-09](https://datasheet.lcsc.com/datasheet/pdf/da896db89de0743f02279d75d326f161.pdf?productCode=C2920257#page=10)，立创 C2920257 | 32 Gb DDP，200 球定义与 8 GB 版一致。早期估价的 K4UBE3D4AA-MGCR 仍缺已核实的正式球位表 |
| 2 GB K4U6E3S4AA-MGCR | [Target Rev. 0.0，2019-10](https://14469692.s21i.faiusr.com/61/ABUIABA9GAAg7-DMqgYovsK-wwY.pdf#page=10) | 16 Gb 单片。H4/R4 对应 CS，J4/P4 对应 CKE，A5 对应 ZQ。另有下表 5 个 NC。文档标注 PC 4266Mbps System Only，需另核适用性 |

| U3 球位 | 4、8 GB MGCL 功能 | A0 已接位置 | 2 GB 目标版 |
| --- | --- | --- | --- |
| H3、R3 | CS1_A、CS1_B | U1 的 1T4、1K4 | NC |
| J5、P5 | CKE1_A、CKE1_B | U1 的 1N5、1M3 | NC |
| A8 | ZQ1 | R1606 到颗粒 VDDQ | NC |

**2 GB 暂不装配。** 目标版 §4.2 将上述 5 球列为 NC，§4.3 仅写明 “No Connect”。全文未找到明确允许 PCB 接线或施加驱动电压的说明。R1606 不装只能断开 A8 的上拉，其他 4 球仍连到 U1 输出。封板前要取得对应料号和修订的量产手册或厂商确认，逐球确认能否接线、容许电压、上电与训练期间的驱动限制。若要求悬空，须先复核隔离方案及其对其他容量信号完整性的影响，再决定能否沿用本图。仅靠软件关闭第二组片选无法证明符合 NC 要求。

## 去耦与封装

- 参照 EVB1 第 12 页，U1 的数字核心和 DQ/CK 各用 100 nF × 1、1 µF × 2、10 µF × 1、22 µF × 2。CKE 独立 1 µF。要复核封装背面的近端去耦、PLL 回流与两只 PHY ZQ 电阻位置。
- 参照 EVB1 第 24 页，R1701 两侧各有 10 µF，负载侧另有 8 只 100 nF。VDD2 和颗粒 VDDQ 各有 22 µF × 1、10 µF × 2、1 µF × 2，另分别配 10 和 14 只 100 nF。以上为标称值，待核偏压降额、容差、纹波、跳线电流和最差压降。
- U3 按顶视 A1 左上绘制，列距 0.80 mm、行距 0.65 mm，6 和 7 列、L 和 M 行无球。对照用户提供的 `ProPrj_RK3576_public_2026-12-24.epro2` 两个器件库封装，通用 LPDDR4_200P 校正 0.0125 mm 原点偏移后，200 个球心均符合标称。K4FBE3D4HM-MGCJ 封装旋转对齐后最大单轴差约 0.0001 mm。两库铜盘直径分别约 0.30、0.28 mm，A0 暂用 0.28 mm。这里只对照几何，铜盘、阻焊、钢网及可制造性仍待确认。
- RK3576 DDR Template List V1.1、H1R6 V1.1 核心板说明的 24 × 34 mm、六层、1.6 mm 及 2133 MHz 仿真结果只适用于原模板。本轮未导入 DSN 或 BRD 做完整网表比对，未进行 PCB 布局布线。布局前需复核 H1R6 器件与去耦对应关系、实际叠层、回流、封装内长度和等长约束。

## 检查边界

独立静态检查核对了 U1 的 97 个 Part A 球、U3 的 200 个唯一球号与焊盘。两通道共 68 个直连网络，每网各含 U1、U3 一个端点。U3 有 8 个 VDD1、24 个 VDD2、20 个 VDDQ 和 58 个 VSS，另有两只 ODT_CA 接 VDD2。整板 ERC 和实际导出网表以项目审阅记录为准。

- U1 的 LPDDR5 专用 WCK 和 A6 共 10 球按 EVB1 第 12 页悬空。U3 的 A1、A2、A11、A12、B1、B12、G11、K5、K8、N5、N8、AA1、AA12、AB1、AB2、AB11、AB12 共 17 个 DNU 均不接线。
- 仍需对照《指南》§2.1.7.6 指向的 Rockchip DDR 支持列表和实际 DDR 初始化固件版本。三档各用同一份启动固件，检查冷启动与复位、通道与 Rank 训练、识别容量、实频、自刷新恢复、内存压力和带宽，再叠加显示与双网并发负载。未覆盖的装配组合保留未验证状态。
