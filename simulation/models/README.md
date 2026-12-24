# A0 SPICE 模型清单（45 页基线）

本目录的 `coverage.csv` 与 `check_models.py` 对应提交 `203f764`。在较新工程上核对旧表时，请用 `--project` 和 `--parts` 指定该提交的工程目录与器件表。后续变更见 [52 页复测](../rev52.md)、[交叉复核](../cross52.md)和 [53 页复测](../rev53.md)。

2026-12-24 · 已核对 [原理图](../../design/Buckingham-Pi/sch/Buckingham-Pi/) 第 01–45 页和 [器件候选表](../../docs/parts-a0.csv)。按独立位号统计 961 项，含测试点和不装件。其中 215 项已填料号，655 项仅在清单初选，U4 暂停选料，另有 19 个不装件、69 个测试点和 2 个接地孔。

## 自建模型与检查入口

- [总库](buckingham.lib) 加载 53 个子电路，含复用模块。另有 7 个模型放在 [surge.cir](../validation/a0-45/surge.cir) 和 [typec.cir](../validation/a0-45/typec.cir) 内，可直接导入嘉立创。使用条件、接线和假设见 [建模说明](usage.md)。第三方库按需单独引入。
- [位号映射](coverage.csv) 按图页和清单列出每个实例的子电路和参数。[参数表](parameters.csv) 按子电路给出手册版次、页码、取值性质和适用边界。
- [验证计划](../validation/README.md) 包含 13 份自建模型网表、6 份原厂库对照网表和 1 份 LTspice 网表，均完成首次求解，见[第二轮报告](../core-45.md)。执行 `python3 simulation/scripts/check_models.py` 仅检查源文件结构和位号，不调用仿真器。

**[45 页保护用例](../a0-45.md)已执行，已实测的模型和限制见[兼容性记录](compatibility.md)。** 原厂文件保存在本地 `vendor/`，不随 Git 分发。原理图完成后，按最新网表重新核对料号、装配状态和引脚，再先试嘉立创 EDA 专业版内置 NGspice，必要时使用独立版。

## 原厂库适配

[外部文件索引](manifest.csv)记录来源、版本和 SHA-256。[归档说明](../reports/A0/README.md)提供本地校验清单恢复与复跑方法。

[兼容性与替代方案](compatibility.md) 列出 149 份已提取库的使用路径、16 对新增的三星 LTspice 文件，以及 TI 和 Eaton 的本地转换方法。运行 `python3 simulation/scripts/prepare_compat.py` 可静态复核并重建副本。

[第 42 页修订](revision42.md) 记录 39 个新增位号、TPS7A91、25 MHz 晶体、USB 铝电解和新增偏压模型。本版 868 个位号有模型入口，含标称及简化模型。

