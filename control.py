import re
from threading import Lock, Event, Thread
from queue import SimpleQueue, Empty
from time import strftime

PINS = ("TXD", "RXD", "RTS", "CTS", "DTR", "DSR", "DCD", "RI")

def validate_aliases(values):
    if not isinstance(values, dict):
        raise ValueError("aliases 必须是引脚到名称的映射")
    used = set(PINS)
    aliases = {}
    for pin, value in values.items():
        if pin not in PINS or not isinstance(value, str):
            raise ValueError("无效的引脚或别名")
        name = value.strip()
        if not name:
            continue
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,31}", name):
            raise ValueError(f"{pin} 别名须以英文字母开头，仅允许英文字母、数字、下划线，最多 32 个字符")
        if name.upper() in used:
            raise ValueError(f"{name} 与引脚原名或其他别名冲突")
        used.add(name.upper())
        aliases[pin] = name
    return aliases


class Controller:
    def __init__(self, mode, outputs, device=None, aliases=None):
        self.aliases = validate_aliases({} if aliases is None else aliases)
        self.names = {pin:pin for pin in PINS}
        self.names.update({name.upper():pin for pin,name in self.aliases.items()})
        self.device, self.mode = device, mode
        self.outputs = list(outputs)
        self.latch = 0
        self.lock = Lock()
        self.raw = None
        self.history = ()
        self.error = ""
        self.commands = SimpleQueue()
        self.done = Event()
        self.monitor = Thread(target=self.poll,daemon=True)

    def note(self, source, text):
        if source:
            # Publish a complete snapshot without making the UI wait on USB I/O.
            line = f"{strftime('%H:%M:%S')}   {source}   {text}"
            self.history = (line,) + self.history[:99]

    def read(self, source="MCP 读"):
        with self.lock:
            try:
                self.raw = self.device.read() if self.device else self.latch
                self.error = ""
                self.note(source, f"读取全部   0x{self.raw:02X}")
                return dict(mode=self.mode, aliases=dict(self.aliases), outputs=self.outputs, raw=self.raw,
                            levels={name:(self.raw >> i) & 1 for i,name in enumerate(PINS)})
            except Exception as exc:
                self.error, self.raw = str(exc), None
                self.note(source, "读取失败")
                raise

    def write(self, pin, level, source="MCP 写"):
        with self.lock:
            try:
                if not isinstance(pin, str) or not pin.isascii() or pin.upper() not in self.names:
                    raise ValueError("Unknown pin or alias. Call gpio_read for current aliases.")
                pin = self.names[pin.upper()]
                if pin not in self.outputs or level not in (0,1):
                    raise ValueError("Pin configured as input or invalid level")
                bit = 1 << PINS.index(pin)
                value = (self.latch & ~bit) | (level * bit)
                if self.device:
                    self.device.write(value)
                self.latch = value
                label = f"{pin} ({self.aliases[pin]})" if pin in self.aliases else pin
                self.note(source, f"{label} → {level}   写入成功")
                return dict(mode=self.mode, pin=pin, alias=self.aliases.get(pin), requested=level)
            except Exception as exc:
                self.note(source, f"{pin}   写入失败   {exc}")
                raise

    def poll(self):
        while not self.done.is_set():
            try:
                self.read(None)
            except Exception:
                pass
            try:
                cmd = self.commands.get(timeout=.3)
            except Empty:
                continue
            if cmd and not self.done.is_set():
                try:
                    self.write(*cmd,source="本机")
                except Exception:
                    pass

    def close(self):
        self.done.set()
        self.commands.put(None)
        if self.monitor.ident is not None:
            self.monitor.join()
        with self.lock:
            if self.device:
                self.device.close()
