"""Local serial-number exclusions shared by desktop, diagnostics and CLI."""
import json
import os
from pathlib import Path

def exclusion_file():
    return Path(os.environ["LOCALAPPDATA"]) / "FTDI-GPIO-MCP" / "excluded.json"

def exclusions():
    try:
        values = json.loads(exclusion_file().read_text("utf-8"))
    except FileNotFoundError:
        return set()
    if not isinstance(values, list) or not all(isinstance(x,str) and x.strip() for x in values):
        raise ValueError("排除列表格式错误，暂停硬件访问")
    return {s.upper() for s in values}

def save_exclusions(values):
    path = exclusion_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(sorted(set(s.upper() for s in values)), indent=2), "utf-8")
    tmp.replace(path)

def check_allowed(serial):
    if serial.upper() in exclusions():
        raise ValueError("此序列号已排除，禁止启动和检测。")

def check_device(ports, com, serial):
    check_allowed(serial)
    matches = [p for p in ports if p.vid == 0x0403 and (p.serial_number or "").upper() == serial.upper()]
    if (not serial or len(matches) != 1 or matches[0].serial_number != serial
            or matches[0].device != com or matches[0].pid != 0x6001):
        raise ValueError("设备缺失、序列号重复或 COM 口已变化，请刷新后重新选择。")
