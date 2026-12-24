# RK3576 首版资源分配与选型依据

2026-12-24。下文用于检查能否共存，不冻结器件、板框、引脚或验收指标。已确认需求见 [整板需求](../spec/README.md)。本轮只做资料和引脚静态核对，尚未编译设备树或验证实板。

成本表按三块样板举例，实际打样数量和采购阶梯价在下单时核定。

## 整板连接候选

| 功能 | 连接与速率 | 占用、风险及下一项核查 |
| --- | --- | --- |
| 双千兆 | 已定双独立网口，首选 GMAC0、GMAC1 各经 RGMII 接 RTL8211F-CG 和 HR911130C，单口 1 Gbit/s 全双工 | 拟采用两路 M0，各留 MDIO/MDC、25 MHz 输出及独立复位 2B5、3A3。详见下方双千兆选型 |
| HDMI | HDMI TX，与 eDP 共用 PHY，暂按 1 路输出 | CEC、HPD、DDC 占 4C0–4C3，另留 2B0 控制。首选标准 Type-A，先验证 1080p60，目标 4K60，优先支持音频。CEC 和验收细节待确认 |
| Type-C | OTG0 直连，USB 3.2 Gen 1 ×1，5 Gbit/s，保留 D+/D− 下载 | 预留方向、角色检测与 VBUS 控制。DP Alt Mode 可用两条 DP 通道与 USB 3 共存，四条 DP 会占用全部 SuperSpeed 线。首版已有 HDMI，可省 DP |
| Type-A | 已定 3 个 A 口。OTG1 作 Host，1 个 5 Gbit/s，另 2 个 USB 2.0 口 | 与 PCIe1、SATA1 三选一，后两者也会使 OTG1 的 USB 2.0 失效。参考 AIoT 的 SuperSpeed 直连和 USB 2.0 Hub 方案，详见下文 |
| 无线 | 已定 Wi-Fi 6 走 SDIO、蓝牙走 UART。首选 AP6275S，SDMMC1_M0 四线 SDR104 和 UART4_M1 含流控 | 核查模组接口、天线净空、VCCIO3、32.768 kHz 时钟、使能和唤醒。SDMMC0 独立留给恢复卡 |
| 扩展存储 | 已定保留 NVMe。候选为 PCIe0 Gen2 ×1 接 M.2 M-Key，5 GT/s，编码后单向 500 MB/s | 占用 Combo PHY0，排除 SATA0 和 PCIe0 无线。CLKREQ# 先留 2B2、PERST# 留 2B4。优先按 2280 预布局，兼顾 2242。核对 WAKE#、REFCLK、3.3 V 峰值和安装空间。BootROM 不直启 NVMe，需先从受支持介质启动引导程序 |
| 系统存储 | 已定仅布 UFS，32 GB 和 64 GB 共板，具体料号待确认。RK3576 最高支持 UFS 2.0 HS-G3 ×2，每方向约 2 × 5.8 Gbit/s 原始线速 | 独立 M-PHY，4D0 和 4D1 分别作复位和参考时钟，VCCIO7 需 1.2 V。核对两档颗粒的球位、供电、时序、启动 LUN 和烧录支持。原 eMMC 引脚留给扩展 |
| 供电 | 首版仅用独立 DC 输入，首选 12 V 经前级转换，RK806S-5 + 外围电源，I²C1_M0 管理。Type-C 保留数据和救援 | 参考硬件指南 V1.1 图 2-53 至 2-55 和 EVB1 LP4X V1.2 第 5 页，按本板负载重新分配电源。复核 USB 限流、防倒灌、无线、双 PHY 和 SSD 峰值、掉电与散热。适配器功率待核算 |
| 调试与恢复 | UART0_M0，默认 1.5 Mbaud，独立引出 TX、RX、GND。SDMMC0 接 microSD | 已要求电源、复位、Maskrom 按键、电源测试点与状态 LED。建议测试点覆盖输入、主电源、SoC 与 DDR 关键电源并就近留地，指示灯可分电源与系统运行两类，GPIO 待分配 |

USB 标称 5 Gbit/s 经 8b/10b 编码后约 500 MB/s，实际还要扣协议和设备开销。网口可先以 MTU 1500、IPv4、TCP、无转发、每口独立对端、单向测 60 秒为基准，单口约 930–950 Mbit/s 可作调试参考。另测双口同向、反向和双向，转发或 NAT 单列。以上均待实测。

### NVMe 与 SDIO 无线并用

