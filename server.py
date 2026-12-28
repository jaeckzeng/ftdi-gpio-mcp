import ctypes as c
import hmac
import ipaddress as ip
import json
import os
from pathlib import Path
from devices import check_allowed, check_device, resolve_serial
from control import Controller, PINS, validate_aliases
from typing import Any, Literal

import uvicorn
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from starlette.responses import PlainTextResponse

class D2XX:
    def __init__(self, serial, mask, com=None, *, probe=False):
        check_allowed(serial)
        if os.name != "nt" or not serial or not serial.isascii() or not serial.isalnum():
            raise ValueError("Windows and an alphanumeric FTDI identifier required")
        self.dll = c.WinDLL("ftd2xx.dll", winmode=0x800)  # System32
        entries = list(self.enumerate_devices())
        self.handle = c.c_void_p()
        # Windows can expose the numeric prefix of a USB instance path as a serial.
        if com and serial.isdigit() and not any(e[0] == serial for e in entries):
            from serial.tools.list_ports import comports
            check_device(comports(), com, serial)
            anonymous = [e for e in entries if not e[0] and e[1] == 0 and e[3] == 0x04036001]
            if len(anonymous) != 1 or not anonymous[0][4] or anonymous[0][2] & 1:
                raise ValueError("无法唯一定位空序列号 BM 设备，请检查占用并只连接一个此类设备。")
            expected_kind = 0
            serial = ""
            self.call("FT_OpenEx", c.c_void_p(anonymous[0][4]), 4, c.byref(self.handle))
        else:
            serial = resolve_serial(serial, com, (e[:3] for e in entries))
            expected_kind = next(e[1] for e in entries if e[0] == serial)
            self.call("FT_OpenEx", c.c_char_p(serial.encode()), 1, c.byref(self.handle))
        self.changed = False
        try:
            kind, ident = c.c_uint32(), c.c_uint32()
            sn, desc = c.create_string_buffer(64), c.create_string_buffer(256)
            self.call("FT_GetDeviceInfo", self.handle, c.byref(kind), c.byref(ident), sn, desc, None)
            if kind.value != expected_kind or ident.value != 0x04036001 or sn.value != serial.encode():
                raise ValueError("设备类型、VID/PID 或序列号不匹配")
            if com:
                port = c.c_int32(-1)
                self.call("FT_GetComPortNumber", self.handle, c.byref(port))
                if com != f"COM{port.value}":
                    raise ValueError("COM 口与序列号不匹配，未切换 GPIO")
            self.call("FT_SetTimeouts", self.handle, 1000, 1000)
            self.changed = True
            self.call("FT_SetBitMode", self.handle, 0, 1)
            if probe:
                return  # All inputs only. Never send FT_Write during a probe.
            self.call("FT_SetBaudRate", self.handle, 9600)
            self.write(0)
            self.call("FT_SetBitMode", self.handle, mask, 1)
            self.write(0)
        except BaseException:
            self.close()
            raise

    def enumerate_devices(self):
        count = c.c_uint32()
        self.call("FT_CreateDeviceInfoList", c.byref(count))
        for index in range(count.value):
            flags, kind, ident, loc = (c.c_uint32() for _ in range(4))
            sn, desc = c.create_string_buffer(64), c.create_string_buffer(256)
            handle = c.c_void_p()
            self.call("FT_GetDeviceInfoDetail", index, c.byref(flags), c.byref(kind),
                      c.byref(ident), c.byref(loc), sn, desc, c.byref(handle))
            yield sn.value.decode("ascii", errors="replace"), kind.value, flags.value, ident.value, loc.value

    def call(self, name, *args):
        status = getattr(self.dll, name)(*args)
        if status:
            raise OSError(f"{name} failed with FT_STATUS {status}")

    def write(self, value):
        count = c.c_uint32()
        self.call("FT_Write", self.handle, c.byref(c.c_ubyte(value)), 1, c.byref(count))
        if count.value != 1:
            raise OSError("Incomplete FT_Write")

    def read(self):
        bits = c.c_ubyte()
        self.call("FT_GetBitMode", self.handle, c.byref(bits))
        return bits.value

    def close(self):
        try:
            if self.changed:
                self.call("FT_SetBitMode", self.handle, 0, 0)
        finally:
            self.call("FT_Close", self.handle)


