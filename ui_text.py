"""Desktop translations. Keep protocol values and stored GPIO history unchanged."""
import re

EN = {
    "打开设置": "Open settings", "停止服务": "Stop service", "退出程序": "Exit",
    "设备与引脚": "Device and pins", "刷新": "Refresh", "串口 / 设备": "Port / device",
    "检测设备": "Probe device", "加入排除列表": "Exclude", "管理排除列表": "Manage exclusions",
    "设备管理": "Actions", "输出引脚": "Output pins",
    "未勾选的引脚为输入。真机启动时输出设为低电平，串口暂停使用。":
        "Unchecked pins are inputs. Hardware starts with outputs low and UART paused.",
    "HTTP 监听与访问权限": "HTTP and access control", "监听 IPv4": "Listen IPv4",
    "端口": "Port", "允许来源": "Allow from",
    "多个网段用逗号分隔，例如 192.168.1.0/24, 10.0.0.8/32":
        "Separate networks with commas, e.g. 192.168.1.0/24, 10.0.0.8/32",
    "生成": "Generate", "访问令牌": "Access token", "复制": "Copy",
    "局域网需令牌。仅在可信网络使用 HTTP，退出程序后令牌清除。":
        "LAN requires a token. Use HTTP only on trusted networks. Tokens clear on exit.",
    "服务状态": "Service status", "已停止": "Stopped", "MCP 地址": "MCP URL",
    "复制地址": "Copy URL", "保存并启动": "Save and start", "最小化到托盘": "Hide to tray",
    "退出": "Exit", "GPIO 实时电平": "Live GPIO levels", "引脚": "Pin",
    "英文别名（可选）": "Alias (optional)", "方向": "Mode", "电平": "Level",
    "写低": "Low", "写高": "High", "未连接": "Disconnected",
    "最近操作（最新 100 条）": "Recent activity (last 100)",
    "留空使用原名。英文字母开头，可含数字和下划线，最多 32 字符。":
        "Leave blank for the pin name. Start with a letter. Use A–Z, a–z, digits or _ (32 characters max).",
    "尚未排除任何设备。": "No devices are excluded.",
    "勾选要解除排除的序列号，确定后立即生效。": "Select serial numbers to restore, then click OK.",
    "设备检测": "Device probe", "正在启动…": "Starting…", "正在停止…": "Stopping…",
    "请选择具体的监听地址和来源网段": "Specify a listen address and allowed source networks.",
    "请点击生成令牌，局域网至少需要 32 个非空格 ASCII 字符":
        "Click Generate. LAN access requires at least 32 printable ASCII characters without spaces.",
    "输出": "Out", "输入": "In", "0  低": "0  Low", "1  高": "1  High",
    "读取失败，请检查设备": "Read failed. Check the device.",
    "模拟电平": "Simulated levels", "引脚采样": "Pin samples", "每 300 ms 刷新": "Refresh every 300 ms",
    "模拟设备  ·  无需硬件": "Simulator  ·  No hardware required", "模拟设备": "Simulator",
    "运行中": "Running", "系统标识 ": "System ID ", "（可能无序列号）": " (possibly no serial)",
    "服务已启动，保存配置失败 ": "Service started, but settings could not be saved. ",
    "排除 {com}（{sn}）？\n所有相同序列号的设备都会隐藏，换 COM 口后仍生效。":
        "Exclude {com} ({sn})?\nAll devices with this serial number will stay hidden across COM ports.",
    "正在检测 {com}…": "Probing {com}…",
    "全输入读取通过，服务未启动": "Inputs verified. Service is stopped.", "检测失败": "Probe failed",
    "已停止   ·   发现 {count} 个候选设备   ·   已排除 {blocked} 个序列号":
        "Stopped   ·   Candidates: {count}   ·   Excluded serials: {blocked}",
    "无输出": "No outputs",
}

# These fragments also occur inside diagnostics and timestamped activity lines.
DETAILS = {
    "MCP 读": "MCP read", "MCP 写": "MCP write", "本机": "Local",
    "读取全部": "Read all", "读取失败": "Read failed", "写入成功": "Write OK", "写入失败": "Write failed",
    "别名须以英文字母开头，仅允许英文字母、数字、下划线，最多 32 个字符":
        "alias must start with a letter and contain only ASCII letters, digits or _ (32 characters max).",
    "与引脚原名或其他别名冲突": "conflicts with a pin name or another alias.",
    "无效的引脚或别名": "Invalid pin or alias.",
    "排除列表格式错误，暂停硬件访问": "Invalid exclusion list. Hardware access suspended.",
    "此序列号已排除，禁止启动和检测。": "Excluded serial. Starting and probing are disabled.",
    "设备缺失、序列号重复或 COM 口已变化，请刷新后重新选择。": "Device missing, duplicate serial or changed COM port. Refresh and select again.",
    "D2XX 未找到唯一匹配设备，请检查串口占用、序列号及驱动。": "No unique D2XX match. Check port usage, serial and driver.",
    "对应的 Windows 序列号已排除。": "The Windows serial number is excluded.",
    "D2XX 设备已打开，请先关闭占用串口的程序。": "D2XX device in use. Close the app using the port.",
    "驱动报告的设备类型不匹配，请确认是 FT232R 或 BM 系列。": "Unexpected device type. Check for an FT232R or BM device.",
    "服务初始化失败，请检查日志": "Service initialization failed. Check the log.",
    "释放设备失败，请检查硬件 ": "Device release failed. Check hardware. ",
    "无法唯一定位空序列号 BM 设备，请检查占用并只连接一个此类设备。": "Connect only one BM device without a serial and check port usage.",
    "设备类型、VID/PID 或序列号不匹配": "Device type, VID/PID or serial mismatch.",
    "COM 口与序列号不匹配，未切换 GPIO": "COM port and serial mismatch. GPIO mode unchanged.",
}
_PATTERN = re.compile("|".join(map(re.escape, DETAILS)))


def diagnostic(text):
    return _PATTERN.sub(lambda match: DETAILS[match.group()], str(text))
