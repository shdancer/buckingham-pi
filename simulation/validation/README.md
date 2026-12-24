# A0 模型验证计划

[第 45 页版保护仿真](../a0-45.md)已执行。网表在 [a0-45/](a0-45/)，使用独立等效电路。下表是此前准备的其他测试。

以下独立网表均已运行。ngspice 从 `simulation/` 解析相对路径。表内保留最初的检查目标，[第二轮报告](../core-45.md)说明实际结果、原图与独立用例的差别及复跑步骤。

| 网表 | 首轮检查 | 后续独立验证 |
| --- | --- | --- |
| [power.cir](power.cir) | 外接分压，以 0.6 V 参考核对 2.168、1.1455 V 以及两路 5.100 V。检查使能和上升顺序 | 扫基准、阻值和 FB 漏电。与厂商启动波形及样板实测比较，不能只对照所输入的标称值 |
| [analog-rails.cir](analog-rails.cir) | U801 与两路 TPS7A91，监测 PG85、EN18、输出和取样电阻压降 | 对比 [TI 用例](compat/tps7a91.cir)，先统一输入，再扫 EN、NR 和电容降额。见[修订说明](../models/revision42.md) |
| [usb-bulk.cir](usb-bulk.cir) | 一路 220 µF 铝电解和 100 nF 旁路，人工 2 ms 斜坡、100 mΩ 馈电 | 扫 ESR 和容量，不推断 USB 合规性 |
| [crystal-25.cir](crystal-25.cir) | 第一组 PHY 晶体与两只 18 pF、串联跳线和杂散 | 核对另一组并扫串阻，不能证明起振 |
| [switches.cir](switches.cir) | 卡开关按 100 Ω、0.1 µF 条件检查延迟及 10%–90% 时间。电子保险丝检查 PG、持续过流、切断、重试 | 对比 SGM2590D p4 不同 RILIM 行。U1201 分别试短于和长于消隐时间的过载。再换成真实输入阻抗、负载及电容 |
| [rails.cir](rails.cir) | 对照表 4-3 检查槽序、复位与启动分压，核对按键前后的 AIN 电压。BUCK4 带 100 mA 人工阶跃 | 将独立预稳压源换成 U801/U802，分别扫 vp4、时槽和负载。核对 VCCIO7 及 UFS 的独立供电顺序。用示波器确认实际时序 |
| [passive.cir](passive.cir) | 归一化直流扫描分别对应两只肖特基与 TVS 的端电压，比较正向曲线和双向端点。检查加载晶体的谐振位置 | 单独隔离每支电感，扩频比较阻抗与 SRF；以独立频点或实测检验拟合。晶体需另取实测动参数 |
| [contacts.cir](contacts.cir) | 核对开闭、接触压降、放电及独立的 8 A TLP 支路 | 改变接触电阻和弹跳波形。TLP 单点检查不等于浪涌测试 |
| [io-power.cir](io-power.cir) | 对比 U3702 重载支路的 10%–90% 时间和轻载放电，独立检查 CC、IRQ、复位上拉及电源负载 | 改用实际输出电容和负载，扫 EN 延迟。无线峰值和 PHY 供电压力为人工激励 |
| [io-dc.cir](io-dc.cir) | 扫低速 MOS 开关、红绿 LED、串联电感 DCR、HDMI 单触点及 0–50 mA 负载，独立支路扫 1–6 A 触发后模型 | 补回回流阻抗与实际负载，扫二极管低电流曲线和栅极阈值 |
| [magnetics.cir](magnetics.cir) | 单对激励，余下三对终端匹配，核对中心抽头和绕组方向 | 依次换对，检查差分相位。不能验证高速损耗与串扰 |
| [crystal-12.cir](crystal-12.cir) 和 [crystal-37.4.cir](crystal-37.4.cir) | 以单个等效负载 LCR 网络检查并联谐振 | 分开扫描负载和动参数，记录频偏。实测核对驱动和负阻裕量 |

初次运行前先看 [参数表](../models/parameters.csv) 中的假设。结果应记录引擎、版本、输入条件、参考值和偏差。对没有独立数据的行为只报告敏感性，不能标为器件验证通过。

另有六份[原厂库对照用例](../models/compatibility.md)，分别检查 [TPS22918](compat/tps22918.cir)、[TPS22975N 对照](compat/tps22975n-reference.cir)、[HCM0703](compat/hcm0703.cir)、[TPS7A91](compat/tps7a91.cir)、[Hub 开漏复位](compat/hub-reset.cir) 和 [MLCC 固定偏压](compat/mlcc-ac.cir)。它们依赖本地原厂库或适配副本。另有 [C4203 交互电容](ltspice/c4203.cir) 专供 LTspice，按网表文件所在目录解析路径。

## 现在可做的静态检查

在仓库根目录执行 `python3 simulation/scripts/check_models.py`。它只读图页属性、候选表、库文本和测试网表，检查位号、模型名、参数名、端口数量、重复实例及参数来源记录。带三位以上编号的 R、C 还会核对实例值。加 `--netlist <嘉立创导出JSON文件>` 后检查位号集合和第 42 页两份网表的接线。执行 `python3 simulation/scripts/prepare_compat.py` 核对本地原厂库并生成适配副本。脚本不检查求解器方言、收敛、波形或硬件正确性。图纸变化后先补齐新器件映射，复核后用 `--write` 更新 coverage.csv。
