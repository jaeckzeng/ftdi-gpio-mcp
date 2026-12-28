import time, subprocess, sys
from types import SimpleNamespace
import tempfile,os
_test_home=tempfile.TemporaryDirectory()
os.environ["LOCALAPPDATA"]=_test_home.name
from service import Service,check_device

port = SimpleNamespace(device="COM7",serial_number="FT111",vid=0x403,pid=0x6001)
check_device([port],"COM7","FT111")
for devices,name in [([],"COM7"),([port,port],"COM7"),([port],"COM8")]:
    try:
        check_device(devices,name,"FT111")
    except ValueError:
        continue
    raise AssertionError("wrong port accepted")
cfg = dict(mode="mock",outputs=["TXD"],listen="127.0.0.1",port=8765,allow=["127.0.0.1/32"])
from control import validate_aliases
assert validate_aliases({"TXD":" "}) == {}
for bad in ({"TXD":"rxD"}, {"TXD":"reset","RXD":"RESET"}, {"TXD":"升级"},
            {"TXD":"1pin"}, {"TXD":"a"*33}, {"TXD":"pin name"}, {"BAD":"pin"}):
    try:
        validate_aliases(bad)
    except ValueError:
        continue
    raise AssertionError("Invalid alias accepted")
for i in range(2):
    cfg["aliases"] = {"TXD":"update","RXD":"ready"} if i else {}
    w=Service(cfg,"")
    w.start()
    try:
        for _ in range(100):
            if w.http and w.http.started: break
            if not w.is_alive(): raise RuntimeError(w.error)
            time.sleep(.05)
        assert w.http and w.http.started
        other=Service(cfg,"")
        other.start()
        other.join(3)
        other.stop()
        assert other.error
        subprocess.run([sys.executable,"smoke.py"] + (["--aliases"] if i else []),check=True,timeout=15)
    finally:
        w.stop()
        w.join(5)
        assert not w.is_alive() and not w.error
print("Service PASS")
from control import Controller
ctrl=Controller("mock",["TXD","RTS"])
ctrl.monitor.start()
try:
    ctrl.write("TXD",1)
    ctrl.commands.put(("RTS",1))
    for _ in range(50):
        if ctrl.raw == 5: break
        time.sleep(.02)
    assert ctrl.raw==5
    assert ctrl.read()["levels"]["TXD"]==1
    assert len(ctrl.history) == 3
    assert "MCP 读" in ctrl.history[0] and "0x05" in ctrl.history[0]
    assert "本机" in ctrl.history[1] and "RTS" in ctrl.history[1]
    assert "MCP 写" in ctrl.history[2] and "TXD" in ctrl.history[2]
    for i in range(105):
        ctrl.note("本机", str(i))
    assert len(ctrl.history) == 100
    assert ctrl.history[0].endswith("  104") and ctrl.history[-1].endswith("  5")
finally:
    ctrl.close()
print("Shared control PASS")
