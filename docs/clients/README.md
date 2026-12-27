# 在工程中配置 Codex 或 Cursor

先在 Windows 启动 FTDI GPIO MCP，选择模拟设备，给 TXD 填入 `update` 并勾为输出，给 RXD 填入 `ready` 并保持输入。点「保存并启动」。请在**要调试的工程**中配置客户端，例如 `D:\Firmware\BoardA`。模板不会在下载或启动程序时自动安装。

| 内容 | Codex | Cursor |
| --- | --- | --- |
| 本机 MCP | [config.toml](codex/config.toml) → `.codex/config.toml` | [mcp.json](cursor/mcp.json) → `.cursor/mcp.json` |
| 局域网替代模板 | [config.lan.toml](codex/config.lan.toml) | [mcp.lan.json](cursor/mcp.lan.json) |
| 操作说明 | [SKILL.md](codex/skills/ftdi-gpio/SKILL.md) → `.codex/skills/ftdi-gpio/SKILL.md` | [SKILL.md](cursor/skills/ftdi-gpio/SKILL.md) → `.cursor/skills/ftdi-gpio/SKILL.md` |
| 接线和术语表 | [GPIO.md](codex/GPIO.md) → `.codex/GPIO.md` | [GPIO.md](cursor/GPIO.md) → `.cursor/GPIO.md` |
| 引用方式 | config.toml 顶层 developer_instructions 显式引用 | [规则](cursor/rules/ftdi-gpio.mdc) → `.cursor/rules/ftdi-gpio.mdc` |

## 快速安装

在 Windows 便携包解压目录打开 PowerShell，按使用的客户端选一条命令。请把示例路径换成已经存在的项目根目录。可在命令末尾加 `--dry-run` 先查看将改动的文件。用源码时把开头的 `.\runtime\python.exe` 替换为 `py -3.12`。

**Codex**

```powershell
.\runtime\python.exe .\docs\clients\install.py --client codex --project "D:\Firmware\BoardA"
```

**Cursor**

```powershell
.\runtime\python.exe .\docs\clients\install.py --client cursor --project "D:\Firmware\BoardA"
```

两套配置互相独立。需要同时使用时分别运行两次。脚本仅在所选项目下生成对应的点目录，保留已存在的说明文档和规则。合并 MCP 配置前，在当前用户目录的 `.ftdi-gpio-mcp/backups` 下备份原文件，备份可能包含其他服务的凭据，请妥善保管。已存在且不同的同名服务会触发报错，请手动合并。Cursor 文件需为标准 JSON，含注释时请手动添加服务项。

## 手动安装和版本差异

- 每个客户端只选择一个 MCP 模板。局域网模板仍使用表中的正式目标文件名。已有配置时只合并 `ftdi_gpio` 条目，保留其他服务。
- Codex 只在受信任的项目中加载项目配置。本方案将操作说明保存在 `.codex/skills`，通过顶层 `developer_instructions` 引导模型读取，不依赖该路径自动注册为可在菜单选择的 Skill。已有同名指令时，请将模板中的引导句合入原字符串，避免重复 TOML 键。若客户端未加载指令，在对话里直接要求“先阅读 .codex/skills/ftdi-gpio/SKILL.md 和 .codex/GPIO.md”。
- Cursor 使用项目级 Skill 和按描述匹配的规则。重新打开项目，在 MCP 设置里确认 `ftdi_gpio` 已启用。无需同时安装 Codex 版本。
- 填写各自的 GPIO.md。该文件记录用途和电气约定，不会修改设备。别名和方向在 Windows 桌面端配置，读写前应核对实时值。

## 建议调整的参数

| 参数 | 建议起点 | 何时调整 |
| --- | --- | --- |
| 监听地址与端口 | `127.0.0.1:8765`，路径 `/mcp` | 端口被占用时同步改服务端及客户端，如 `--port 8877` |
| 局域网 | `--host 192.168.1.100 --port 8765` | 换成运行 FTDI 程序的主机网卡 IP，服务端允许来源填客户端 IP，如 `192.168.1.42/32` |
| 令牌 | 局域网必须设置 `FTDI_MCP_TOKEN` | 本机启用令牌时加 `--token`。服务端重启、重新生成令牌时同步更新客户端环境 |
| Codex 超时 | 启动 10 秒，调用 15 秒 | 慢速网络可尝试 20 / 30 秒。写入超时先读回，不自动重发 |
| 允许工具 | Codex 默认开放 `gpio_read` 和 `gpio_write` | 初次联调可把 enabled_tools 改为 `["gpio_read"]`。需要两端均禁止输出时，桌面取消全部输出勾选 |
| 引脚 | TXD → update，RXD → ready 仅为示例 | 按板卡核对用途、方向、有效电平、空闲状态。实物首次接线先用全输入模式 |

局域网模式从桌面复制令牌，在**运行客户端的电脑**设置环境变量。以下 PowerShell 命令从剪贴板读取令牌，只在这个终端及其新启动的子进程中生效。先完全退出已运行的客户端，在同一终端启动 `codex` 或 `cursor .`。不要将令牌填入文档、聊天或仓库。HTTP 明文传输，只用于隔离可信网络或加密 VPN。

```powershell
$env:FTDI_MCP_TOKEN = (Get-Clipboard -Raw).Trim()
```

## 验证

在项目根目录运行 `codex mcp get ftdi_gpio` 检查地址，或在 Cursor 的 MCP 设置中检查工具。新会话中可依次尝试以下请求。

1. “只调用 gpio_read，报告是否为模拟模式，并列出所有原名、别名、方向和电平。”
2. “仅当是 mock 且 update 确实对应输出 TXD 时，把 update 拉高、读回，最后恢复原值并再次读回。”

401 请核对令牌和客户端进程的环境。403 请核对来源网段、监听 IP 以及 URL 中的主机和端口。连接失败先确认桌面服务在运行。远程开发环境中的 127.0.0.1 可能指向远端机器。修改别名后重新连接，以刷新工具描述。

参考 [Codex MCP](https://developers.openai.com/codex/mcp/) · [Codex Skills](https://developers.openai.com/codex/skills/) · [Cursor MCP](https://cursor.com/docs/context/mcp) · [Cursor Skills](https://cursor.com/docs/context/skills)
