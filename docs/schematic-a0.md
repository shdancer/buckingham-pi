# A0 原理图索引与历史审阅

[当前 51 页工程](../design/Buckingham-Pi/Buckingham-Pi.eprj3)沿用图号 01–45、49–54。相对 [50 页电源精简稿](power-simplification-a0.md)，修订 01、22、23、26、27、28、45、53 页，增加 54 Fault Recovery。两次重开严格 ERC 均为 0 错误、0 警告。1088 位号，3907 个编号引脚，668 个有名网络，993 颗拟装。

| 图号 | 当前接线 |
| --- | --- |
| 12、13、28、43 | 主路 DC_READY 和辅路 AUX_EN 分离。USB 与 SSD 降压器均受 S0 及辅路 PG 控制 |
| 22、23、26、45、53、54 | 保留 HUSB311 和预带电采样。A1、C 分别取 USB_RAW，U5303 供其余 USB_5V 负载。U5401、U5402 与 U5303 PG 共用 C_PATH_OK |
| 27、28、54 | U5403 检查插槽供电，U5404 联合主机请求和系统复位控制 PERST#。U5405 分别整形两路监测信号 |

[本版接线与实测清单](recovery-a0.md) · [网表](../simulation/netlists/A0/51-window/source.json) · [BOM](parts-a0.csv) · [ERC 商城对码](erc-match-a0.csv) · [仿真结果](../simulation/window51.md)

## 53 页基线记录

下文对应 [R6 中保留的 53 页工程](../design/pcb-a0-local/r6/A0-Route/A0-Route.eprj3)，仅供回查。

2026-12-25 · [嘉立创 EDA 专业版工程](../design/pcb-a0-local/r6/A0-Route/A0-Route.eprj3) · [整板规格](../spec/README.md)

**草图，不能投板。** 第 01 页是功能框图，第 02 至 53 页为电气连接和未用引脚记录。符号、器件和候选封装随图页保存在工程内。PCB 和面板仍为空白。下列电压、选料和启动配置均为本轮设计值，需求以规格中已确认的内容为准。