def build(cfg, token):
    host = ip.IPv4Address(cfg["listen"])
    port = cfg["port"]
    if host.is_unspecified or host.is_multicast or type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("Specify one local interface IPv4 address and valid port")
    nets = [ip.IPv4Network(x) for x in cfg["allow"]]
    if not nets or any(net.prefixlen == 0 for net in nets):
        raise ValueError("Specify allowed IPv4 networks, /0 disabled")
    if not host.is_loopback and len(token) < 32:
        raise ValueError("Set FTDI_MCP_TOKEN (at least 32 characters) for LAN")
    expected = ("Bearer " + token).encode("ascii")
    authority = f"{host}:{port}"
    mcp = FastMCP("ftdi-gpio", stateless_http=True, json_response=True,
                  transport_security=TransportSecuritySettings(
                      enable_dns_rebinding_protection=True, allowed_hosts=[authority],
                      allowed_origins=["http://" + authority]))
    outputs = cfg["outputs"]
    if not isinstance(outputs, list) or len(set(outputs)) != len(outputs):
        raise ValueError("Invalid outputs")
    mask = sum(1 << PINS.index(pin) for pin in outputs)
    mode = cfg["mode"]
    if mode not in ("mock", "d2xx"):
        raise ValueError("Unknown mode")
    device = None

    aliases = validate_aliases(cfg.get("aliases", {}))
    mapping = ", ".join(
        pin + (f" ({aliases[pin]})" if pin in aliases else "")
        + (" output" if pin in outputs else " input") for pin in PINS
    )

    @mcp.tool(description="Read all GPIO levels. The aliases field maps physical pins to user names. "
              "Mock inputs stay low. Current pins: " + mapping)
    def gpio_read() -> dict[str, Any]:
        return controller.read()

    @mcp.tool(description="Write 0 or 1 by physical pin or alias (case insensitive). "
              "Only configured outputs can be driven. Use gpio_read to sample. Current pins: " + mapping)
    def gpio_write(pin: str, level: Literal[0, 1]) -> dict[str, Any]:
        return controller.write(pin, level)

    inner = mcp.streamable_http_app()

    async def app(scope, receive, send):
        if scope["type"] == "http":
            try:
                peer = ip.IPv4Address(scope["client"][0])
                allowed = any(peer in net for net in nets)
            except (KeyError, TypeError, ValueError, IndexError):
                allowed = False
            headers = scope["headers"]
            auth = [v for k,v in headers if k == b"authorization"]
            if not allowed:
                return await PlainTextResponse("Forbidden", 403)(scope, receive, send)
            if token and (len(auth) != 1 or not hmac.compare_digest(auth[0], expected)):
                return await PlainTextResponse("Unauthorized", 401,
                    headers={"WWW-Authenticate":"Bearer"})(scope, receive, send)
        await inner(scope, receive, send)

    if mode == "d2xx":
        device = D2XX(cfg["serial"], mask, cfg.get("com"))
    controller = Controller(mode, outputs, device, aliases)
    return app, controller


if __name__ == "__main__":
    config = json.loads(Path(__file__).with_name("config.json").read_text("utf-8-sig"))
    application, hardware = build(config, os.getenv("FTDI_MCP_TOKEN", ""))
    try:
        print("Mode:", config["mode"], "Outputs:", config["outputs"], flush=True)
        uvicorn.run(application, host=config["listen"], port=config["port"],
                    proxy_headers=False, ws="none", access_log=False)
    finally:
        if hardware:
            hardware.close()
