# Buckingham Pi

Buckingham Pi 是一个基于瑞芯微 RK3576 的 Linux 单板计算机（SBC）项目。目标是从 SoC、内存和供电电路开始，自主完成一体板的原理图、PCB、启动引导与 Linux 适配，做出能稳定启动、方便调试的小批量原型。

## 首版目标

首版优先评估 100 mm × 100 mm 以内的六层 PCB。原理图与 PCB 使用嘉立创 EDA 专业版设计，打样时分别核算物料、制板和贴装费用。

[首版整板规格](spec/README.md) 已定稿。首版采用独立 DC 供电，提供 3 个 USB Type-A 和 1 个 USB Type-C，保留独立的 USB 烧录路径。[首选器件与引脚分配](docs/rk3576-resources.md) 可在设计阶段调整，板框和叠层仍需结合实际布线验证。

用嘉立创 EDA 专业版打开 [Buckingham-Pi.eprj3](design/Buckingham-Pi/Buckingham-Pi.eprj3)，移动工程时保留整个目录。A0 已完成 53 页原理图初稿，覆盖电源、启动、LPDDR4X、UFS、USB 3A+1C、NVMe、双千兆、HDMI、Wi-Fi、蓝牙、扩展和调试。本轮整板 ERC 为 0 错误、0 警告。保留 HUSB311，增加 USB 公共保护、Type-C 供电状态反馈、掉电隔离、近端去耦与双网复位保持。独立 DC 输入暂选 XT30PW-M。暂按 12 V / 10 A 电源评估，尚未验证瞬态、热稳态或关断时序。未布局布线或实板验证。见[HDMI 热插拔与隔离](docs/hdmi-control-a0.md)、[双千兆与复位](docs/ethernet-a0.md)、[保护和时序修订](docs/protection-revision-a0.md)、[并发功率预算](docs/power-budget-a0.md)、[系统 5 V 保护](docs/system-protection-a0.md)、[USB 与 HDMI 保护](docs/port-protection-a0.md)、[供电复核](docs/power-review-a0.md)、[时序复核](docs/sequence-review-a0.md)、[图页索引与检查记录](docs/schematic-a0.md)、[接口说明](docs/interfaces-a0.md)、[排针表](docs/expansion-a0.csv)和[器件与商城对照表](docs/parts-a0.csv)。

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
