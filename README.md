# FTDI GPIO MCP

**Control FT232R GPIO on Windows from a desktop panel or an MCP client over Streamable HTTP.** Select a COM port, protect your debug adapter by serial number, and monitor pin levels and recent writes from the system tray app.

用同一个 Windows 桌面程序手动控制 FT232R，或让支持 MCP 的客户端读写引脚。比如，电脑接着两块 USB 转串口板时，可以保留一块接收调试日志，另一块用作 GPIO。先按序列号排除调试板，再选择 GPIO 板。

[快速开始](#快速开始) · [连接硬件](#连接硬件) · [MCP 接口](#mcp-接口) · [English guide](docs/english.md)

> **预览版** · 目标环境为 Windows 10/11 x64 和 FT232R。模拟驱动和 HTTP 测试通过，Windows 真机、系统托盘及物理电平尚待验证。

![FTDI GPIO MCP 桌面面板，左侧是设备和 HTTP 设置，右侧是引脚控制和操作记录](docs/desktop.png)

*Linux 图形测试环境中的界面预览，COM7 和 FTTEST 为模拟数据。*

## 推荐硬件与接线

常见的 **FT232R USB 转 TTL 串口模块**（例如 FT232RL）即可使用。把模块上的 **TX、RX 和 GND** 引出，分别对应面板里的 TXD、RXD 和公共地。进入 GPIO 模式后，TXD 和 RXD 都可以设为输入或输出，不能同时用作 UART。

- 断电后设置跳帽。如果模块的 3.3 V / 5 V 跳帽控制 **VCCIO**，请按目标板的逻辑电平选择档位。部分模块的跳帽只切换 VCC 供电输出，请查原理图或测量确认信号电平。
- 两块板各自供电时，连接公共地和需要的信号线即可，不要直接并接电源。先用全输入模式，避免两路输出相连。请勿把 RS-232 的正负电压直接接入 TTL 引脚。

## 快速开始

安装 Python 3.12 x64，在 PowerShell 中执行以下命令。模拟模式不需要 FTDI 驱动或开发板。

```powershell
git clone https://github.com/jaeckzeng/ftdi-gpio-mcp.git
cd ftdi-gpio-mcp
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-desktop.txt
.\.venv\Scripts\python.exe desktop.py
```

1. 选择「模拟设备」，勾选 TXD 作为输出，其余引脚保持输入。
2. 保持默认的本机监听地址，点击「保存并启动」。在右侧点 1 或 0，观察 TXD 的电平变化。模拟输入恒为 0。
3. 在 MCP 客户端中选择 Streamable HTTP，连接 `http://127.0.0.1:8765/mcp`。尝试让客户端读取全部引脚，再把 TXD 设为 1。

## MCP 接口

| 工具 | 参数示例 | 作用 |
| --- | --- | --- |
| `gpio_read` | `{}` | 返回模式、输出引脚列表、原始字节和各引脚电平 |
| `gpio_write` | `{"pin":"TXD","level":1}` | 对已配置的输出脚写 0 或 1，输入脚拒绝写入 |

本机按钮与 MCP 共用一个设备，写入按执行顺序生效。写入结果表示请求值，实际电平请用 `gpio_read` 读取。面板约每 300 ms 采样一次，可能漏掉短脉冲。最近一次 MCP 读取、MCP 写入与本机写入分别显示。

## 连接硬件

1. 安装 [FTDI D2XX 和 VCP 驱动](https://ftdichip.com/drivers/d2xx-drivers/)。桌面仅列出提供 COM 口、带序列号且 VID/PID 为 0403:6001 的候选设备。刷新不会切换模式。请核对实际芯片和接线。
2. 停止服务后选择调试串口，点「加入排除列表」。序列号不区分大小写，换 COM 号后仍生效，同号设备全部排除。「管理排除列表」可解除排除，无需插入设备。列表在当前用户的 %LOCALAPPDATA%\\FTDI-GPIO-MCP\\excluded.json 中。此设置限制本程序后续打开设备，无法阻止其他程序访问。
3. 选中 GPIO 专用 FT232R，断开负载，关闭占用该口的程序。点击「检测设备」并确认。程序核对 COM 口、序列号和 D2XX 类型，进入全输入异步 Bit Bang，采样一次，随后尝试复位至 UART 并关闭。检测不会发送 FT_Write，不会启动 HTTP，也无法鉴别真伪或验证输出驱动。
4. 确认 VCCIO 兼容并共地。先全输入试读，再配置输出。启动时输出初始目标为低电平。模式切换、关闭和掉电可能出现电平变化。避免输出相连，不用于安全关键负载。断开 MCP 或隐藏窗口不会复位输出。服务运行时无法修改排除列表或执行检测。

## 网络和后台

指定本机网卡 IPv4，允许来源使用逗号分隔的 CIDR，例如 192.168.1.0/24,10.0.0.8/32。局域网必须生成至少 32 字符的令牌，客户端发送 Authorization: Bearer <令牌>。明文 HTTP 只适合隔离的可信网络或加密 VPN。按需限制防火墙，避免暴露到公网。访问令牌不保存到磁盘。

双击托盘图标恢复窗口，右键可停止服务或退出。日志和桌面设置在 %LOCALAPPDATA%\\FTDI-GPIO-MCP 下。

## 开发与测试

停止服务并确保本地 8765 端口可用。运行 python test_devices.py、python test_acl.py 和 python test_service.py。模拟驱动测试覆盖排除、身份不匹配、全输入读取和错误清理。Linux 上仅测试后端可安装 requirements.txt。

独立命令行模式将 config.example.json 复制为 config.json 后执行 python server.py。此模式使用单独的配置，推荐保留 mock。真机模式要求 Windows 和正确序列号，建议同时指定 com 字段。桌面排除列表同样适用。

launcher.go 是便携包的可选启动器。它要求同目录有 runtime/python.exe、desktop.py 及其依赖。源码开发可直接运行 desktop.py。仓库不包含运行时、驱动或本机设置。
