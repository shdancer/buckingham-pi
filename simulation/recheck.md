# A0 53 页模型修正和 P0、P1 补测

基线为[53 页网表](netlists/A0/53/source.json) `d0bdd1bc` 和 [BOM](netlists/A0/53/bom.csv) `a271a29a`。112 份[原矩阵重跑](reports/recheck53/matrix.csv)和 189 份[补测](reports/recheck53/runs.csv)均求解到终点，合计 301 份 ngspice 网表。LTspice 对两份高侧故障的 [32 个峰值](reports/recheck53/compare.csv)最大差 17.71 µV。交叉求解使用同一组假设。测试有意包含失效分支，求解完成不代表全部电气条件合格。

## 最需要跟进的四件事

| 项目 | 仿真证据 | 建议 |
|---|---|---|
| HDMI 热插拔检测 | AK2 默认下拉与 R3412 47 kΩ 分压，10/47/100 kΩ 时高态分别约 0.579/1.650/2.245 V。关下拉约 3.30 V。[扫描和分压复算](reports/recheck53/pulls.csv) | 在读取 HPD 前明确禁用内部下拉，核实复用功能是否覆盖原偏置。检查 U-Boot、Linux 接管和唤醒。若要求默认即有效，再算外拉和低态灌电流 |
| CEC 失电 | 假设显示器 3.3 V 经 27 kΩ 上拉，USB_5V 保留、3.3 V S0 失电时 Q3403 仍导通。高阻接收端约 1.65 V，R3408 向失电轨约 61 µA。另假设 0.45 V 加 20 Ω 钳位，TX_CEC 约 0.452 V、钳位电流约 88 µA。[路径](reports/recheck53/paths.csv) | 先确认是否存在此电源组合及关机 CEC 需求，再核失电容限、门控与隔离。测 Q3403 栅、TX_CEC、HD_CEC 和 S0 残压。未证明过应力 |
| 双网口 | 1.62 V、4.7 kΩ 上拉、22 Ω 串阻及 U1 默认 10 kΩ 下拉时，RXD0/2/3 约 1.103 V，低于表 58 的 1.2 V 输入高门限。PHY 内部偏置未量化。先断 S0 时复位仍可能维持高态 | 按[设计记录](../docs/ethernet-a0.md)先配置 RX 无上下拉再释放硬复位，读回地址和延时。关机先拉低两口复位，再撤电。核对上电首次采样 |
| USB 负载与重试 | A1 对地短路且无告警，C 仍开。故障检测或过早重试会改变结果。无 CC 变化强并低压吸电源，模型仍向外输出 | 分开测试硬短、持续过载和双向电流。用限流隔离夹具。等待 VBUS 放空、许可恢复，再发新请求，实测驱动时序 |

