# FTDI GPIO MCP for Windows

Use the desktop panel and a Streamable HTTP MCP client to control one FT232R or BM adapter. Both use the same device handle. The panel shows pin levels and the last 100 MCP reads, MCP writes and local writes combined, newest first.

**[Download the Windows x64 ZIP](https://github.com/jaeckzeng/ftdi-gpio-mcp/releases/download/v1.0.1/ftdi-gpio-mcp-win64.zip)** · [Releases and checksums](https://github.com/jaeckzeng/ftdi-gpio-mcp/releases)

Extract the entire ZIP and run `FTDI-GPIO-MCP.exe` with the `runtime` directory beside it. Python is bundled.

**v1.0.1** · Unsigned Windows x64 portable release. Choose Simplified Chinese or English under Language. The app remembers your choice. For a BM adapter without a serial, connect only one such adapter. A numeric Windows identifier and a unique USB location are required. The COM port is verified before changing modes. Numeric IDs can change or be reused, so recheck exclusions and aliases after reconnecting.

## Hardware

A common **FT232R USB-to-TTL adapter** such as an FT232RL breakout is enough. Bring out TX (TXD), RX (RXD) and GND. Both signal pins can act as GPIO while UART is suspended. With power disconnected, select 3.3 V or 5 V to match the target **only if the jumper controls VCCIO**. Some jumpers switch only the power output. Check the schematic or measure the signal voltage first. Share ground and avoid tying separate supplies together. Do not connect RS-232 voltage levels directly to TTL pins.

[Client setup](clients/README.md) · [Codex templates](clients/codex) · [Cursor templates](clients/cursor)

From the extracted portable directory use `runtime\python.exe docs\clients\install.py --client codex --project "D:\Firmware\BoardA"` or replace `codex` with `cursor`. Add `--dry-run` to preview. Each client gets separate MCP settings, operating instructions and a wiring sheet. Codex uses an explicit instruction to read the project guide.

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
- Closing the window hides it. Click the tray icon or launch the pinned app again to restore the existing window. Stop the service before changing device or network settings. After upgrading, unpin the old shortcut and pin the new EXE once.

## Optional GPIO aliases

Stop the service, enter an English alias next to a pin and click **保存并启动**. Names start blank and are saved per device serial number. The mock profile is separate. Use up to 32 ASCII letters, digits or underscores, starting with a letter. Names are case-insensitive and cannot collide with other aliases or original pin names.

If TXD is an output named `update`, both `{"pin":"update","level":1}` and `{"pin":"TXD","level":1}` work with `gpio_write`. Tool descriptions list the active mappings and directions. `gpio_read` returns the mapping in `aliases` and keeps physical names in `levels`. Naming an input never enables writes. Reconnect clients that cache tool descriptions after changing aliases.

## Connect an FT232R

v1.0.0 handles an extra trailing A in a Windows COM serial by matching the D2XX inventory and checking the COM number before changing modes. Do not edit the EEPROM or strip suffixes manually.

Install the [FTDI drivers](https://ftdichip.com/drivers/d2xx-drivers/) with a virtual COM port and D2XX support. Only candidates reporting USB ID 0403:6001 and a Windows identifier appear in the desktop list. Confirm the actual part and wiring before proceeding.

1. Select the debug adapter and click **加入排除列表** to exclude its serial number. Use **管理排除列表** to remove an exclusion. All matching serials are blocked even if the COM number changes.
2. Disconnect loads and close applications using the GPIO adapter. Select it and click **检测设备** to perform a temporary input-only Bit Bang read. The app attempts to reset the mode and close the device afterward. This test cannot verify output drive or chip authenticity.
3. Start with all inputs. Check voltage compatibility and common ground before enabling outputs. Bit Bang takes over the UART lines. Outputs start low and mode changes may cause transients. Disconnecting a client does not reset outputs. Do not use for safety-critical loads.

## LAN access

Bind to one local IPv4 address and allow specific client CIDRs. Generate a token for LAN use and send it as `Authorization: Bearer <token>`. Plain HTTP exposes tokens on the network. Use an isolated trusted network or an encrypted VPN. Do not expose the server to the public internet.

## Tests

With port 8765 free, run `python test_devices.py`, `python test_acl.py` and `python test_service.py` inside the virtual environment. The service test starts its own mock endpoint. Backend tests on Linux only need `requirements.txt`.