此前的 TPS2553、SN74LVC1T45 和 SN74LVC1G07 详见[新增原厂库](compatibility.md#第-2141-页新增原厂库)。[接口模型说明](interfaces.md) 覆盖其余 38 个新增位号和 U3702。TPS22975 使用带输出放电的自建模型，N 型库单独留作对照。下表保留首批取得的原厂库和后续复用位置。

## 已取得的原厂模型

| 位号与候选料号 | 原始来源与本地路径 | 静态检查与使用限制 |
| --- | --- | --- |
| U4201、U4202 · TPS7A9101DSKR | [TI SBVM661](https://www.ti.com/lit/zip/SBVM661)，Final 1.00，`vendor/TI/TPS7A91/TPS7A91_TRANS.LIB` | [端序与适配](revision42.md)，另有自建慢启动模型和 SBVM662 原包 |
| 93 只村田 MLCC | [GRM v79](https://www.murata.com/tool/data/spicedata/netlist-mlcc)，`vendor/Murata/` | 三款 0201 原厂模型，零偏压小信号 |
| U1901、U1902、U3601、U3703 · TPS22918DBVR | [TI SLVMBI6A](https://www.ti.com/lit/zip/SLVMBI6)，Rev. A，模型 1.00，`vendor/TI/TPS22918/TPS22918_TRANS.LIB` | 明文 PSpice。端序为 `VIN ON CT VOUT QOD GND`。含 VSWITCH，后续核对方言、上升时间与关断放电。模型未覆盖温度效应 |
| U1201、U4301、U4401 · TPS259474ARPWR | [TI SLVMDJ6A](https://www.ti.com/lit/zip/SLVMDJ6)，Rev. A，模型 1.00，`vendor/TI/TPS25947x/TPS25947x_TRANS.lib` | **加密 PSpice**，不直接给 ngspice 加载。库内默认选 470A，对应 U2604 的版本。使用 474A 时须设 `TPS259474ARPW=1`、其余五个型号选择参数为 0 |
| L1301、L1302 · HCM0703-4R7-R | [Eaton HCM0703 系列库](https://ssl-uk.eaton.com/content/dam/eaton/products/electronic-components/resources/product-data/eaton-spice-ltspice-hcm0703.zip)，2018 年，`vendor/Eaton/HCM0703-4R7-R.sub` | 明文 LTspice，端序 `IN OUT`。含开关模型、`.backanno`，结尾为 `.end`，缺少 `.ends`。已另建 LTspice 和 ngspice 副本，待对比，原文件保持不变 |
| C1201、C1202、C1301、C1302、C1308、C1309 · CL31A106KBHNNNE | [三星 CL31A106KBHNNN#](https://product.samsungsem.com/mlcc/CL31A106KBHNNN.do)，WebLib 5.0，`vendor/Samsung/CL31A106KBHNNN_*` | 10 µF / 50 V。静态偏压 0、12 V，另有交互模型 |
| C1305、C1306、C1312、C1313、C4201/03/04/06 等 · CL21A226MAQNNNE | [三星 CL21A226MAQNNN#](https://product.samsungsem.com/mlcc/CL21A226MAQNNN.do)，WebLib 5.0，`vendor/Samsung/CL21A226MAQNNN_*` | 22 µF / 25 V。静态偏压含 0、0.85、1.8、2.168、4.992、5、5.1 V，另有交互模型 |

三星按产品页的通配料号提供模型。通过 [WebLib](https://weblib.samsungsem.com/mlcc/mlcc-ec.do) 的 SPICE 下载项获取 PSpice 格式。两种电容均保留 Simple 与 Precise，静态版本为 25 °C，这两款共 36 个库文件。另有 12 款三星电容的 100 个库。合计 120 个静态和 16 个交互 PSpice 文件，详见[偏压索引](samsung-bias.csv)。零偏压版本不能代表实际工作偏压。每个器件在同一用例中只选一种模型。供电电压依据见 [A0 降压设计](../../docs/dc-a0.md)。

**偏压提醒**　从 Simple 静态文件读取的单颗 C1 参数如下。它们是等效电路拟合值，不能作为实测值或保证下限。后续检查输入浪涌和输出压降时，需再核对实际偏压、温度、容差和频率。

| 标称值 | 0 V | 4.992 V | 5 V | 5.1 V | 12 V |
| --- | --- | --- | --- | --- | --- |
| 10 µF | 7.49 µF | — | — | — | 3.13 µF |
| 22 µF | 15.49 µF | 8.56 µF | 8.55 µF | 8.41 µF | — |

## 原厂模型缺口与异厂参考

以下为 01–20 页原厂文件的获取状态。自建模型的覆盖范围另见上方位号映射。

| 位号 | 本次核查 |
| --- | --- |
| D1201 · Littelfuse SMAJ13CA | [SMAJ 系列页](https://www.littelfuse.com/products/overvoltage-protection/tvs-diodes/surface-mount/smaj) 列出双向 CA 模型 `TVS_Diode_SMAJxxx_CA_SPICE_Model.txt`，下载入口提示登录，未取得文件，待确认是否含 13CA |
| D1202 · MDD SS34 | 未找到 MDD 公开模型。[Vishay SS34](https://www.vishay.com/docs/88170/ss34.txt) 为同名异厂的 SPICE3 参考，单独放在 `vendor/reference-only/Vishay/ss34.txt`。禁止当成 MDD 器件特性使用 |
| D201、D203–204、D601–603、D701–707 | Hottech 1N5819WS、[Nexperia PESD5V5C1BLYL](https://www.nexperia.com/product/PESD5V5C1BL) 未找到可公开下载的匹配 SPICE 库。D202 已选 ST ESDA7P120-1U1M，按折线筛查正向浪涌 |
| U701、U801–802、U1301–1302 | [SGM2590D](https://www.sg-micro.com/product/SGM2590D)、[TMI3112H](https://www.toll-semi.com/products-pmu-lowbuck/34.html)、[TMI3255S](https://www.toll-semi.com/products-pmu-mediumbuck/120.html) 未找到公开模型 |
| U1、U3、U4 | RK3576、LPDDR4X 和 UFS 均不建芯片模型，检查范围限于外围电路 |
| U2 | RK806S-5 使用独立的供电和时序行为模型 |
| L301–305、L401–405、L801–802 | cjiang FTC252012SR24MBCD、FTC252012SR47MBCA、FTC252012S1R0MBCA 未找到对应公开模型。不能套用 4.7 µH 的 Eaton 模型 |
| Y601、Y1801 | X252024MOB4SI、NX2520SA-26MHZ-STD-CSX-1 未找到公开模型。动参数待确认 |
| 其余 R、C、SW、J、TP | 未指定具体料号的阻容可用内置元件。按键、连接器可按接触状态和寄生参数建模。测试点无需独立功能模型 |

## 本地校验

在 `simulation/models/vendor/` 运行 `shasum -a 256 -c SHA256SUMS` 可检查文件自下载后是否变化。TI、村田和 Eaton 保留原 ZIP 及目标库，三星保留解压后的原始库。校验和由本地生成，厂商未提供对照值。下载不代表模型已通过目标引擎验证。
