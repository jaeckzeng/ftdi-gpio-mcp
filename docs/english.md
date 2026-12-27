# FTDI GPIO MCP for Windows

Use the desktop panel and a Streamable HTTP MCP client to control one FT232R adapter. Both use the same device handle. The panel shows pin levels and the most recent MCP read, MCP write and local write separately.

**Preview status.** Simulated driver and HTTP tests pass. Windows startup, tray behavior and electrical levels still need on-device validation. The desktop interface is in Chinese.

## Hardware

A common **FT232R USB-to-TTL adapter** such as an FT232RL breakout is enough. Bring out TX (TXD), RX (RXD) and GND. Both signal pins can act as GPIO while UART is suspended. With power disconnected, select 3.3 V or 5 V to match the target **only if the jumper controls VCCIO**. Some jumpers switch only the power output. Check the schematic or measure the signal voltage first. Share ground and avoid tying separate supplies together. Do not connect RS-232 voltage levels directly to TTL pins.

## Try it without a board

Run these commands in PowerShell from the repository root with 64-bit Python 3.12 installed.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-desktop.txt
.\.venv\Scripts\python.exe desktop.py
```

Select **模拟设备** (mock device), check TXD under **输出引脚** (outputs) and click **保存并启动** (save and start). Connect a Streamable HTTP client to `http://127.0.0.1:8765/mcp`.

- Call `gpio_write` with `{"pin":"TXD","level":1}` to request a high level. Only configured outputs accept writes.
- Call `gpio_read` with `{}` to sample all eight lines. Mock inputs stay low.
- Closing the window hides it. Double-click the tray icon to restore it. Stop the service before changing settings.

## Connect an FT232R

Install the [FTDI drivers](https://ftdichip.com/drivers/d2xx-drivers/) with a virtual COM port and D2XX support. Only candidates reporting USB ID 0403:6001 and a serial number appear in the desktop list. Confirm the actual part and wiring before proceeding.

1. Select the debug adapter and click **加入排除列表** to exclude its serial number. Use **管理排除列表** to remove an exclusion. All matching serials are blocked even if the COM number changes.
2. Disconnect loads and close applications using the GPIO adapter. Select it and click **检测设备** to perform a temporary input-only Bit Bang read. The app attempts to reset the mode and close the device afterward. This test cannot verify output drive or chip authenticity.
3. Start with all inputs. Check voltage compatibility and common ground before enabling outputs. Bit Bang takes over the UART lines. Outputs start low and mode changes may cause transients. Disconnecting a client does not reset outputs. Do not use for safety-critical loads.

## LAN access

Bind to one local IPv4 address and allow specific client CIDRs. Generate a token for LAN use and send it as `Authorization: Bearer <token>`. Plain HTTP exposes tokens on the network. Use an isolated trusted network or an encrypted VPN. Do not expose the server to the public internet.

## Tests

With port 8765 free, run `python test_devices.py`, `python test_acl.py` and `python test_service.py` inside the virtual environment. The service test starts its own mock endpoint. Backend tests on Linux only need `requirements.txt`.
