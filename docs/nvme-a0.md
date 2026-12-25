# A0 第 27、28 页 NVMe

当前 50 页候选的 AUX_EN、USB 分路和 Type-C 使能见[接线与复测记录](power-simplification-a0.md)。

2026-12-25 · 按[规格](../spec/README.md)预留一个 M.2 M-Key 插槽，先评估 2280 与 2242。资料、器件手册及校验值见本地 `reference/components/NV-A0/`。原理图初稿，机械、时序和最大负载尚未验证。

## 第 27 页 PCIe0

RK3576 PinOut V1.0、《硬件设计指南》V1.1 图 2-43、表 2-25/26、EVB1 LP4X V1.2 第 17、33 页、Baicai V5 第 8、19 页及 ArmSoM Sige5 V1.3 第 20 页交叉对照。保留 EVB1 的 PHY0 近球去耦，原 PCIe 无线改为 SSD。R2703、R2704 改由第 42 页 `PHY_0V85`、`PHY_1V8` 供电，0.85 V 与 OTG1 共用，1.8 V 与 OTG1 和 HDMI 共用。见[供电复核](power-review-a0.md)。PCIe0 为 RC，独占 Combo PHY0，不用 SATA0。PCIe1 与 OTG1 的分配不变。

| U1 球位 | J2701 触点 | 连接 |
| --- | --- | --- |
| P29 / P28 | 49 / 47 | 主机发送 P/N，C2701、C2702 各串 100 nF 0201。按《指南》表 2-25 选值，Sige5 的 220 nF 只作对照 |
| R28 / R29 | 43 / 41 | 主机接收 P/N，直连 |
| 1N22 / 1N23 | 55 / 53 | 100 MHz REFCLK P/N，由 U1 输出，直连 |
| A19 | 50 | GPIO2_B4 控制 PERST#，U2701 A 到 B，默认下拉 |
| 1A17 | 52 | PCIE0_CLKREQN_M0，U2702 B 到 A |
| 2F11 / 2F12 | — | 0.85 V / 1.8 V 模拟电源，各串 0.1 Ω，近球 1 µF / 100 nF，按各 100 mA 峰值复核，交流扰动分别低于 20 / 50 mV |

PET/PER 依主机方向标注。[EKF 8423 Ed.9.1](https://ekf.com/media/s/s80/s80_ti.pdf) 第 20–21 页按模块方向，49/47 为模块接收。插座第 54 脚仅上拉至 SSD 电源并引测点，不作整板唤醒。9 个供电脚、14 个地脚及两焊耳已连接。未用三条通道和保留功能共 35 个触点有意悬空。M 缺口 59–66 不设触点。VCCIO4 用 1.8 V，SSD 侧用 3.3 V，按 [TI SCES515N](https://www.ti.com/lit/ds/symlink/sn74lvc1t45.pdf) 表 4-1 各用一只 SN74LVC1T45 固定方向，禁止由主机驱动 CLKREQ#。

布线前依据《指南》表 3-21 核数据 85 Ω、时钟 100 Ω 差分阻抗及 ±10% 条件，分别检查对内 6 mil 和 12 mil 约束、封装延时、长度、过孔和回流。高速网不引测点。

## 第 28 页 电源及机械

- 第 43 页 `DC_AUX` 经 TMI3255S（C2985065）独立降压，R2801 取第 13 页 `AUX_EN`，由 `VCC_3V3_S0` 和 U4301 的 PG 共同控制。按 V0.1 表 1，39 kΩ / 8.66 kΩ、20 pF、3.3 µH，输出约 3.302 V。C1880498 电感 6 A 有效值、8.5 A 饱和。输入 12 V、600 kHz 时纹波约 1.21 A 峰峰值。Vishay C844901 分流器 10 mΩ，3 A 时降 30 mV。反馈取自分流器前，实测插槽电压、冷启动峰值、动态降压、残压与热裕量。
- SSD 按 3 A 评估，标称约 9.9 W，3.377 V 高端约 10.13 W。与 U1302 共用 DC_AUX。按[高并发预算](power-budget-a0.md)，辅路输出合计 28.28 W，11 V、85% 时输入约 3.02 A。确认 SSD 启动峰值和 USB 同时插入时的最低电压，复核辅路 PG 撤销和整机重启。
- [TE 1-2199230-5](https://www.lcsc.com/product-detail/C590854.html) 按 2199230 B3 第 2、3 页重建 67 触点、两焊耳和两个定位孔。MH2801、MH2802 只表示接地通孔，暂按 M2 螺钉、Ø2.3 mm 孔，两孔相距 38 mm。先按实际卡长选择一根螺柱。须复核插入基准、板底净高、卡背元件、未用短卡孔及散热器，尚未确定 PCB 坐标。

## 固件和验收

**CLKREQ# 高阻窗口**　U2702 由 B 向 A 传输。SSD_3V3 失电而 VCC_1V8_S0 仍在时，若 A 端高阻，R2707 的 47 kΩ 与 U1.1A17 默认 10–50 kΩ 下拉分压仅约 0.316–0.928 V，无法可靠表示释放。启动、热复位及恢复时，在允许时钟门控前确认 GPIO2_B2 已撤下拉，核对两侧独立掉电时的高阻、注入和电平。测 R2702 两侧、插座 52 脚、PERST# 和 REFCLK。掉电期间禁止据此线启动链路。

Linux 6.1 本地 `rk3576-pinctrl.dtsi` 的 `pcie0m0_pins` 为 2B2 功能 11，使用 `pcfg_pull_up`。参考 `rk3576-evb1.dtsi` 第 448 行的默认组仅选 `wifi_poweren_gpio`，需明确选中并读回实际 CLKREQ# 配置。EVB1 启用 `combphy0_ps` 与 `pcie0`，2B4 控制复位。需去掉 AP6275P 电源绑定及跳过恢复扫描的假设，绑定实际 SSD 供电，复核 GPIO 逻辑极性。U-Boot 和 Linux 均须在电源和参考时钟稳定后再释放 PERST#，时序参照 [TI SNLA415](https://www.ti.com/lit/an/snla415/snla415.pdf) 第 4 页及实际 SSD 要求。BootROM 不直启 NVMe。尚未修改软件或验证实板。冷启动、热重启和休眠恢复测枚举及 Gen2 ×1，按规格用 fio 文件负载与 Wi-Fi、USB、双网并发测试。