- [SDR104](https://www.sdcard.org/cms/wp-content/uploads/2023/06/SDA_computex2023_Overview.pdf#page=13) 四线单沿按 208 MHz 算为 832 Mbit/s。硬件指南 V1.1 §2.3.1 和 EVB1 默认禁用的 sdio 节点均以 200 MHz 为上限，四线合计 800 Mbit/s（100 MB/s），收发共享。若实际仅跑 100 MHz 或 50 MHz 单沿，上限分别降为 400 或 200 Mbit/s。命令、响应、块间隙、驱动与无线协议还要占用时间。
- [RK3576 EVB1 的 NVMe 测试 §10.2.7](https://blog.armsom.org/articles/111-rockchip-pcie-performance/) 使用三星 980 1 TB、Gen2 ×1、fio 1 MiB Q32T1，顺序读写约 397/391 MB/s。仅供参考，首版是否随板采购 SSD 待确认。
- SDMMC1_M0 使用 1B4–1B7、1C0、1C1，不能再引出 I²C9_M1、SPI1_M0 或 UART3_M2。下方表格用 I²C8_M2 增至 6 路扩展 I²C。PCIe0 给 NVMe，PCIe1 所在的 Combo PHY1 继续给 OTG1。
- 软件适配时需分别核对 U-Boot 和 Linux 的 PCIe0 供电、复位、时钟与 NVMe 支持。Linux 6.1 EVB1 示例将 PCIe0 分配给 AP6275P，不能沿用该模块和 Wi-Fi 使能绑定。需按 SSD 接法改 PCIe0，启用 sdio 并按所选模块配置供电、固件、中断和蓝牙串口。用 USB、NVMe、无线并发负载检查链路和供电。

### Wi-Fi 与蓝牙模块候选

2026-12-24。均为双频贴片组合模块，Wi-Fi 走四线 SDIO 3.0，蓝牙走四线 UART。按每板一片、三板买三片，以下人民币网页标价均为 1 片起订，未核实成交价、批次及对应固件。蓝牙列按下方手册版本，实际功能取决于出货版次、控制器固件与主机协议栈。

| 料号及采购页 | Wi-Fi / 天线 | 最高协商速率 Mbit/s | 蓝牙 | Radxa 上行 / 下行 Mbit/s | 单板 / 三板裸模块（元） |
| --- | --- | ---: | --- | ---: | ---: |
| [AP6256，云汉](https://www.ickey.cn/detail/1003001437266168/ap6256.html) | Wi-Fi 5，1×1，单天线 | 433.3 | 5.2 | 196 / 187 | 37.23 / 111.70 |
| [AP6398S，圣禾堂](https://www.bomman.com/details/2135415184357036033) | Wi-Fi 5，2×2，双天线 | 867 | 5.4 | 336 / 315 | 65.76 / 197.27 |
| [AP6275S，圣禾堂](https://www.bomman.com/details/1933565193251594349) | Wi-Fi 6，2×2，双天线 | 1200 | 5.3 | 234 / 273 | 80.66 / 241.97 |

按原始单价 37.2335、65.7558、80.6554 元计算。按每路双频 FPC 天线及座子估 4–8 元，每板晶体、电感、去耦和匹配等另估 3–6 元。单天线再加 7–14 元/板，双天线加 11–22 元/板。未计运费、贴装、独立稳压器或射频调试。首版优先使用 AP6275S，以获得 Wi-Fi 6 支持。按上述报价比 AP6398S 约多 14.90 元/板、44.70 元/三板。两路天线及外围合计在内约 91.66–102.66 元/板、274.97–307.97 元/三板。实际出货版本与天线料号待确认。

- [Radxa ROCK 5B 测试表](https://wiki.radxa.com/Rock5/hardware/wifi)列 A2、A3、A6s 的吞吐，未注明 TCP/UDP、信道、距离和 SDIO 时钟，不能用一次结果断定型号性能排序。另据 [NXP RN00104 Rev.20 §4.5，页 75–79](https://www.nxp.com/docs/en/release-note/RN00104.pdf#page=75)，不同平台 i.MX8M、9098 系列、SDIO 200 MHz、屏蔽室空口、RT-AX88U、5 GHz 80 MHz、STA、WPA2-AES 下，Wi-Fi 5 TCP 发/收 379/370，Wi-Fi 6 为 381/369 Mbit/s。两组资料均非本板实测。
- 参考 [AP6256 Rev.2.8](https://atta.szlcsc.com/upload/public/pdf/source/20221104/EA54589719738430B1C7759E73873EA4.pdf)、[AP6398S Rev.2.3](https://www.ampak.com.tw/uploads/files/shares/DataSheet/Stamp_Type_2T2R/AP6398S%20datasheet_EN.pdf)、[AP6275S Rev.2.7](https://www.ampak.com.tw/uploads/files/shares/DataSheet/Stamp_Type_2T2R/AP6275S%20datasheet_EN.pdf) 的工作条件、引脚表、时钟和主机接口章节。VBAT 3.3 V 峰值依次为 1、1.2、1.2 A。两款双天线模块均约 15 × 13 mm，24 脚分别为 SDIO_VSEL 和 NC，27–30 脚的 PCM 与电源接法不同，不能直接互换。首选 AP6275S 的 24 脚悬空，VDDIO 接 1.8 V。核对外部 37.4 MHz 晶体、32.768 kHz LPO、内部稳压器外围、两个射频口与蓝牙天线共用方式。
- 按 PinOut V1.0 和 EVB 设备树，SDMMC1_M0 与 UART4_M1（1C4/1C5 发收、1C2/1C3 RTS/CTS）均在 VCCIO3，建议用 1.8 V。Wi-Fi 和蓝牙使能分别留 1C6、1C7，主机唤醒蓝牙用 1D4，模块唤醒主机用 0B0、0B1，检查 PMUIO0 电平及休眠保持。UART HCI 手册上限 4 Mbit/s，启动与切速需联调。SDMMC0 仍给恢复卡。硬件指南 V1.1 表 3-31 和 §3.5.25.5 要求核对 SDIO 单端 50 Ω ±10%、线长小于 4 英寸、时钟与数据长度差小于 120 mil。六层布局时两路 RF 走 50 Ω，靠近板边的天线座预留匹配，天线拉开距离，争取隔离度超过 20 dB。
- [瑞芯微 Linux 6.1 bcmdhd 映射](https://github.com/rockchip-linux/kernel/blob/77168c8d5ab82399f65a80e9f807b50ba37cf483/drivers/net/wireless/rockchip_wlan/rkwifi/bcmdhd/dhd_config.c#L122-L134)包含三个型号。核对实际启用的 SDIO 驱动、对应 Wi-Fi 固件、NVRAM、地区参数和蓝牙补丁，按批次检查蓝牙版本。启动阶段避免 SDMMC1 当卡探测或与 UART4 流控冲突。
- AP6275S 首轮按 5 GHz、80 MHz、2×2、近距无遮挡、WPA2-AES 测试。以 Radxa 同型号上行 234、下行 273 Mbit/s 为对照，有效吞吐验收下限待确认。用千兆有线对端接路由器，板端仅走 Wi-Fi，iperf3 单流与 4 流各 60 秒，正反向各三次取中位数，记录 SDIO 实频、信号、协商速率与重传。另测 2.4 GHz、蓝牙扫描配对和持续传输、休眠唤醒、NVMe 并发。

### 启动、恢复与存储性能

[板载启动存储比较](storage-options.md)列出 32/64 GB 的料号、三板采购额、顺序和随机性能，以及兼容设计限制。

- 按硬件指南图 2-6，建议 Config8（UFS → SDMMC0 → USB），避开 eMMC 和 FSPI0 引导。板载引导能执行但系统损坏时，ROM 可能不会再尝试 SD。建议在 U-Boot 里实现按键选卡，保留 SARADC_IN0_BOOT 强制 Maskrom 和 OTG0 直连 PC。另测引导损坏、空白板、有效引导但根文件系统损坏三种场景。SARADC_IN1 的 Recovery 处理需配套软件。
- [飞凌 OK3576-C Linux 手册 §4.12](https://docs.forlinx.net/rockchip/ok3576-c/OK3576-C_Linux6_1_84_User_Manual.html) 的 HS400 示例用 ext4、1 MiB 块、500 MiB 文件，写入含 fsync 约 186 MB/s，重启后读约 262 MB/s。
- [ArmSoM 汇总的厂商 UFS 示例 §7](https://blog.armsom.org/articles/106-rockchip-ufs/) 使用 512 GB UFS 3.1 颗粒，裸设备 fio、direct、1 MiB、8 jobs，顺序读约 1050 MB/s、写约 993 MB/s。与上述 eMMC 测法不同，不能推算 32/64 GB 的相对提升。选型后在独立测试文件上统一负载，分别测顺序、4 KiB 随机及缓存耗尽后的持续写。
- [U-Boot 支持列表](https://docs.u-boot.org/en/stable/board/rockchip/rockchip.html) 有 RK3576 板例。瑞芯微 Linux 6.1 的 EVB1 设备树含 UFS 供电与复位、eMMC、SD 和双 GMAC。须按本板分别适配 DDR 初始化、引导程序、内核和系统镜像，核对所选版本的 UFS 支持。

## Type-A 扩展方案

首版已定 3A + 1C，首选实现参考 RK3576 AIoT 通用图 V1.1 第 1、12、27 页，硬件设计指南 V1.1 第 83–84 页。OTG0 直连 Type-C，保留下载。OTG1 固定 Host，SuperSpeed 两对直连原 USB 3 A 口，D+/D− 接 [CH334H 四口 USB 2.0 Hub](https://www.wch.cn/downloads/CH334DS1_PDF.html) 上游。下游 1 接回原 A 口的 D+/D−，2、3 各接新增 USB 2.0 A 口，4 备用，视布局预留内部焊盘。USB 2.0 设备共享一条 480 Mbit/s 上行，原 A 口的 SuperSpeed 链路独立，标称 5 Gbit/s。

2026-12-24 查询，人民币含税网页价，未获采购确认。按三板各装 1 颗 Hub，原 A 口的成本不重复计算。以下为增加两个口的估算。

| 增量物料 | 每板数量 | 起订量 | 单价或估算依据 | 单板（元） | 三板（元） |
| --- | ---: | ---: | --- | ---: | ---: |
| [CH334H，华秋 G6639165](https://item.hqchip.com/2500405471.html) | 1 | 1 | 4.416 | 4.42 | 13.25 |
| [精拓金 912-121A2026S10100，圣禾堂](https://www.bomman.com/details/2133382655552843777) | 2 | 1 | 0.403 | 0.81 | 2.42 |
| 12 MHz 晶体、复位与阻容 | 1 组 | 待定 | 估 1–2 元/板 | 1–2 | 3–6 |
| 限流开关、ESD 和端口电容 | 2 组 | 待定 | 估 1–2 元/口 | 2–4 | 6–12 |
| 合计（按未舍入单价） | | | | 8.22–11.22 | 24.67–33.67 |

若只加 1 口，同口径约 6.82–8.82 元/板、20.46–26.46 元/三板。第二口增量约 1.40–2.40 元/板。价格按两个单座计算，布局阶段可评估双层座。未含运费、贴装、面积变化和上游电源扩容。两个新增口按每口 5 V、500 mA 同时供电预留 5 W，另计 Hub 自耗。按实际负载核对限流开关及 5 V 转换器。

参考 AIoT 第 12 页，USB_HUB_RST 分配到 GPIO0_C3（1W21）。下方扩展方案改用同属 PMUIO1 的 GPIO0_C6（1Y21），适配时移除 EVB1 占用该脚的 LCD 供电使能节点。复核启动电平、复位时序、供电使能与过流信号。

Linux 下用 lsusb -t 核对原 A 口接 USB 3 SSD 为 5000M、换 USB 2.0 高速设备走 Hub 为 480M。分别测两新增口单独和同时顺序读写，记录每口与合计吞吐，另与原 A 口 SSD 并发。有效吞吐待实测。

## DC 输入与 USB PD 取舍

首版优先简化供电。接 PC 烧录时仍需外接 DC。EVB1 LP4X V1.2 第 23 页及 [Linux 6.1 EVB1 设备树](https://github.com/rockchip-linux/kernel/blob/77168c8d5ab82399f65a80e9f807b50ba37cf483/arch/arm64/boot/dts/rockchip/rk3576-evb1.dtsi#L323-L349) 的 HUSB311 方案配的是 5 V、1 A 受电档，不能据此认定能用 PD 独立启动整板。首版保留 CC 检测、方向及角色控制、VBUS 检测、主机 5 V 限流及防倒灌。验证仅接 PC 时整板不被反向供电，DC 先接或后接均可进入 Maskrom。

2026-12-24 对比双输入的增量预算。按每板各一颗、三板各买三颗，网页人民币 1 片档，均可 1 片起订。未获采购确认。两种方案均按 [TPS2121](https://www.ti.com/product/TPS2121) 选源、防反向电流，DC 优先，允许两路同时插入，不叠加功率，不承诺切换不断电。

| 备选方案 | 相对 DC 版增加的主要器件 | 其他外围估算 | 单板增加 | 三板增加 |
| --- | --- | --- | ---: | ---: |
| 新增供电专用 Type-C，原口保留数据 | [CH224K，云汉 ¥1.3266](https://www.ickey.cn/brand/20341/100304/1.html) + [TPS2121RUXR，得捷 ¥21.82](https://www.digikey.cn/zh/products/detail/texas-instruments/TPS2121RUXR/9859001) | 额定电压电流合适的座子、保护、输入检测和阻容约 ¥4–10/板 | ¥27.15–33.15 | ¥81.44–99.44 |
| 现有 Type-C 兼顾受电、数据和主机模式 | [TPS25751DREFR，得捷 ¥30.30](https://www.digikey.cn/en/products/detail/texas-instruments/TPS25751DREFR/23028775) + 同款 TPS2121RUXR | 配置存储、保护及阻容约 ¥4–10/板 | ¥56.12–62.12 | ¥168.36–186.36 |

均假设整板前级可兼容两种输入电压，未计适配器、线材、制板、运费、贴装及调试。共口按新增器件毛额预算，未扣除可替代的 CC 控制器和开关。不同选源电路的成本会有差异。

- 若后续增加 PD，可先评估 15 V、3 A 合约。核对充电器实际档位、电流、线材和前级耐压，不能直接把高压 VBUS 并入 5 V 母线。需在加载整板负载前判断电压与可用功率，低功率或协商失败时防止反复重启。
- [CH224K](https://www.wch.cn/products/CH224.html) 用于独立受电口。现有数据口若改双角色，需评估 [TPS25751D](https://www.ti.com/product/TPS25751) 等可在系统启动前工作的控制器，核对正反插、数据角色、5 V 输出与高压受电互锁、USB 3 方向切换、U-Boot 和 Linux 支持。普通充电器占用此口时，连接 PC 需改由 DC 维持整板供电。

## 双千兆选型

首版首选两套 RTL8211F-CG 和 HR911130C，YT8531C-CA 仅作比较。2026-12-24 查到的人民币含税网页标价，三板按 6 件、1 件档计。未向卖方确认成交价、库存与批次。

| 器件与来源 | 起订量 | 单价 | 单板 2 件 | 三板 6 件 |
| --- | ---: | ---: | ---: | ---: |
| [RTL8211F-CG，华秋 G3689614](https://www.hqchip.com/app/1789_n25_032757) | 1 | 5.1993 | 10.40 | 31.20 |
| [YT8531C-CA，云汉](https://www.ickey.cn/brand/33776/170122/1.html) | 1 | 4.5526 | 9.11 | 27.32 |
| [HR911130C，云汉，千兆带变压器 RJ45](https://www.ickey.cn/brand/hanrun-070505-20082-1.html) | 1 | 9.1876 | 18.38 | 55.13 |

两口合计另估 4–10 元/板，用于去耦、磁珠、电感、匹配和配置电阻、复位电平匹配与 ESD。采用 SoC 供参考时钟。按未舍入价格，瑞昱方案约 32.77–38.77 元/板、98.32–116.32 元/三板，裕太微约 31.48–37.48 元/板、94.44–112.44 元/三板。未计运费、贴装、备件、排针电平转换或 PoE。

- 参考硬件指南 V1.1 表 2-61、图 2-145、正文第 119 页，EVB1 LP4X V1.2 第 35–36 页及 [EVB1 Linux 6.1 设备树](https://github.com/rockchip-linux/kernel/blob/77168c8d5ab82399f65a80e9f807b50ba37cf483/arch/arm64/boot/dts/rockchip/rk3576-evb1.dtsi#L246-L293)。两口分别用 MDIO0、MDIO1，可各设地址 1，各由 SoC 输出 25 MHz 参考，千兆 RGMII 的数据时钟为 125 MHz。每口 12 根 RGMII、2 根管理、1 根参考时钟、1 根复位。两口不占 PCIe 或 USB。
- PinOut V1.0 和 Linux 引脚组中，GMAC0_M0 在 VCCIO5，GMAC1_M0 在 VCCIO4。建议两域用 1.8 V，复核共域扩展信号。复位 2B5、3A3 均在 VCCIO4，EVB1 的 PHYRSTB 标注为 3.3 V，需按最终料号核对阈值、耐压、上拉与电平匹配。两款分别核查供电、电感、时钟输入、地址与延时绑带、LED、中心抽头和焊盘，不预设直接替换。
- 首选两颗 RTL8211F-CG。EVB1 的 rgmii-rxid 由 MAC 负责 TX、PHY 负责 RX。[瑞昱驱动](https://github.com/rockchip-linux/kernel/blob/77168c8d5ab82399f65a80e9f807b50ba37cf483/drivers/net/phy/realtek.c#L350-L405)明确按接口模式设置两边的 PHY 延时开关。[裕太微驱动](https://github.com/rockchip-linux/kernel/blob/77168c8d5ab82399f65a80e9f807b50ba37cf483/drivers/net/phy/motorcomm.c#L1074-L1169)另需核对接收时钟、驱动强度与绑带。上游 U-Boot 有 [瑞昱](https://github.com/u-boot/u-boot/blob/master/drivers/net/phy/realtek.c)和[裕太微](https://github.com/u-boot/u-boot/blob/master/drivers/net/phy/motorcomm.c)实现。按最终引导程序与内核分别核对配置和复位时序，两口独立扫描时序裕量，避免重复加延时。
- 六层布局按指南表 3-38 预检，RGMII 单端 50 Ω ±10%，每组数据及控制对相应时钟长度差小于 120 mil，线长小于 5 英寸。两组分开、保持连续回流，每口的四对 MDI 差分线尽量短，接至对应网座。待实际叠层和布局确认。
- 先测两口分别协商 10/100/1000、拔插、冷启动及单口复位互不影响。千兆 TCP 测试用不同子网的两个独立对端，分别绑定地址，IPv4、MTU 1500、iperf3 每口 4 流 60 秒，单向收、发分测，再测同时收、同时发及双向。无 VLAN 时按每帧 1538 字节时间中约 1448–1460 字节 TCP 负载估算单向上限约 942–949 Mbit/s，建议双口同向并发各 ≥900 Mbit/s，检查 CRC 错误、丢包及重传。未实测，路由与 NAT 另验。

## 原 eMMC 引脚的用途

PinOut V1.0 的 05.PinOut List 第 114–125 行将以下 12 脚的功能 0 均列为 GPIO，支持输入、输出和中断。VCCIO0_VCC1V8 仍须供电，固定 1.8 V。连接 3.3 V 外设需按信号方向和总线类型转换电平。上电至 Linux 接管前应检查电平，防止外设误触发或反向供电。

| 原功能 | 引脚 | 下面的扩展示例 | 复位内部偏置 |
| --- | --- | --- | --- |
| D0、D1 | 1A0、1A1 | 通用 GPIO | 上拉 |
| D2、D3 | 1A2、1A3 | UART7_M1 TX、RX | 上拉 |
| D4–D7 | 1A4–1A7 | SPI0_M2 CS0、MOSI、MISO、CLK | 上拉 |
| CMD、RSTN | 1B0、1B3 | 通用 GPIO | 上拉 |
| CLK、STRB | 1B1、1B2 | 通用 GPIO | 下拉 |

- 只用 UFS 比只用 eMMC 净增 10 根可用引脚。UFS 占用的 4D0、4D1 对应 PinOut 第 288–289 行。若用 UART7_M1 和 SPI0_M2，原组还剩 6 根可作 GPIO。若全作 GPIO，UART7 可回到 M0，表中 I²C8 和 SPI0 则需取消或重新分配。
- 在引导程序、烧录工具和 Linux 分别核对引脚占用。参考 [U-Boot RK3576 启动源映射](https://github.com/u-boot/u-boot/blob/master/arch/arm/mach-rockchip/rk3576/rk3576.c) 和本地 Linux 6.1 设备树，禁用 eMMC（sdhci）与 FSPI0（sfc0），移除它们的初始化和探测，保留 UFS、SDMMC0、SDIO。通用 SPI0 与 sfc0 是两个控制器。检查冷启动、复位、从 SD 恢复和 Maskrom 烧录时的电平，再用 pinctrl、gpioinfo 和回环检查分配。

## 一组可同时分配的排针信号

采用上表双 GMAC M0、HDMI、两路 USB 控制器及四口 Hub、SDIO Wi-Fi、UART 蓝牙、UFS、NVMe 和 SD。缩写 3B7 表示 GPIO3_B7。下表按控制器、同一复用组和球号核对，没有重叠。仅计 TX/RX、SCL/SDA 和每路 SPI 的 CLK/MOSI/MISO/CS0，合计 7 路 UART、6 路 I²C、4 路 SPI，共 42 根信号线，另需电源、地和独立 GPIO。优先考虑主排针和辅助焊盘分区。

| 接口 | 复用组与 GPIO，按上文信号顺序 | 供电域 |
| --- | --- | --- |
| UART2 | M2 · 3C0、3B7 | VCCIO5 |
| UART3 | M0 · 3A0、3A1 | VCCIO4 |
| UART5 | M0 · 3D5、3D4 | VCCIO5 |
| UART6 | M3 · 4C4、4C5 | VCCIO6 |
| UART7 | M1 · 1A2、1A3 | VCCIO0 |
| UART10 | M2 · 0C4、0C5 | PMUIO1 |
| UART11 | M0 · 3C4、3C1 | VCCIO5 |
| I²C0 | M1 · 0C1、0C2 | PMUIO1 |
| I²C3 | M0 · 4B5、4B4 | VCCIO2 |
| I²C4 | M0 · 0D2、0D3 | PMUIO1 |
| I²C6 | M3 · 4C6、4C7 | VCCIO6 |
| I²C7 | M2 · 4A0、4A1 | VCCIO5 |
| I²C8 | M2 · 2B6、2B7 | VCCIO4 |
| SPI0 | M2 · 1A7、1A5、1A6、1A4 | VCCIO0 |
| SPI1 | M2 · 3C7、3C6、3C5、3D0 | VCCIO5 |
| SPI3 | M2 · 4A7、4A4、4A6、4A3 | VCCIO2 |
| SPI4 | M2 · 4B0、4B1、4B2、4B3 | VCCIO2 |

- 除原 eMMC 组的 6 根 GPIO，另留 0B4、0B5、0C6、0D0，共 10 根通用 GPIO 候选。PMUIO1 若为 3.3 V，可与调试串口同电平。VCCIO4、VCCIO5 与 RGMII 共域，指南优先建议 1.8 V。要给 3.3 V 排针使用，需调整分区或加适合各总线的电平转换。未核定前不可接 5 V。
- 已避开 I²C1_M0 的 PMIC、I²C2_M0 的 Type-C 管理、0A5 中断、0C3 的 Hub 复位、0C7/0D1 的 VBUS 控制、0B0/0B1 和 1C6/1C7/1D4 的无线控制。非插拔式 SDIO 用 GPIO 做使能，不用 SDMMC1_PWREN/DETN_M0，这两脚给蓝牙流控。若换模块、加摄像头或音频，要重新检查。
- eMMC 与 FSPI0 重叠。SDMMC0 与 FSPI1_M0、SPI0_M1、CAN0_M0、CAN1_M0 重叠。UART0_M0 与 JTAG_M1 同脚。GMAC1_M0 占 UART9_M0，GMAC0_M0 占 UART9_M1，HDMI DDC 占 UART9_M2，故此组合无法引出 UART9。
- UART7 从 M0 移至 M1，腾出 2B6、2B7 给 I²C8_M2。SPI0_M2 与 I²C9_M0 在 1A5、1A6 上互斥。UART11_M0 可换 CAN0_M3 或 I²C5_M3，I²C6_M3 可换 CAN1_M1。CAN 总线需外加收发器和合适的终端。SPI4_M2 的 CS0 占 SPI3_M2 的 CS1，因此两路都先用一个片选。
- [Linux pinctrl](https://docs.kernel.org/6.1/driver-api/pin-control.html) 用设备树选择组和引脚状态。先禁用竞争节点，再设定目标控制器的 pinctrl-0 和 status，SPI 显式去掉未用的 CS1。按启动链支持情况提供不同 DTB 或 overlay。空闲 GPIO 用 libgpiod 验证。先用 UART 115200 8N1、I²C 100/400 kHz、SPI 1 MHz 回环或读写，再按线长和负载提高速率。UART 控制器上限 8 Mbaud，不保证所有排针同时达到。

## 主控和内存的小批量预算

2026-12-24 查阅。每块各用一颗，按三片同料号试算，页面均列 1 片起价。以 1 美元折 7 元作预算假设，下表人民币数值按未舍入美元金额折算。分销商网页标价需下单复核，未确认国内到手价、新料批次、贴装损耗及可追溯性。WIN SOURCE 标注下单后确认价格。

| 器件及价格来源 | 三片采购时美元单价 | 每板约人民币 | 三板约人民币 |
| --- | ---: | ---: | ---: |
| [RK3576，LCSC C42388007](https://www.lcsc.com/product-image/C42388007.html) | 21.6901 | 151.83 | 455.49 |
| [RK806S-5，LCSC C49174044](https://www.lcsc.com/brand/1020-11528.html) | 2.4040 | 16.83 | 50.48 |
| [2 GB，K4U6E3S4AA-MGCR](https://www.win-source.net/products/detail/samsung/k4u6e3s4aa-mgcr.html) | 54.4276 | 380.99 | 1,142.98 |
| [4 GB，K4UBE3D4AA-MGCR](https://www.win-source.net/products/detail/samsung/k4ube3d4aa-mgcr.html) | 86.1802 | 603.26 | 1,809.78 |
| [8 GB，K4UCE3Q4AB-MGCL](https://www.win-source.net/products/detail/samsung/k4uce3q4ab-mgcl.html) | 132.9771 | 930.84 | 2,792.52 |

按 EVB1 第 24 页电容规模，暂以约 45 个电容位及少量电阻估算。小容值和电阻约 45 件按每件 0.02–0.08 元，10/22 µF 约 8 件按每件 0.15–0.50 元，DDR 局部阻容约 2–8 元/板、6–24 元/三板，属工程假设。另计主控去耦、晶振、PMIC 电感与电容、输入前级、存储、外设、PCB、贴装、运费及税费。未将缺货参考价当作三片可购价。

### 内存兼容性与验证

- 已定单颗 x32 LPDDR4X、FBGA-200、目标 4266 MT/s，按 2、4、8 GB 共板和统一启动镜像设计。容量采购时确定，4 GB 仅作预算示例。跨容量互换仍须逐料号验证。
- [2 GB 规格](https://edaltech.com/products/dram.html?page=135)、[4 GB 规格](https://www.edaltech.cn/products/dram.html?page=134)和 [8 GB 规格](https://www.uttc.com.tw/wp-content/uploads/2025/12/LPDDR4X-64Gb16Gbx4-K4UCE3Q4AB-MGCL_200F_10x15_Rev.1.01.pdf#page=8)均可初筛为 x32、200 球、4266 MT/s。仍需核对封装尺寸与高度、片选、Rank、供电、原厂支持列表及训练固件。LPDDR4 颗粒的 VDDQ 约 1.1 V，LPDDR4X 约 0.6 V，ZQ 和电源选配不同。
- 已对照 [2 GB K4U6E3S4AA-MGCR Target Rev. 0.0](https://14469692.s21i.faiusr.com/61/ABUIABA9GAAg7-DMqgYovsK-wwY.pdf#page=10) 和 [8 GB K4UCE3Q4AB-MGCL Rev. 1.0](https://atta.szlcsc.com/upload/public/pdf/source/20240712/8AC4BC41411C4EF4EE479FDBAB3EB4C0.pdf#page=10) 的 §4.2 原图。2 GB 的 H3/R3、J5/P5、A8 标为 NC，8 GB 对应 CS1、CKE1 和 ZQ1。EVB1 V1.2 第 24 页已设计这些信号。评估共板时保留第二组片选和时钟使能，按颗粒核对 ZQ 电阻装配与 NC 的连接许可。2 GB 资料为目标版，4 GB MGCR 的正式球位图尚未核实，不据此批准替料。
- [DDR 指南 §1.10](https://blog.armsom.org/articles/037-rockchip-ddr/) 说明初始化程序识别容量，经 U-Boot 传给内核。[RK3576 的 rkbin 配置](https://github.com/rockchip-linux/rkbin/blob/master/RKBOOT/RK3576MINIALL.ini) 默认共用一个 DDR 初始化文件。按[版本记录](https://github.com/rockchip-linux/rkbin/blob/master/doc/release/RK3576_CN.md)检查兼容性，用同一镜像对每种拟装料号验证冷启动、重启、可用容量、覆盖高地址的内存压力与休眠唤醒。仅装一种时，其余容量仍为未验证。
- 4266 MT/s × 32 bit ÷ 8 = 17.06 GB/s，读写共用总线。[瑞芯微 rkbin 发行记录](https://github.com/rockchip-linux/rkbin/blob/master/doc/release/RK3576_EN.md)有 LP4 2112 MHz 版本，对应 4224 MT/s、16.90 GB/s。最终看训练和运行频率。[飞凌 OK3576-C 第三方评测](https://www.icviews.cn/semiCommunity/postDetail/18066) 的 mbw 256 MEMCPY 约 5272 MB/s，反映大块拷贝量级。先在无其他大负载条件下复测，再加入双网和显示并发。
- DDR Templates V1.1「模板说明」第 5 行的 H1R6 是 24 × 34 mm、1.6 mm 厚、六层通孔、双面贴装的核心区。还需核对嘉立创叠层、线宽线距、过孔、阻抗和封装内延时，并用实物尺寸排布双 RJ45、天线净空、散热器和 NVMe 插座。未证明整板可在 100 × 100 mm 内布通。

## 核对依据

本地资料见 reference 目录，页码按 PDF 文件计。RK3576 Datasheet V1.6 第 9–10、18–23 页（HDMI 上限见第 19 页），硬件设计指南 V1.1 中文版 §2.1.4–2.1.11、第 83–94、134–135、144–150、155–156、205–206 页，USB 开发指南 V1.1.0 第 4–5 页及 §3.3.2，PinOut V1.0 的 05.PinOut List，EVB1 LP4X 原理图 V1.2 第 7、24、35–36 页。

Linux 参考版本为 rockchip-linux/kernel develop-6.1 的 77168c8d，核对 rk3576-pinctrl.dtsi、rk3576.dtsi、rk3576-linux.dtsi、rk3576-rk806.dtsi、rk3576-evb.dtsi 和 rk3576-evb1.dtsi。V10 设备树与 V1.2 原理图分开核查。本表未继承评估板的音频、触摸、摄像头等可选节点。
