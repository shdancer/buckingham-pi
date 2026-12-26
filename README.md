# Buckingham Pi

Buckingham Pi 是一个基于瑞芯微 RK3576 的 Linux 单板计算机（SBC）项目。目标是从 SoC、内存和供电电路开始，自主完成一体板的原理图、PCB、启动引导与 Linux 适配，做出能稳定启动、方便调试的小批量原型。

## 首版目标

首版优先评估 100 mm × 100 mm 以内的六层 PCB。原理图与 PCB 使用嘉立创 EDA 专业版设计，打样时分别核算物料、制板和贴装费用。

[首版整板规格](spec/README.md) 已定稿。首版采用独立 DC 供电，提供 3 个 USB Type-A 和 1 个 USB Type-C，保留独立的 USB 烧录路径。[首选器件与引脚分配](docs/rk3576-resources.md) 可在设计阶段调整，板框和叠层仍需结合实际布线验证。

## A0 原理图与 PCB 迁移

用嘉立创 EDA 专业版打开 [Buckingham-Pi.eprj3](design/Buckingham-Pi/Buckingham-Pi.eprj3)，移动时保留整个目录。当前 PCB 迁移基线 **51-window** 共 51 页，保留图号 01–45、49–54。拟装 993 颗。第 54 页补充 USB_RAW 过欠压检测、Type-C 开关状态反馈与 NVMe 复位控制，保留 HUSB311、独立 DC 和 OTG0 下载路径。

两次重开检查均为 ERC 0 错误、0 警告。[独立仿真](simulation/window51.md)复核了首次开源过压、掉电恢复和 SSD 复位。**可供 PCB 迁移，尚未放行投板或直连电脑。** 首启门限交叠、短脉冲和采样后才接入的外源须用限流夹具验证。

[接线与验收](docs/recovery-a0.md) · [图页索引](docs/schematic-a0.md) · [BOM](docs/parts-a0.csv) · [回读网表](simulation/netlists/A0/51-window/source.json) · [接口](docs/interfaces-a0.md) · [排针](docs/expansion-a0.csv)

[六层 PCB R7](docs/pcb-a0-r7.md)沿用原 53 页网表。主原理图工程的 PCB 为空，迁移时从最新试排副本出发，按[逐位号差异](docs/r7-to-51-window.csv)复核受影响的电源、控制线、器件身份和封装。禁止混用两版生产文件。板框、热、瞬态、600 mA VCONN 预算及 12 V / 10 A 供电均待实测。

Buckingham Pi 设计助手（本地目录 `design/buckingham-pi-tools/`）是配套的嘉立创 EDA 专业版扩展。当前版本仅提供「关于设计助手」菜单，用于验证扩展的构建、导入和加载。

## 目录

| 目录 | 内容 |
| --- | --- |
| [spec/](spec/) | 整板规格、接口资源分配和验收标准 |
| [design/](design/) | 原理图、PCB、器件库与 BOM |
| [bootloader/](bootloader/) | 启动链、U-Boot 和烧录配置 |
| [kernel/](kernel/) | Linux 设备树、内核配置和驱动适配 |
| [docs/](docs/) | 设计决策、上电调试与测试记录 |
| `reference/` | 本地芯片手册、参考设计与资料索引，不随 Git 仓库分发 |
