# A0 原厂库兼容性与替代方案

2026-12-24 · 已完成部分库的[加载、求解与波形检查](../core-45.md)，其余仍为静态检查。范围为第 01–45 页已取得的原厂库。独立行为模型仿真见[本版测试](../a0-45.md)。U1、U3、U4 仅保留外围电路。

已单独提取 149 份库文件。其中 124 份有直接导入 ngspice 的条件（含 1 份异厂参考），8 份明文库存在方言差异，17 份为加密 PSpice。另有 16 份三星 LTspice 对应版本、16 个符号以及 13 个原始 ZIP。ZIP 内不再重复计数，其中两个 HSPICE 包仅保留原包。按文件统计，同一料号可有多个格式、偏压和精度版本。

| 原始文件 | 数量 | 首选路径 | 需要验证的部分 |
| --- | ---: | --- | --- |
| 三星 `vendor/Samsung/*_DC*V_25degC_P.lib` | 120 | ngspice 直接 `.include`，仅含 R、L、C | 固定偏压和温度，换工况要换文件 |
| [村田 GRM v79](https://www.murata.com/tool/data/spicedata/netlist-mlcc) | 3 | 纯 RLC，按型号导入 .mod | 仅 0 V、25 °C 小信号 |
| [TI TPS7A91](https://www.ti.com/product/TPS7A91) SBVM661 | 1 | PSpice 或 ps 适配副本 | [U4201/02 端序与限制](revision42.md)，另存加密原包 SBVM662 |
| Vishay `vendor/reference-only/Vishay/ss34.txt` | 1 | 明文 SPICE3，可作异厂对照 | D1202 为 MDD，仍使用 BP_SS34_MDD |
| [TI TPS22918](https://www.ti.com/product/TPS22918) SLVMBI6A | 1 | ngspice 的 PSpice 兼容模式及 XSPICE，或原版 PSpice | U1901、U1902、U3601、U3703 的 CT 斜率、导通压降、QOD 放电 |
| [TI TPS22975N](https://www.ti.com/lit/zip/SLVMBP1) SLVMBP1A | 1 | 仅作明文 PSpice 对照，已生成 ps 兼容副本 | N 型无输出放电，禁止直接绑定 U3702 |
| [TI TPS2553-Q1](https://www.ti.com/product/TPS2553-Q1) SLVM425B | 1 | 通用 TPS2553 明文库，ps 兼容模式及 XSPICE | U2601–03 和 U3401 需复核型号和额外的 PWPD 端 |
| [TI SN74LVC1T45](https://www.ti.com/product/SN74LVC1T45) SCEM546A | 1 | TINA-TI 明文库，试用 ps 兼容模式 | U2701、U2702 的方向、电源域、掉电高阻 |
| [TI SN74LVC1G07](https://www.ti.com/product/SN74LVC1G07) SCAM106、SCEM571 | 2 | 首选 SCAM106 的四端口库，另有五端口 PSpice 版本 | U2302、U2902、U3102 的外接上拉、输出极性和供电 |
| [Eaton HCM0703](https://ssl-uk.eaton.com/content/dam/eaton/products/electronic-components/resources/product-data/eaton-spice-ltspice-hcm0703.zip) | 1 | LTspice 保留原开关，ngspice 有近似副本 | L1301、L1302 的直流偏置和过渡区 |
| 三星 `vendor/Samsung/*_Interactive_P.lib` | 16 | PSpice，或用三星另发的 LTspice 版本 | 14 个 Precise 和 2 个 Simple，符号默认 25 °C |
| [TI TPS25947x](https://www.ti.com/product/TPS25947) SLVMDJ6A | 1 | PSpice 17.2 及以上，Mac 主流程用 BP_TPS259474A | U1201 默认型号有误配风险，详见下文 |

## 本地文件与校验

在仓库根目录执行 `python3 simulation/scripts/prepare_compat.py`。脚本依赖本地 `vendor/SHA256SUMS` 及其列出的 194 个文件，含 13 个原始压缩包。校验后重新生成 `compat/` 下的八份副本。原件、衍生副本均由 Git 忽略。脚本只处理已核对哈希的明文版本，不运行仿真器，不修改全局配置。每个器件只选一个版本加载。ngspice 相对路径从 `simulation/` 起算。[LTspice 用例](../validation/ltspice/c4203.cir) 从所在目录引用 .mod。

## 三星电容

[偏压索引](samsung-bias.csv) 覆盖 14 个料号、60 组工作点。每组各含 Simple 和 Precise。

例如 5 V 偏压下的 CL21A226MAQNNN，可在有标题行的网表中加入以下两行。

```spice
.include models/vendor/Samsung/CL21A226MAQNNN_Precise_DC5V_25degC_P.lib
Xcap rail 0 CL21A226MAQNNN_Precise_DC5V_25degC
```

静态库适合选定直流工作点附近的分析。大幅充放电时，可用不同偏压的静态库分次估算差异，不可当成连续的电容随电压变化曲线。

交互版 PSpice 文件含 `$CDNENCSTART_ADV2`，通用语法转换不能读取内部模型。已从 [Samsung WebLib](https://weblib.samsungsem.com/mlcc/mlcc-ec.do) 另取 [LTspice macOS](https://www.analog.com/en/resources/design-tools-and-calculators/ltspice-simulator.html) 使用的原厂格式，存于 [本地目录](vendor/Samsung/LTspice/)。将所选同名 `.asy` 和 `.mod` 与独立 LTspice 图纸放在同一工作目录，用该符号放置器件。已核对 ModelFile、SpiceModel 和文件名。原生 .mod 也有加密标记，仍须实测 Mac 版能否加载。

## TPS22918 负载开关

[ngspice 手册 §12.11](https://ngspice.sourceforge.io/docs/ngspice-manual.pdf#page=376) 说明 ps 兼容模式作用于 `.include` 引入的库。适配副本 [TPS22918_ps.lib](compat/TPS22918_ps.lib) 规范了锁存器初值、地端名称和 6 个 VSWITCH 声明。3 个低电平导通的开关交换了控制端，并同时对两个门限取负，保持各端点电阻。第六脚接节点 0，原库内部也引用 0。TABLE、IF、逻辑表达式及 POLY 仍依赖解释器支持。已在本机 Homebrew 安装目录看到 analog.cm、spice2poly.cm 和相应的 spinit 配置。

原理图完成后，若嘉立创无法在读入前设置兼容模式，在独立版 ngspice 新会话中按下列顺序加载[单体网表](../validation/compat/tps22918.cir)。仅在该会话使用 ps，避免影响其他库。

```text
set ngbehavior=ps
source validation/compat/tps22918.cir
```

先查解析警告，再比较启停波形。用例的 3.3 V、1 nF CT、100 Ω 放电电阻及 1 µF 并联 100 Ω 负载仅为测试条件。若控制极性、延迟、压降或放电异常，用 TI 原版 PSpice 同条件对照。该库不含温度效应。

## 第 21–41 页新增原厂库

以下三份适配副本与 TPS22918 一样，均在加载前设置 `ngbehavior=ps`。每一份先用独立网表，避免同名辅助子电路冲突。例如 TPS2553 和 TPS22918 都含有 COMP_BASIC_GEN 等定义。不能将整套副本一起导入。转换保留原始引脚顺序，地端 GND 在副本中写作 G_RETURN，均接 0。

| 本地适配副本 | 原始入口与端序 | 改动与边界 |
| --- | --- | --- |
| [TPS2553_ps.lib](compat/TPS2553_ps.lib) | [SLVM425B](https://www.ti.com/lit/zip/SLVM425) 1.00，TPS2553_TRANS，IN GND EN PWPD FAULT_B ILIM OUT | 修正 .IC 格式、规范五个 VSWITCH。将 XNOR 控制门中的 PSpice 逻辑异或改写为两侧比较结果不等，避免 ngspice 按幂运算处理。[同条件复测](../results/core-45/polarity.csv)通过后才采用输出。该模型由 Q1 产品页提供，库名为通用型号。PWPD 在库内仅见于接口声明，独立测试时接 0。DBV 六脚封装不可按七端口顺排，不能据此验证车规温度范围 |
| [SN74LVC1T45_ps.lib](compat/SN74LVC1T45_ps.lib) | [SCEM546A](https://www.ti.com/lit/zip/SCEM546) 1.0，SN74LVC1T45，VCCA GND A VCCB DIR B | 规范续行和 .ends，保留供电相关延迟表达式。如不能加载，回到 TINA-TI 原包。B 和 DIR 次序与某些封装符号不同，按功能接线 |
| [SN74LVC1G07_ps.lib](compat/SN74LVC1G07_ps.lib) | [SCAM106](https://www.ti.com/lit/zip/SCAM106) 2.0，SN74LVC1G07，Y A VCC AGND | 避开 AND 等参数名与逻辑运算符冲突，按文件内 .PARAM 的 6.5 V 和 5.5 V 展开开关门限。仅用于 25 °C 典型行为，接外部上拉，核查 VCC 接近零时表达式的除零风险 |

[SCEM571](https://www.ti.com/lit/zip/SCEM571) 1.0 的 PSpice 库也叫 SN74LVC1G07，端序为 NC A GND Y VCC，VDD 参数默认为 5 V。只在原生 PSpice 对照时单独使用，按实际供电调整 VDD。两款逻辑芯片的 HSPICE 包 [SCEJ231](https://www.ti.com/lit/zip/SCEJ231) 和 [SCAJ005](https://www.ti.com/lit/zip/SCAJ005) 含 .prot FREELIB 保护段，应交由兼容的 HSPICE 读取。明文行为库不能代替晶体管级验证。

## TPS22975 与 TPS22975N

[TI TPS22975 产品页](https://www.ti.com/product/TPS22975) 把 [SLVMBO6A](https://www.ti.com/lit/zip/SLVMBO6) 标为 TPS22975。再次下载后，包内仍是 SLVMBO8/TPS4H000B_Q1_TRANS.LIB，库头型号相同，已排除。U3702 默认使用 [BP_TPS22975](interfaces.md#u3702-的型号与时序)。

另存 [TI SLVMBP1A](https://www.ti.com/lit/zip/SLVMBP1) 及其中的原始库到 [本地参考目录](vendor/reference-only/TI/TPS22975N/)。库头标明 2016-06-21、Final 1.00、PSpice 16.2，型号 TPS22975N。此库没有关断放电和温度模型。原库 IQ 行为源经内部独立电源取电，不能将外部 VBIAS 支路的电流直接视为完整静态电流。

[适配副本](compat/TPS22975N_reference_ps.lib) 保留 TPS22975N_TRANS 名称。归一化 3 个 VSWITCH，低有效的一个交换控制端并反转门限。整理空续行、零伏检测源和嵌套表达式，地端使用 G_RETURN。[独立网表](../validation/compat/tps22975n-reference.cir) 按 CT、ON、VIN_0、VIN_1、VOUT_0、VOUT_1、PAD、VBIAS、G_RETURN 顺序调用，外接 1 nF。与 TPS22918 一样，加载前先在独立会话设置 ngbehavior=ps。只在相同外接条件下比较导通期间波形，N 型不能作为 U3702 关断放电的判据。

## HCM0703-4R7-R 电感

- [LTspice 对照副本](compat/HCM0703-4R7-R_lt.lib) 只移除 .backanno、将 .end 改为 .ends 并添加注释，保留原厂 12 个开关。
- [ngspice 近似副本](compat/HCM0703-4R7-R_approx.lib) 保留全部无源元件及连接。[ADI 的开关说明](https://www.analog.com/en/resources/analog-dialogue/articles/how-to-add-a-voltage-controlled-switch.html) 指出负 Vh 产生平滑过渡。此处假设过渡区为 Vt ± |Vh|，把区间内的控制电压归一为 0–1 的 s，以 s²(3−2s) 在关断和导通两端的对数电导之间插值。保留 SW2、SW3 的反向电阻变化。插值属于工程近似。
- [单体网表](../validation/compat/hcm0703.cir) 使用 0–5 A 人工斜坡。两种引擎分别只载入对应副本，比较同一电流下的端电压、拐点与恢复过程。未验证前沿用 BP_HCM0703_4R7 估算小信号和直流损耗。禁止串接到已省略开关节点的平均降压器输出上来推断真实开关纹波。

## TPS259474A 电子保险丝

[TI 启动示例](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/196/TPS259474L.pdf) 指定 PSpice 17.2 及以上。库有 `$ENCRYPTED_LIB` 标记，无法用常规语法转换给 ngspice 或 LTspice。需要原厂保护行为时，优先在 Windows 上的 [PSpice for TI](https://www.ti.com/tool/PSPICE-FOR-TI) 查找相应器件及测试工程，也可在兼容的 Cadence PSpice 打开原包中的 `TPS25947x_PSPICE_TRANS/TPS25947x_TRANS.opj`。本地未验证该工程的导入。

必须设 `TPS259474ARPW=1`，其余五个型号开关全部为 0，尤其要关闭默认的 `TPS259470ARPW=1`。474A 锁定后，AUXOFF_PG 接 PG，FLTB_PGTH 接 PGTH，OVLO_OVCSEL 接 OVLO。原厂十端口模型应按原图接回外围元件，与七端口自建模型的参数映射不同。自建模型只估算输入门限、上电、过流计时和重试，不能判定快速短路、热保护或反接尖峰是否合格。