引脚偏置来自本地 RK3576 PinOut V1.0 的 05.PinOut List，并按[芯片手册 V1.6 表 3-3](https://files.seeedstudio.com/wiki/reComputer_RK/Documents/recomputer_rk3576/RK3576_datasheet_V1.6.pdf)取 3.3 V 下拉 10–100 kΩ、1.8 V 下拉 10–50 kΩ。3.3 V GPIO 高电平下限按 CMOS 2.0 V、施密特 2.1 V 筛查。功能切换后是否沿用默认上下拉有待软件读回。表中控件是复核建议，未修改正式设计。

## 修正与旧结论的适用范围

[修正库](models/custom/protection53.lib)与[接入脚本](scripts/fixed53.py)供 53 页默认回归使用。先前 [45 页模型](validation/a0-45/typec.cir)和[问题复现](audit-a0.md)保留用于追溯，不应用于新设计签核。

- **U4505、U4806**　依据 [SN74LVC1G74 表 8-1](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf)，保持态改为静态反馈。1 ns 时间常数用于数值跟踪，低于 1.5 V 假设复位。两个[17 秒用例](reports/recheck53/ff.csv)检查时钟保持高和低、改变 D、异步清除、解除清除、掉电和新沿。两个步长上限下[持续供电至 10 秒](reports/recheck53/dwell.csv)，50 ms 后 VBUS 最低 5.078 V。原 6.83 秒掉锁为模型错误。未模拟亚稳态、时钟毛刺容限或真实上电初态。
- **U2601、U2604**　按 [TPS25947 SLVSFC9C §§6.5、6.6、7.3](https://www.ti.com/lit/ds/symlink/tps25947.pdf)区分首次使能、过压恢复和反向阻断恢复。VIN 欠压开关点 2.53/2.42 V，EN 与 OV 分压端 1.20/1.09 V。过压时保持使能，解除后按典型 90 µs 等待再限流恢复。反向比较器用 29.3/104.1 mV 和 50 µs。瞬时阻断和 45 mΩ 为近似。1.9 V 以下折返比例仅作扫描。未建最初反向脉冲、热关断和重试状态机。两种告警均漏检时，41 ms 后 VBUS 重回 4 V 从旧模型 2.009 ms 改为约 0.119 ms。该值对折返及负载敏感，不能作为产品保证。
- **端口**　A1 与 A2/A3 共用使能。32 ms 时禁止组均约 0 V，允许组约 5.10 V。[18 个带载网表](reports/recheck53/rails.csv)在指定开通时序下覆盖 36 个采样点，公共母线最低 4.873 V，A1 和 C 约 4.832 V，未含完整连接器及线缆。两路 34.8 kΩ / 10 kΩ 同比 OV 分压在该组共用等效节点。C 的独立 EN 仅在带载矩阵预设，联锁使用实际门极。
- **告警与复供**　历史 SHORT 改名 noalert，仅查无告警分支。[新增联合故障](reports/recheck53/joint.csv)从 3.476 A 工作点开始，44 ms 将 A1 原负载切换到 50 mΩ 或 3.3 Ω。硬短无告警下，折返比例 0.4/0.6/1 时支路稳态电流 0.444/0.667/1.111 A，C 门极保持约 1.636 V。外加报告及持续过载报告组约 0.401 ms 撤门，包含刻意设定的 0.4 ms 检测延时。短路支路与电容放电电流分列。缺线束电感、触点和去耦高频参数，峰值列仅用于识别电流来源。U5301 使用限流包络、OV 滞回和标称报告延迟，依据 [TPS25948 SLVSGT9D](https://www.ti.com/lit/ds/symlink/tps25948.pdf)。硬短是否报告以实测为准。
- **方向与重试**　[方向表](reports/recheck53/direction.csv)中 intoPeer 正值为板向对端供电，USB 列按电压源正端流入为正。预带电和撤门后接入 5 V 时对端供给约 1.05 mA 检测及泄放电流。CC 始终有效且强并 5 V、对端串联约 0.2 Ω 时仍向外送约 0.408 A。未模拟对端的真实吸电能力。正常撤请求后[有载重试](reports/recheck53/retry.csv)标称低电平 40 ms 未开、41 ms 可开，慢组 53 ms 未开、54 ms 可开。[空载](reports/recheck53/empty.csv) 4.9 µF 时 50 ms 未开、60 ms 可开。重试还取决于实际电容、[短脉冲](reports/recheck53/pulse.csv)和[故障状态](reports/recheck53/tc.csv)。原矩阵部分告警仍独立注入，联合测试另用通路状态产生 AUX。
- **监控器**　按 [TPS3808 SBVS050K](https://www.ti.com/lit/ds/symlink/tps3808.pdf)，用实际分压、MR 和供电取代 U4601–03、U5201 的指定复位输出。负向 0.405 V，典型迟滞 1.5%，SENSE、MR 典型响应 20 µs、150 ns，MR 切换点假设 0.5 VDD。CT 开路用 12/20/28 ms，100 pF 取 1.25 ms。低于 1.7 V 禁止释放、低于 0.8 V 假设高阻。全温 ±2% 门限与滞回上界另见[旧角落扫描](reports/A0/52/supervisors.csv)。本轮不把典型延迟当成极限。

## P0 联动验证

| 局部测试 | 结果及限制 |
|---|---|
| [电源键、RESET_L、热关断、中断](reports/recheck53/powerkey.csv) | [RK806S V1.5 表 4-3](https://rockchip.fr/RK806S%20datasheet%20V1.5.pdf)和 PWRON 约 45 kΩ，按键激励含回弹。连续低电平约 26.39 ms，松开至 70% 约 5.41 ms。复位 RC 160–240 nF，10 kΩ 外拉，另取默认内部上拉 10/50 kΩ 或关断。冷启/1 ms 断电重启从 PMIC 释放至 70% 约 0.96–2.89 ms。热关断和按键下拉至 30% 分别约 2.46–3.45、22.12–31.65 µs。U1.1T21 默认内部上拉，10/50 kΩ 均能在本例释放 PMIC_INT_L。未预测 OTP 或 ROM 动作 |
| [网口供电、两路复位](reports/recheck53/phy.csv)与[掉电角落](reports/recheck53/keep.csv) | S0 到 2.97 V 后约 12.05–28.05 ms，复位才升至 2.0 V。先撤 MR 或 1.8 V 一毫秒，掉电后复位峰值约 16 mV。S0 先掉且 GPIO 未预拉低，复位在掉电起点仍约 3.316 V。每口 1 V 核心按 5.2 µF 独立被动放电，10 kΩ、100 kΩ 时 100 ms 后仍约 0.146、0.825 V。真实内部放电未知，不可据此缩短重启间隔 |
| [绑带和 MDIO](reports/recheck53/strap.csv) | [RTL8211F Rev.1.4 §7.11.2](https://datasheet.lcsc.com/datasheet/pdf/7023c5bb6713a670a415e3c449e0d974.pdf?productCode=C187932)写 1.5 kΩ，RK3576 指南允许 1.5–1.8 kΩ。100 pF、不加内拉时，1.8/1.5 kΩ 释放至 1.2 V 分别约 197/164 ns，低态约 0.99/1.19 mA。建议复核 R2921、R3121 取 1.5 kΩ。与 MDC 的实际相位另测。绑带表中相反方向偏置为压力对照，实际默认下拉看 pulls.csv |
| [Hub 复位、绑带及 OC](reports/recheck53/hub.csv) | GPIO 在供电就绪后保持 2/5/20 ms，低脉宽均超过 4 µs，SELF/GANG 在假设 10 µA 对向漏电时约 3.20/0.047 V。OC 空闲约 3.0 V，报告低约 3.3 mV。外部复位不等于约 5–14 ms 内部 POR 结束。尚须观察枚举和 Hub 实际采样 |
| [U3702 偏置与回流](reports/recheck53/io33.csv) | 在同源 3.316 V 偏置下使用独立参数，10%–90% 约 2.15 ms。预稳压 46 µF、22/100 Ω，额外保持 0/1/5 ms，对照开路与假设体二极管。EN 低至偏置跌至 2.5 V 最短约 0.285 ms。限于指定掉电波形。二极管 Is=1 nA、n=1.5、Rs=0.2 Ω 为灵敏度假设，不能确认器件反灌额定值 |
| [跨电源域](reports/recheck53/paths.csv) | 在接收端电源被固定为零、假设 0.45 V 加 20 Ω 钳位时，单线 MDIO、RX、3.3 V 和 1.8 V 外置 4.7 kΩ 上拉的注入约 742/285/604/286 µA。无钳位另列。缺真实钳位特性，不用这些数值判损坏 |

## P1 外设补测

- [HDMI](reports/recheck53/hdmi.csv)测 HPD 双反、CEC 双向、DDC 及四种电源状态。2SK3018 门限取 0.8/1.4/2 V。无内部下拉时 HPD 正常高约 3.3 V。DDC 双向释放见[前次审查](audit-a0.md)。[I²C](reports/recheck53/i2c.csv)补测两种电压、2.2/4.7 kΩ 和外部并联上拉、50/100/200 pF。4.7 kΩ、100 pF 单拉约 398 ns，并第二只 4.7 kΩ 后约 199 ns。先确认实际负载与低态能力。
- [NVMe](reports/recheck53/nvme.csv)按 [TI SN74LVC1T45 的电源隔离功能](https://www.ti.com/lit/ds/symlink/sn74lvc1t45.pdf)作独立高阻包络，两端各自先上/先掉。转换后的 TI 宏在双电源斜坡下不收敛，[单侧静态对照](reports/recheck53/nv_static.csv)中 A=1.8 V、B=0 V，47 kΩ 上拉仍仅 40 µV，与掉电高阻预期冲突，排除该宏在掉电区的结论。替代模型只在两侧均超过 1.65 V 时使能，20 Ω 为假设。CLKREQ# 芯片侧若高阻且保留默认下拉，10–50 kΩ 令 47 kΩ 上拉仅达 0.316–0.928 V。先核 pinctrl。微秒级压缩激励只检查先后关系，未验收 PCIe 参考时钟和复位规范。
- [无线电源与唤醒](reports/recheck53/wake.csv)使用 TPS22918、U5101 和外部 GPIO 激励。该例 VDDIO 在 6.637 ms 达 1.68 V，4 ms 使能早约 2.63 ms，8 ms 使能晚约 1.37 ms。使能与三根唤醒线仅测电平及排序。[LPO](reports/recheck53/lpo.csv)给定 32.768 kHz、30/50/70% 占空比、22 Ω、100 kΩ 和 5 pF 输入边界。停源后无时钟，保持时高电平约 1.8 V。未验证主控真的在深睡保留该源。依据本地 AP6275S Rev.2.7 §§7、8.1。
- [UFS](reports/recheck53/ufs.csv)双路 TPS22918 复测，VCCQ2/VCC 由 0.3 V 至下限约 0.211/0.357 ms，4 µs 负载下 Q2 约 1.767 V，理想额定源。给定参考时钟有效和复位释放标记，最小先后间隔约 79 µs。未使用芯片模型，不能证明固件释放时刻。[SD](reports/recheck53/sd.csv)采用新 9.5 µF IO 容量及指定 3.3→1.8 V 斜坡。默认不装信号外拉，卡附加 0/47/100 µF 时断电到 0.3 V 约 2.27/7.57/13.54 ms。假装五路 10 kΩ 仅检验掉电注入。关断前先释放 CMD/DAT 及上拉。
- [晶体电容扫描](reports/recheck53/xtal.csv)使用 5 套参数覆盖 6 颗，外部电容 ±5%，动容 3/5/7 fF。RK3576 V1.6 与指南 V1.1、[CH334H V2.91 §6.1](https://datasheet.lcsc.com/datasheet/pdf/77721fceaa29165ba79c58173b46c67f.pdf?productCode=C3034270)、RTL8211F Rev.1.4 §10.3 和 AP6275S Rev.2.7 §7 均未查到足以建立内部放大器的参数。按要求跳过有源起振。Hub 手册建议免外容，但按每脚片内约 16 pF、各外接 20 pF、总杂散 2 pF，等效约 20 pF，符合所选 Y2501 的 CL。去掉两只外容约 10 pF。建议保留调试位，不凭无源模型删容。其它晶体以总附加 3 pF 作灵敏度分析，实际 Wi-Fi 引脚电容仍未知。

## 复跑和资料边界

从仓库根目录执行以下命令。需要 NumPy、ngspice 47 及[厂商索引](models/manifest.csv)对应的三份本地 TI 库，分别是 TPS2553、TPS22918、SN74LVC1T45。脚本校验文件指纹并仅在本地建立兼容副本。Mac 上已安装 LTspice 时可选 `--lt`。只复核已有输出时追加 `--check`。

```sh
python3 -B simulation/scripts/run_recheck.py --lt
python3 -B simulation/scripts/run_recheck.py --lt --check
```

原矩阵和补测分别写入本地 `results/rev53-fixed/` 与 `results/recheck/`。本次将小型 CSV 摘要放在 [reports/recheck53](reports/recheck53/)，原始波形、外部资料和调试文件留在本机。修正版优先于旧文中的模型结论。历史重放用 `BP_REPLAY_53=1 python3 -B simulation/scripts/run_rev53.py`，仅历史模式使用旧目录。脚本详见 [USB](scripts/recheck_usb.py)、[启动和网口](scripts/recheck_boot.py)、[低速接口](scripts/recheck_io.py)、[供电域及晶体](scripts/recheck_domains.py)。
