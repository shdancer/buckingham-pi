# A0 第 42 页修订与模型范围

本次按 [嘉立创工程](../../design/Buckingham-Pi/sch/Buckingham-Pi/)、[选料表](../../docs/parts-a0.csv) 及导出网表核对。41 页版的 858 个位号仍在，新增 39 个，其中 35 个器件和 4 个测试点。当前 897 项中 809 项有模型入口，包括通用阻容与简化负载。63 个测试点、19 个不装件、2 个接地孔不单独建模。U1、U3、U4 只看外围，D202 等待选型。下文均为模型输入或检查目标，尚未运行仿真。

## 变动核对

| 位置 | 本版接法和测试范围 |
| --- | --- |
| 06、08、13 页 | J601 按 2.54-1*3P针 识别。U801 的 R802/R803 为 39.2 kΩ / 15 kΩ，C802 为 620 pF。U802 的 R806 为 110 kΩ。两路预稳压目标 2.168 V、约 1.1455 V。DC_READY 的 R1301/R1302 改为 140 kΩ / 24.9 kΩ，已接入电子保险丝用例 |
| 09、18、21、22、34 页 | 新增 C944、C2112、R2201、C3404、C3405。C2110、C2111 改为 4.7 µF，C1805、C1807、C2108、C2109、C3401、C3402 改用村田候选料号 |
| 23 页 | 新增 U2302、R2306、C2310、C2311。C2307–09 改用村田候选。R2303 改为 2.2 kΩ，另加 10 kΩ 内部下拉压力场景。U2302 使用 [TI SCAM106](https://www.ti.com/lit/zip/SCAM106) 四端库 Y/A/VCC/AGND，对应 4/2/5/3 脚，1 悬空。R2306 下拉 10 kΩ，CH334H 按 V2.91 第 11、19、26 页取约 25 kΩ 上拉。50 Ω 驱动、20 pF 负载为假设，掉电高阻与 CDP 模式需实测 |
| 29、31 页 | 新增 Y2901、Y3101 与 C2903/04、C3103/04，两个网络相同，测试取第一路 |
| 42 页 | U4201/02、R4201–11、C4201–07 和 TP4201–04。两路输入并接 PRE_PLDO_2V16。TP4201–04 顺序为 0.85 V、PG85、1.8 V、PG18 |

## TPS7A91

[TI SBVS282A](https://www.ti.com/lit/ds/symlink/tps7a91.pdf) 第 3–6、15、17、21–22 页与[电源复核](../../docs/power-review-a0.md)为接线及参数依据。原厂和自建模型每次只用一种。

- [TI SBVM661](https://www.ti.com/lit/zip/SBVM661) 的 TPS7A91_TRANS 为 Final 1.00，2016-11-28，PSpice 16.2.0.p001，依据初版 SBVS282。[原厂对照用例](../validation/compat/tps7a91.cir)的端序为 IN0、IN1、EN、OUT0、OUT1、FB、PG、NRSS、AGND、SS_CTRL、PAD，分别接 9、10、7、1、2、3、5、8、4、6、11。原库未模拟温度、静态及关断电流，PSRR 只到首个极点和零点。EN 内部 1 MΩ 会影响分压。另存 [SBVM662](https://www.ti.com/lit/zip/SBVM662) 加密工程原包，供 PSpice 对照。
- [适配副本](compat/TPS7A91_ps.lib) 只从明文版生成。规范三个 VSWITCH 和重复花括号，给公共辅助模型加前缀。PG 开关保留 Ron=1 GΩ、Roff=1 Ω 的反向阻值关系。板上 PAD、AGND、SS_CTRL 全接 0，删除会在 0 与 0 之间短接的 PAD 零伏源。需 ngbehavior=ps 和 XSPICE，尚未确认 TABLE、表达式及开关过渡行为。
- [BP_TPS7A91](custom/tps7a91.lib) 接 VIN、EN、OUT、FB、PG、NR、G。并合两组电源脚，限于 SS_CTRL 接地。UVLO 上升取典型 1.31 V，回差 0.29 V。EN 取 0.4–1.1 V 区间中点，可扫 ven。10 nF NR 电容按 6.2 µA 充至 0.8 V 的 97%，再经 280 kΩ 补足。建议扫 4–9 µA。关断 NR 复位 1 kΩ、跨导 500 S 是数值假设。
- PG 按 FB 下降到 88.9% 拉低，上升到 89.9% 释放。建议扫 pgfall=0.82–0.93。按 1 mA 时 0.4 V 上限折算 400 Ω，VIN 低于 1.4 V 时假定高阻。关断时约 250 Ω 放电。压差按 1 A 下 200 mV 上限线性化，限流取输出降至目标 90% 时典型 1.7 A。地电流默认 2.1 mA 对应 6.5 V、5 mA 负载，预算另扫 4 mA。反馈漏电可扫 ±100 nA。不能预测短路、反灌、热关断、噪声或环路稳定性。
- [自建用例](../validation/analog-rails.cir) 带 U801 平均模型，PLDO1–3 合并负载先取 0.4 A，压力场景改为 1.1 A。原厂用例用理想预稳压源。两版均用独立激励模拟 PLDO1、PLDO4 相隔 2 ms，PLDO4 先撤。R4205、R4206、R4207、C4207 保留在 PG85 与 EN18 路径上。0.85 V、1.8 V 轨分别叠加 200、520 mA 人工负载，均含经 0.1 Ω 的 100 mA 分支。两版输入不同，比较器件波形前应统一输入。输出电容先用标称值，须补做降额场景。不能据此放行关机顺序。

## 晶体和铝电解

- [LIMING Rev1 第 4 页](../../reference/components/Sequence-review-A0/LIMING_3225-25-12-10-10_4B_Rev1.pdf) 给出 25 MHz、CL 12 pF、C0 ≤3 pF、串联电阻 ≤40 Ω、25 °C 初始频差 ±10 ppm。BP_LIMING_25M 取上限，动容假设 5 fF，动感由 BP_BVD 校准。只接 1、3 脚，外壳 2、4 接地。18 pF 两只串联等效 9 pF，另假设差模杂散 3 pF。仅查负载牵引，不能验证起振、驱动或频差。
- [KNSCHA SHG 第 2 页表 1](../../reference/components/Interfaces-A0/C2833300.pdf) 对应 C2602、C2605、C2608。BP_01EC1801 正极在前，220 µF ±20%、16 V。按 20 °C、120 Hz 的 tanδ 上限 0.16 与标称容量换算 ESR 约 0.965 Ω。16 V 加压两分钟漏电上限 35.2 µA，线性等效约 455 kΩ。实际 5 V 下两项均待测。100 kHz 阻抗上限 1 Ω 不能直接当作 ESR。模型只作低频充放电估算，不判断反接、温升及纹波寿命。

## 偏压与替换

[三星 WebLib 5.0](https://weblib.samsungsem.com/mlcc/mlcc-ec.do) 的[偏压索引](samsung-bias.csv)按 14 款候选料号列出 60 个工作点。示例为 Simple 库单个 C1 的拟合参数，不能作为整颗有效容量或保证下限。

| 位置 | 工况 | C1 |
| --- | --- | --- |
| C4201、C4204 | 22 µF，2.168 V | 13.1561 µF |
| C4203 | 22 µF，0.85 V | 14.9535 µF |
| C4206 | 22 µF，1.8 V | 13.7332 µF |
| C944 | 47 µF，按 0.85 V 场景 | 26.2528 µF |

[村田 GRM v79](https://www.murata.com/tool/data/spicedata/netlist-mlcc) 的 GRM033R60J105MEA2、GRM033R61A104KE15、GRM033R61A105ME44 分别对应 4、62、27 个位号，模型名省略包装尾码 D。原厂文件标注 25 °C、0 V、100 Hz–6 GHz、小信号。另有 16 只 [GRM188R61A106KE69D](https://www.lcsc.com/product-detail/C77044.html) 未在 v79 找到同料号，继续使用 BP_MLCC，不代入 ME69 或 B31 系列。

[固定偏压对照](../validation/compat/mlcc-ac.cir)和 [LTspice 交互版 C4203](../validation/ltspice/c4203.cir)均待运行。对比时按同一工作点下端口导纳虚部除以角频率求并联等效容量，只在容性频段解释该值。原厂库与标称电容二选一，避免重复计入。
