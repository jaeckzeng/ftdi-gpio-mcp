from threading import Lock, Event, Thread
from queue import SimpleQueue, Empty
from time import strftime

PINS = ("TXD", "RXD", "RTS", "CTS", "DTR", "DSR", "DCD", "RI")

class Controller:
    def __init__(self, mode, outputs, device=None):
        self.device, self.mode = device, mode
        self.outputs = list(outputs)
        self.latch = 0
        self.lock = Lock()
        self.raw = None
        self.last = {"MCP 读":"等待调用", "MCP 写":"等待调用", "本机":"等待操作"}
        self.error = ""
        self.commands = SimpleQueue()
        self.done = Event()
        self.monitor = Thread(target=self.poll,daemon=True)

    def note(self, source, text):
        if source:
            self.last[source] = strftime("%H:%M:%S") + "   " + text

    def read(self, source="MCP 读"):
        with self.lock:
            try:
                self.raw = self.device.read() if self.device else self.latch
                self.error = ""
                self.note(source, f"读取全部   0x{self.raw:02X}")
                return dict(mode=self.mode, outputs=self.outputs, raw=self.raw,
                            levels={name:(self.raw >> i) & 1 for i,name in enumerate(PINS)})
            except Exception as exc:
                self.error, self.raw = str(exc), None
                self.note(source, "读取失败")
                raise

    def write(self, pin, level, source="MCP 写"):
        with self.lock:
            try:
                if pin not in self.outputs or level not in (0,1):
                    raise ValueError("Pin configured as input or invalid level")
                bit = 1 << PINS.index(pin)
                value = (self.latch & ~bit) | (level * bit)
                if self.device:
                    self.device.write(value)
                self.latch = value
                self.note(source, f"{pin} → {level}   写入成功")
                return dict(mode=self.mode, pin=pin, requested=level)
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