| 图页 | 本轮画到哪里 | 主要依据 |
| --- | --- | --- |
| 01 System | DC 供电路径、图页索引、恢复顺序与外设分区 | RK3576 Hardware Design Guide V1.1 §2.2.1.2、图 2-53、2-54，下称《指南》 |
| 02 PMIC Control | RK806S-5、I²C1、VDC、复位与电源键、测试点 | 《指南》§2.1.2、§2.2.3.3，RK806S Datasheet V1.5 §2.5–2.7，EVB1 LP4X V1.2 第 11、21、42 页 |
| 03 Core Bucks | 大小核、NPU、GPU、逻辑电源与反馈 | 《指南》图 2-52、2-54，EVB1 第 21 页 |
| 04 Memory and IO Bucks | 3.3 V、1.8 V、DDR 的 VDD2、VDDQ 与 PHY 电源 | 《指南》§2.1.7.5、§2.2.4.2，EVB1 第 5、21 页 |
| 05 LDO | PLDO1–5、NLDO1–5 的输入、输出与测点，PLDO6 在 02 页 | 《指南》§2.2.3–4，EVB1 第 21–22 页 |
| 06 Clock Boot Debug | 24 MHz、PMU、启动分压、Maskrom 键、UART0 与局部去耦 | 《指南》§2.1.1、§2.1.4–6、表 2-22，AIoT REF V1.1 第 12 页，EVB1 第 11、42 页 |
| 07 microSD | SDMMC0、卡检测、卡电源开关、串阻和保护 | 《指南》§2.3.1.1，EVB1 第 13、27 页，[SGM2590D Rev.A.4](https://www.sg-micro.com/rect/assets/28859410-24d5-43f6-8723-76d4c3a5d0e7/SGM2590_SGM2590D.pdf) 第 3–4、8–9、11 页 |
| 08 Pre-regulators | 两路 TMI3112H 和 EXT_EN | EVB1 第 22 页，RK806S V1.5 第 23–25、32 页，TMI3112H V1.1 第 3–4、10、12 页 |
| 09 Core Power | 32 个核心电源球和五组去耦 | 《指南》§2.2.2.5–9，EVB1 第 10、21 页，PinOut V1.0 S |
| 10、11 Ground | 数字地 163 球，模拟地 102 球 | PinOut V1.0 T、U、V，RK3576 Datasheet V1.6 §2.6 |
| 12 DC Input | XT30PW-M、总熔断器、TVS、主路电子保险丝 | EVB1 第 20 页，Baicai V5 第 18 页，[DC 设计与额定值](dc-a0.md) |
| 13 5V Rails | 系统与 USB 两路 5.10 V 降压、双路 PG 联锁 | EVB1 第 20 页，TMI3255S V0.1 第 3–8 页，[并发功率估算](power-budget-a0.md) |
| 14、15 LPDDR4X | 每个 x16 通道分为两个字节组和命令、地址、时钟组 | 《指南》§2.1.7，EVB1 第 12、24 页，[DDR 逐球核查](ddr-a0.md) |
| 16、17 DDR PHY、DRAM Power | 复位、ZQ、ODT_CA、PLL、三个颗粒电源与地 | AIoT 第 13、29 页，三星各容量手册 §4.1–4.4 |
| 18 UFS Link | 双通道、1.2 V 控制域、26 MHz 与 PHY 供电 | 《指南》§2.1.9，EVB1 第 13、26 页，Baicai V5 第 4、14 页 |
| 19、20 UFS Supplies、Ball Map | 颗粒供电、使能、地和保留球 | [美光工业级双容量核查](ufs-a0.md)，TPS22918 ZHCSEX3A 第 3–6、13–17、20、26 页 |
| 21–26 USB | OTG0 Type-C、TCPC、OTG1、三只 A 口、Hub、分路限流 | [USB 与接口核查](interfaces-a0.md)，AIoT 第 15、24、27 页，《指南》表 2-23 |
| 27、28 NVMe | PCIe0 Gen2 ×1、M-Key、控制电平转换和独立 3.3 V | [SSD 插槽与供电](nvme-a0.md)，EVB1 第 17、33 页 |
| 29–32 Ethernet | 两路 RGMII M0、时钟、独立复位、PHY、磁性 RJ45 | [双千兆](ethernet-a0.md)，EVB1 第 35、36 页 |
| 33、34 HDMI | TMDS 输出、匹配、DDC、HPD、CEC 与保护 | [HPD 和 CEC](hdmi-control-a0.md)，AIoT 第 43 页，《指南》§2.3.8.1 |
| 35、36 无线 | AP6275S、SDIO、UART4、供电、时钟和两路天线 | [接线与启动约束](interfaces-a0.md)，AMPAK Rev.2.7 §§5、7、8.1 |
| 37 IO Rails | 两路接口电源、六个 VCCIO 域 | [电源时序](io-rails-a0.md)，EVB1 第 22 页 |
| 38、39 Expansion | 1.8 V 和 3.3 V 双排接口，52 根信号 | [逐脚对照](expansion-a0.csv)，PinOut V1.0 |
| 40、41 Status、NC | 两颗 LED、测试点、空闲 GPIO、ADC 与 MIPI | PinOut V1.0 未用引脚处理表 |
| 42 Analog Rails | U4201、U4202 分担 PCIe0、OTG1 与 HDMI，独立 PG 与测点 | 《指南》正文第 30–32、43、46 页，TI SBVS282A §§5.5、6.3.7、7.1 |
| 43 DC Aux | 第二路电子保险丝，DC_AUX 供 USB 和 SSD，与第 12 页共用 DC_READY | [入口保护与预算](power-budget-a0.md)，TI SLVSFC9C §§6、7.3、8.2 |
| 44 System Protection | SYS_RAW 至 SYS_5V 过压切断、斜率控制、储能和测点 | [系统保护](system-protection-a0.md)，EVB1 第 21 页、AIoT 第 22 页 |
| 45 USB Safeguards | Type-C 源请求取样、带电检测、复位和故障联锁 | [接口保护](port-protection-a0.md)，HUSB311 Rev.2.6、TI SLVSFC9C 表 7-3 |
| 46 Port Supervisors | USB 与两个待机轨的监测、A 口发出告警时切除 C 口 | [门限与恢复](protection-revision-a0.md)，TI SBVS050K |
| 47 CC Monitor | 正反插 CC 电平筛查 | HUSB311BLA Rev.2.6 表 2，TLV9021 ZHCSLH0F |
| 48 Source Permit | 请求低电平预备、异步清零和重新授权 | [端口供电](port-protection-a0.md) |
| 49 IO Discharge | U3702 同源偏置监测、S0 泄放、[CEC 栅极控制](hdmi-control-a0.md) | TI SLVSDD0B、SBVS050K |
| 50 PHY Hold | U4201/02 输入隔离、级联禁止和泄放 | TI SLVSEZ8A §8.3.2、SBVS282A §5.1 |
| 51 IO Supervisors | 无线和接口 1.8 V 启动允许 | TI SBVS050K、ZHCSEX3A |
| 52 LAN Reset | 双网共用失电检测、LAN_KEEP 与独立开漏保持 | RTL8211F Rev.1.4 §§7.17、9.3 |
| 53 USB Supply | USB_RAW 至 USB_5V 公共保护、AUX 反馈与清零 | [许可与复测](protection-revision-a0.md)，TI SLVSGT9D §§5–8、SLVSFC9C 表 7-3、7-4 |

**本轮重点**　第 29、31 页更改 [MDIO 上拉](ethernet-a0.md)，第 34、49 页修订 [HPD 与 CEC 掉电隔离](hdmi-control-a0.md)。[45 页至 53 页的保护和时序变更](protection-revision-a0.md)包含 USB 公共保护、A1 开关改型、CC 电平联锁、接口偏置与掉电泄放、模拟电源隔离、核心补容和双网复位。保留 HUSB311 与原控制脚。正常高并发按约 6.07 A 初评，告警前的故障组合仍可能过载。D202、U4401 与储能能否将 PMIC 峰值压在 6.5 V 以下仍须实测。

**前次复核**　见[整板供电复核](power-review-a0.md)和[上下电、复位与测试顺序](sequence-review-a0.md)。原 NLDO4 与 PLDO1 按各支路峰值加总会超过 500 mA，已将两套 Combo 的 0.85 V、1.8 V 及 HDMI 的 1.8 V 分流到第 42 页。OTG0 和 UFS 的模拟电源保留在 U2。原控制器不变。两个千兆网口各用一颗 25 MHz 晶体。Hub 增加开漏复位，Type-C 源端默认关闭。

本地资料索引在 `reference/README.md`。另对照 Baicai RK3576 V5 第 2、12、23 页的主控、供电和按键，V1 第 13 页的卡接口，以及 ArmSoM Sige5 V1.3 第 3、23 页、Radxa ROCK 4D V1.12 第 28 页的调试和恢复电路。V5 取消了 TF，且保留 eMMC。整板按本项目要求保留 microSD 和独立 USB 下载，原 eMMC 复用组留作扩展。参考板均未在本项目实测。

## 关键连接与取舍

- **上电与复位**　暂按插头端稳压 12 V ±3% / 10 A、短路关断或打嗝保护评估。J1201 经 F1201 后分给 U1201、U4301，分别输出 DC_BUS、DC_AUX。前者供 U1301、U3701，后者供 U1302、U2801。两路 PG 都释放才允许 U1301 输出 `SYS_RAW`，经 U4401 到 `SYS_5V`。U801、U802 供 `PRE_PLDO_2V34`、`PRE_NLDO_1V15`。U1302 输出 `USB_RAW`，经 U5301 到 `USB_5V`，经独立开关接四个端口，另供 HDMI 限流、DDC 和 VCONN 输入。VCCA 不得晚于其他 PMIC 电源。用 EXT_EN 使能预稳压，需确认 100 ms 内 VCCA、VCC1、VCC2 均超过 3 V，PLDO 输入最差条件仍不低于 2.0 V。最后一路电源稳定至少 1 ms 后才释放 RESET_L。W28 和 U2.40 各配 100 nF，合计标称 200 nF，全网含容差须小于 300 nF。测 VDC 脉宽、快速重插、长按关机和看门狗复位。
- **PMIC 与 DDR**　按 AIoT 第 12 页，PMUIO0、I²C1 及复位上拉使用 BUCK8 的 1.8 V。PLDO6 为 PMIC 自身 I/O 供电，需验证两路同时序及断电反灌。FB5、FB6、FB9 按 0.5 V 基准分压得到约 0.75、0.61、1.10 V。LPDDR4X 的 VDD1、VDD2、VDDQ 依次对应时槽 3、4、7，CKE 供电取 1.1 V。按实际料号核实电感饱和电流、DCR、MLCC 偏压降额，LDO 输出按 4.7 µF 初选，工作点有效容量须达到 2.2 µF。
- **启动和调试**　A25 上拉 10 kΩ、下拉 23.2 kΩ，按表 2-22 选 Config 8，顺序为 UFS → SDMMC0 → USB。SW601 通过 100 Ω 拉低 ADC0，ADC1 独立保留 10 kΩ 上拉与 TP602。ADC 上拉按 AIoT 第 12 页接 PLDO2，与《指南》§2.3.2 文字中的 1.8 V 网名有差异，需核对上电采样。UFS 引导仍有效而系统损坏时，需由 U-Boot 主动选卡。J601 为板端 TX、RX、GND，PMUIO1 暂定 3.3 V，目标 1.5 Mbaud、8N1。
- **恢复卡**　1U21 在复位释放前需稳定，插卡拉低选 SDMMC0，高电平选 JTAG。1Y24 只控制卡电源。PLDO5 供 VCCIO1，允许单独切换 I/O 电压。卡座电源固定 3.3 V。U701 暂用 SGM2590DXN5G/TR，输入、输出各 10 µF，4.7 kΩ 按手册式 (1) 估算典型限流约 1.45 A。需测热插拔浪涌、关断放电及 3.3 V 总负载。R712–R716 为预留上拉，默认不装。

## 从参考板到 A0

**预稳压**　Baicai V5 第 12 页采用 SY8089AABC，EVB1 第 22 页采用两颗 TMI3112H。第 08 页沿用 EVB1 的芯片与 1 µH 电感。调整两路分压，反馈电阻选 0.1%，C802 取 620 pF。按 [TMI3112H V1.1](https://datasheet.lcsc.com/datasheet/pdf/ab71e63cc3141e4ec50a800d602b6411.pdf?productCode=C2985060#page=4) 第 4 页的 25 °C PWM 反馈基准 0.588–0.612 V，以 `VOUT = VFB × (1 + R上 / R下)` 估算。

| 负载 | 上臂 / 下臂 | 标称 | 静态估算 | 下限余量 |
| --- | --- | --- | --- | --- |
| PLDO1–3、U5001 → U4201/02 | 34.8 kΩ / 12 kΩ | 2.340 V | 2.290–2.390 V | VCC11 裕量约 290 mV，另核隔离器与两只 LDO 的压差 |
| NLDO1–5 | 100 kΩ / 110 kΩ | 1.145 V | 1.121–1.169 V | 按 0.85 V 输出上浮 1% 并留 0.2 V 压差，余约 63 mV |

两路 EN 分别串 10 kΩ，EXT_EN 共用 100 kΩ 下拉。表中未计温漂、纹波、走线压降及瞬态。按[功率表](power-budget-a0.md)给定的两路 11 V、85% 效率、每路 3.5 A 且合计 6.6 A 的验证边界，合计可分配 61.71 W。分支额度不能相互挪用。四口同时进入限流的压力组合超出辅路及合计持续目标。

**核心电源**　按《指南》§2.2.2.5–9 汇总第 03 和 09 页的拟装电容，大核、小核和逻辑电源标称各为 287.2、169.1、170.3 µF。GPU、NPU 主电容分别为 135、207 µF。C945–951 暂装 47 µF，C306–308、C314–315 默认不装。见[偏压估算、环路和启动复测](protection-revision-a0.md)。

**内存与启动存储**　[U3](ddr-a0.md) 按三星 8 GB 建图，4 GB MGCL 的 200 个球位定义一致。2 GB 目标版的 H3、R3、J5、P5、A8 为 NC，外接片选、CKE 和 ZQ 仍须确认。当前不放行 2 GB 装配。[U4](ufs-a0.md) 以美光工业级 32/64 GB 共用的球位表建图，VCC 和 VCCQ2 经独立开关供电，VCCQ 留空。两档实际供货、上电顺序、Boot LU 与共同固件未验证。规格中的三档内存、两档存储目标不变。

## 选料和封装

[商城对照表](../simulation/netlists/A0/53-io-rc/bom.csv) 按嘉立创正式网表分组。1,134 个独立位号中，排除 74 个测点、2 个固定孔和 19 个默认不装件，共 1,039 个拟装位号。270 个位号已在工程填入 87 种立创编号。另有 768 个阻容在表中初选，去重后共 160 种编号。U4 暂停选料，J1201、R403 需复核供货，D202 的整套保护待验证。清单不能直接下单。

- **原有 30 个缺封装位号**　已补齐候选封装和商城编号。D202 采用 ST 1610 推荐焊盘。所有项目封装均需复核可制造性。Y601 和三只按键对照 V5 第 2、23 页，24 MHz 晶体按 12 pF 负载初配两只 18 pF，需实测。
- **电感**　BUCK1–4 先按 [C53285296](https://www.lcsc.com/product-detail/C53285296.html) 240 nH、最大 DCR 8.5 mΩ 评估。BUCK5–10 用 [C5832368](https://www.lcsc.com/product-detail/C5832368.html) 470 nH，预稳压用 [C5832370](https://www.lcsc.com/product-detail/C5832370.html) 1 µH。见 cjiang FTC Rev.10 第 5–6、22 页。核峰值电流、热降额、饱和及负载阶跃。
- **D202 必装，暂选 ST C2969802，见[整套保护](system-protection-a0.md)**　EVB1 第 21 页 D2300 要求工作电压 5.25–6 V、8/20 µs 峰值电流大于 10 A、钳位低于 6.5 V。RK806S V1.5 §3.1 给出 6.5 V 绝对最大值。[立创泰山派 3M 物料表](https://wiki.lckfb.com/zh-hans/tspi-3-rk3576/cost-explanation/bom-20260209.html) 的 U101 列为 JG-SEMI。商城同名 [HXY C52174786](https://www.lcsc.com/product-detail/C52174786.html) 的[手册第 2 页](https://datasheet.lcsc.com/datasheet/pdf/4981f0884bf96881568f65c2f185be57.pdf?productCode=C52174786#page=2) 是 7 V 工作、7.5 V 起击穿、50 A 时钳位 18 V。[另一份选型表第 90 页](https://www.pulsetake.com/uploadfile/file/20230110/1673345281120689.pdf#page=90) 同样为 7 V 工作。不能按同名替代或删除保护。
- **接口**　D201 选 1N5819WS，1 脚为阴极。D203、D204、D601–603、D701–707 初选双向 [PESD5V5C1BLYL](https://www.lcsc.com/product-detail/C18212174.html)，标称测试条件下结电容最大 0.3 pF。J601 采用 2.54 mm 三针。J701 按 [HRO TF-01A](https://www.lcsc.com/product-detail/C91145.html) 的 9 脚检测、10–13 脚外壳接地及两个非金属化定位孔绘制。信号盘宽取图纸 0.70 mm，商城库为 0.60 mm，仍须检查与外壳净距及实物插卡极性。
- **供货**　此次查询 LCSC 商品页时 J1201、R403、U701、Y1801、J2401、J3601/2、J3801、J3901 和 Y3601 未见库存。Y3601 的温稳范围也未满足模组全温要求。按采购时实际渠道复核，替料须重新确认脚序、电气、封装和温度范围。部分阻容编号参照立创泰山派 3M 物料表后逐项核对。

## 本轮检查

已在嘉立创 EDA 专业版 4.1.140 重新打开正式工程并确认 53 页同步。整板 ERC 为 **0 错误、0 警告**。官方 easyeda-format v1.5.0 图元校验和逐页源文件校验均通过。验证副本与正式工程的 53 份图纸逐字节一致，回读的器件、引脚、网络与规则一致。PCB、面板和原理图配置与 45 页基线一致。正式工程回读的 JLCEDA_PRO 原始 JSON 与 [BOM](../simulation/netlists/A0/53-io-rc/bom.csv) 分别按下表识别。

| A0 53 页 I/O 修订 | SHA256 |
| --- | --- |
| 网表 | `d646145f434f16ba40ccce9c637fd93f6a8206c72aa62127d9b02c7d162b218a` |
| BOM | `fb9b5b440c5bbff756752e847b9cb9fcda5d6b522d2588b832e15e525c311f84` |

本轮直接读取导出文件字节。改图前按相同方法回读的网表 `2a8eb7b1` 与[前版存档](../simulation/netlists/A0/53/source.json) `d0bdd1bc` 比较，只有 D601、D3302 的 LCSC Part Name 和 U5002 的 Reset Active Level 三处中文字符编码差异。全部引脚和网络一致。

### 原 7 组器件告警

- 41 页版的 7 组均为 `ATTRMATCHCODE`，前六组各 30 个位号，末组 3 个，共 183 个、58 种立创编号。对照[器件标准化](https://prodocs.lceda.cn/cn/schematic/side-panel-left-device-standardization/)和[器件属性](https://prodocs.lceda.cn/cn/schematic/side-panel-right-property/)，由专业版公共库回读料号对应的厂商、型号、名称表达式、规格与封装名。只补厂商和规格仍有告警，名称表达式和封装对应关系也须一致。不同料号共用的 0402 阻容、2520 电感项目封装按库名分开。保留图上简写字段 `Circuit label`，改值或替料时应同步更新简写和选料表。
- [逐位号核对表](erc-match-a0.csv) 覆盖现有 270 个填号位号，保留原警告分组。相对 45 页版，既有位号中仅 J1201、U2601 和 Q3405 改变封装焊盘，另有元件改值和接线调整。保留原 ERC 规则。
- 87 种填入工程的编号中取得 83 种库焊盘数据，81 种按编号、平移与整 90° 旋转对齐后比较中心坐标。C4403/04/07、C5303、L2801/3701、J3901、Y3601 的 4 种编号未取到公共库几何，按项目候选封装复核。J1201 的 3、4 为独立固定脚。J2201、J3301 的外壳焊盘分别展开为 25–28、20–23，均接地。J3001/3201 转换 P 和 SHIELD 编号。U1201、U2601、U2604、U4301、U4401 的脚 1、4、7、10 各用两个同号铜面组成 L 形，这两个型号的中心不作单矩形比较。
- **同名封装仍为项目候选几何**。最大中心差约 0.363 mm，见 L1301、L1302。U801、U802 约 0.234 mm。焊盘宽高、槽孔、钢网、阻焊及实物方向仍须按制造商图纸复核，不应按名称直接批量覆盖。项目封装描述保留内部型号和复核提示。此轮另按参考电路及选料调整了未填号电容的候选尺寸，C802 改 0603，C1805、C1807、C2108、C2109、C2307–2309、C3401、C3402 改 0201。

### 网表和引脚

- 1,134 个位号、4,057 个引脚记录、687 个有名网络含 GND，无单引脚有名网络。所有位号的符号脚号、项目焊盘编号集合和网表引脚一致。保留 45 页版 961 个位号，新增 173 个，其中 33 个由 52 页版增至 53 页版时加入，11 个为本轮第 49 页 U4902、Q4903、R4907–12、C4903/04 和 TP4901。与改前 53 页比，原有引脚仅 Q3403.1 从 USB_5V 改到 CEC_GATE，新增 CEC_SNS、CEC_CT、CEC_GATE、CEC_TRIP 和 CEC_MR_N。R2921、R3121、R3412 改 1.5 kΩ，Q3405 改 DMG1012T-7。逐针核对旧连接差异及新增保护支路。U1 的 698 球全部出现，U2、U3、U4 分别覆盖 69、200、153 脚。DDR 的 68 条直连、UFS 的 8 条直连和 265 个主控地球保持原结果。
- 回读核查覆盖 OTG0 的双向插头映射、OTG1 与 Hub 下行、四路 VBUS、M.2 数据与时钟、两套 RGMII 到各自 PHY 和 RJ45、HDMI 四对、SDIO、蓝牙流控与 52 根扩展信号。只证明静态连接符合本轮图纸。阻抗、极性实物、器件模型、电源安全、启动和并发性能另验。
- 274 个引脚无网络。较 45 页版新增 J1201.4 固定脚，U4601–03、U5201 的 CT，U4606、U4804、U5202 的 NC，U4806.3 及 U5001.4，共 10 个。U2604.3 AUXOFF 已接 C_AUX。另增加 U2601.3 AUXOFF、U2601.10 和 U5301.10 ITIMER 留空。U2604.10 ITIMER（最短消隐）和 U4505.3 反相输出仍留空。原 95 个包括 U1 的 10 个 LPDDR5 专用球、U2 的 2/3/38/48、U3 的 17 个 DNU、U4 的 63 个保留球和 J1201.3。相对 20 页版，U1 增加 87 个未用球位，包括 1D13、1D18 两个以太网参考时钟，7 个 USB、DP、共享时钟脚，2 个 eARC，17 个 GPIO、7 个模拟测试与输入、52 个 MIPI。另有 J2701 的 35 个触点、J2201 两个 SBU、U2301 和 U2302 各一个 NC、U2501 的 7 个未用引脚、两套网口共 4 个未用引脚、HDMI 座的第 14 脚、USB 与 HDMI 四枚 ESD 阵列共 16 个 NC、无线模块 10 个未用脚。变更芯片后缀、功能或 OTP 后须重审。
- U1 按顶视 A1 左上、0.55、0.60、0.65 mm 球距重建。与参考库标称版对齐，V5 实际封装有 173 个外圈球心偏差，最大单轴约 0.0177 mm。暂用直径 0.245 mm 铜盘。钢网按生产工艺指南 V1.0 §3.2.2 另核。U2 为 68 脚加接地 EP 69。项目内所有封装均需独立复核。

## 投板前的重点

1. [DC 总预算](power-budget-a0.md)与[接口电源](io-rails-a0.md)需要同时覆盖 SSD、双网、USB 和主控。核实电源启停、复位、端口过流、断电反灌和 D202 钳位。
2. 逐料核对 [DDR](ddr-a0.md) 和 [UFS](ufs-a0.md) 共板条件、量产供货与固件兼容性。复核晶体温稳和连接器结构，确认自建封装的几何与引脚方向。
3. 按[接口记录](interfaces-a0.md)核对 U-Boot 和 Linux 的复用、驱动和唤醒，另行验证板厂工艺、叠层与可布性。尚未进行 PCB 布局布线或实板验证。
