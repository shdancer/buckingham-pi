# 板载启动存储候选与成本

2026-12-24。首版仅用 UFS 作为板载启动存储，32 GB 和 64 GB 共板选贴一颗，不预留 eMMC 焊盘或走线。保留 NVMe、SD 和 USB 救援。实际装配容量与料号待确认。下文的 eMMC 价格和跨协议分析仅留作比较。

优先找同系列 UFS 2.1、153 球、支持 HS-G3 双通道的两档料，按 RK3576 的 UFS 2.0 能力使用。封板前逐球比对电源、保留球和两组收发线，核对两档启动 LUN、复位和烧录流程。下表尚未确认一对可共板的双通道料号。共用镜像按较小可用用户 LUN 规划，首次启动按探测容量调整备份 GPT、末分区与文件系统。两档分别验收。

选择 UFS 可将 GPIO1_A0–A7、GPIO1_B0–B3 留给扩展，同时占用 GPIO4_D0、GPIO4_D1。相比只用 eMMC 且两个控制脚可作 GPIO 时，净增 10 根。详见[整板资源分配](rk3576-resources.md#原-emmc-引脚的用途)。

## 裸片采购估算

每板焊一片，以下按三块样板试算。下表链接均为 WIN SOURCE 对应料号的页面。美元阶梯价按实际采购数选取，沿用 1 美元折 7 元的预算假设。人民币从未舍入的美元金额计算。最低采购额含余料，未计税运、外围、贴装和额外损耗。公开标价待卖方确认，库存、批次、是否原装新料和可追溯性均未获采购确认。

| 三星裸片和来源 | 规格 | 起购 / 实买 / 余料（片） | 美元/片 | 元/装机片 | 三板采购额（元） | 含余料均摊（元/板） |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| [KLMBG2JETD-B041](https://www.win-source.net/products/detail/samsung/klmbg2jetd-b041.html) | eMMC 5.1 32 GB | 2 / 3 / 0 | 29.6703 | 207.69 | 623.08 | 207.69 |
| [KLMCG4JETD-B041](https://www.win-source.net/products/detail/samsung/klmcg4jetd-b041.html) | eMMC 5.1 64 GB | 1 / 3 / 0 | 53.6703 | 375.69 | 1127.08 | 375.69 |
| [KLUBG4G1CE-B0B1](https://www.win-source.net/products/detail/samsung/klubg4g1ce-b0b1.html) | UFS 2.0 32 GB 单通道 | 4 / 4 / 1 | 17.9344 | 125.54 | 502.16 | 167.39 |
| [KLUCG4J1CB-B0B1](https://www.win-source.net/products/detail/samsung/klucg4j1cb-b0b1.html) | UFS 2.0 64 GB 单通道 | 6 / 6 / 3 | 12.2622 | 85.84 | 515.01 | 171.67 |
| [KLUCG4J1ED-B0C1](https://www.win-source.net/products/detail/samsung/klucg4j1ed-b0c1.html) | UFS 2.1 64 GB 双通道 | 7 / 7 / 4 | 8.1811 | 57.27 | 400.87 | 133.62 |

价格敏感性很高。[Chipsmall](https://chipsmall.com/subcategory/eufs.html) 的同款双通道 64 GB UFS 1 片档为 30.86 美元，买三片约 648.06 元。与 32 GB eMMC 的成本排序会反转。两家价格均为网页记录。性能资料来自较老的产品系列，询价时需核批次、完整后缀、寿命状态与供货连续性。

### 额外外围估算

按 EVB1 V1.2 原理图第 25–26 页估算器件规模，假设公共电源已有足够余量。按消耗量计算，不含每种辅料的整包起购差额。

- eMMC 复用 3.3 V 和 1.8 V。约 8 个电容及 7 个电阻位，按小阻容平均 0.03–0.10 元、较大电容 0.15–0.50 元计，预留 1–3 元/板，三板 3–9 元。
- UFS 参考电路最多两路降压，按每路一颗 [TMI3112H](https://www.lcsc.com/product-image/C2985060.html)（3 片起，0.0718 美元/片，约 0.50 元）、一颗 1 µH 电感（估 0.5–1.5 元），另给开关管、时钟和阻容预留 3–11 元。总预留 5–15 元/板，三板 15–45 元。UFS 2.1 所需电源不同，确定 PMIC 分配与参考时钟后按实装重算。未含额外 PCB 层数、面积或开发工时。

## 性能依据和测法

RK3576 的 eMMC HS400 x8 总线理论上限 400 MB/s。UFS 主控支持 2.0 HS-G3，每通道每方向约 5.8 Gbit/s 原始线速，最高两通道，实际协商取决于器件和驱动。

[三星 2017 年上半年产品选型表第 14 页](https://www.unikeyic.com/media/datasheet/cb/81/4238/cb/ba42d0818612b08032d1b96a10e254dc.pdf#page=14) 给出下列系列指标。表内是厂商参考值，未给出完整测法，不能视为具体批次的持续写入或本板实测。

| 上表候选 | 顺序读 / 写（MB/s） | 随机读 / 写（IOPS） | 相对 eMMC 顺序读 / 写 |
| --- | ---: | ---: | ---: |
| 32 / 64 GB eMMC | 320 / 150 | 22000 / 18000 | 1.00 / 1.00 倍 |
| 32 / 64 GB UFS 2.0 单通道 | 460 / 160 | 20000 / 14000 | 1.44 / 1.07 倍 |
| 64 GB UFS 2.1 双通道 | 880 / 200 | 48000 / 35000 | 2.75 / 1.33 倍 |

同平台量级可参考飞凌 OK3576-C 的 [eMMC 测试](https://docs.forlinx.net/rockchip/ok3576-c/OK3576-C_Linux6_1_84_User_Manual.html) 和 [UFS 测试](https://www.forlinx.net/article_view_662.html)。前者用 ext4 文件、dd、1 MiB 块、500 MiB、写入含 fsync、重启后读取，顺序读 262、写 186 MB/s。后者用裸设备 fio、direct、1 MiB 块、8 个同步任务、总计 8 GiB，按输出日志读 791、写 349 MB/s。UFS 原文末句误标为写。未确认与候选同料号、同容量，负载也不同，不能直接比较倍数。

样板验证时先核对 HS400 或 UFS 档位和通道数。使用相同内核、文件系统和空闲比例，在独立测试文件上用 fio direct，单任务分别测 1 MiB 顺序读写、4 KiB QD1 和 QD32 随机读写，记录缓存耗尽前后、温度和延迟。另测冷启动及 Wi-Fi、NVMe 并发负载。避免直接写系统盘裸设备。

## 兼容设计边界

1. 同协议换容量。两款 [JETD eMMC](https://datasheet.lcsc.com/lcsc/2202131900_Samsung-KLMBG2JETD-B041_C2803245.pdf#page=4) 可优先按同一 153 球、11.5 × 13 mm 封装设计，留足高度并逐球复核。两款单通道 UFS 2.0 可按同系列接口评估，仍需取完整球图。双通道 [UFS 2.1](https://static6.arrow.com/aropdfconversion/bdf2cd4578230e91397e04066ac5ecf19bc1e266/klucg4j1ed-b0c1.pdf) 要核对第二通道、供电和未用球，不能按容量直接替换。容量变化需检查镜像分区边界与扩容。
2. 跨协议不能直接共用接线。EVB1 V1.2 第 25 页 U4000 的 B6 为 eMMC DATA7，第 26 页 U4100 的 B6 是 UFS VCCQ2 电源。外形相近不能直接互焊。若要共板，按 EVB1 分开两套焊盘和走线，用装配清单选贴。两块封装本体合计约 299 mm²，另留电源、去耦和布线空间。eMMC 还占用 FSPI0 引脚，UFS 有独立 M-PHY，均不挤占 NVMe 的 PCIe0。
3. 供电与六层布线。硬件指南 V1.1 中文版 §2.1.8–2.1.9、表 2-6、表 3-23。UFS 2.0 和 2.1 的 VCCQ 配置不同，2.1 颗粒的 VCCQ 按指南不连接，SoC 的 VCCIO7 仍须 1.2 V。复核模拟电源顺序、时钟与复位。双通道需四对差分线，参考要求 100 Ω ±10%、对内差小于 6 mil、长度小于 4 英寸，建议每线不超过两个过孔。待嘉立创实际叠层与布局验证。
4. 启动与软件。按硬件指南图 2-6，首版建议使用 Config8（UFS → SDMMC0 → USB），保留 SD 后备和 USB Maskrom。Linux 6.1 EVB1 的 sdhci 与 ufs 各有独立节点。选贴方案需同步配置未装控制器、稳压器、时钟、复位、U-Boot 启动目标、烧录工具和根分区标识，UFS 还需核对启动 LUN。当前未取得瑞芯微 RKeMMC SupportList 和 RK_UFS SupportList 对上述完整料号的确认，未进行板级验证。
