import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import devices
import server
import service

class DeviceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = patch.dict(os.environ, LOCALAPPDATA=tmp.name)
        env.start()
        self.addCleanup(env.stop)
        self.port = SimpleNamespace(device="COM7", serial_number="Ft123",vid=0x403,pid=0x6001)
        self.calls = []
        self.fail = None
        self.actual = b"Ft123"
        self.kind = 5
        self.location = 401
        self.number = 7

    def driver(self, obj, name, *args):
        self.calls.append((name, args[1:] if name=="FT_SetBitMode" else ()))
        if name == self.fail:
            raise OSError(name)
        if name == "FT_CreateDeviceInfoList":
            args[0]._obj.value = 1
        elif name == "FT_GetDeviceInfoDetail":
            args[2]._obj.value = self.kind
            args[3]._obj.value = 0x04036001
            args[4]._obj.value = self.location
            args[5].value = self.actual
        elif name == "FT_OpenEx":
            self.assertEqual(args[0].value, self.actual or self.location)
            self.assertEqual(args[1], 1 if self.actual else 4)
        elif name == "FT_GetDeviceInfo":
            args[1]._obj.value = self.kind
            args[2]._obj.value = 0x04036001
            args[3].value = self.actual
        elif name == "FT_GetComPortNumber":
            args[1]._obj.value = self.number
        elif name == "FT_GetBitMode":
            args[1]._obj.value = 0x55

    def probe(self):
        driver = self.driver
        with patch.dict("sys.modules",{"serial.tools.list_ports":SimpleNamespace(comports=lambda:[self.port])}), \
             patch.object(server,"os",SimpleNamespace(name="nt")), \
             patch.object(server.c,"WinDLL",create=True), \
             patch.object(server.D2XX,"call",lambda *args:driver(*args)):
            return service.probe_device(self.port.device,self.port.serial_number)

    def test_bm(self):
        self.kind = 0
        self.assertEqual(self.probe(), 0x55)
        self.actual = b""
        self.port.serial_number = "6"
        self.assertEqual(self.probe(), 0x55)
        self.assertNotIn("FT_Write", dict(self.calls))
        self.calls.clear()
        self.number = 8
        with self.assertRaises(ValueError): self.probe()
        self.assertNotIn("FT_SetBitMode", dict(self.calls))
        self.calls.clear()
        self.location = 0
        with self.assertRaises(ValueError): self.probe()
        self.assertNotIn("FT_OpenEx", dict(self.calls))

    def test_windows_suffix(self):
        self.port.device, self.number = "COM11", 11
        self.actual = b"FT123456"
        self.port.serial_number = "FT123456A"
        self.assertEqual(self.probe(), 0x55)
        self.calls.clear()
        self.number = 12
        with self.assertRaises(ValueError): self.probe()
        self.assertNotIn("FT_SetBitMode", dict(self.calls))

    def test_serial_selection(self):
        resolve = devices.resolve_serial
        self.assertEqual(resolve("FTA","COM1",[("FTA",5,0)]),"FTA")
        for entries in [[], [("FTA",5,0),("FT",5,0)], [("FT",5,1)],
                        [("FT",5,0)]*2, [("FT",4,0)], [("OTHER",5,0)]]:
            with self.assertRaises(ValueError): resolve("FTA","COM1",entries)
        with self.assertRaises(ValueError): resolve("FTA",None,[("FT",5,0)])
        for blocked in ["FT","FTA"]:
            devices.save_exclusions({blocked})
            with self.assertRaises(ValueError): resolve("FTA","COM1",[("FT",5,0)])

    def test_exclude(self):
        devices.save_exclusions({"ft123"})
        self.port.device="COM8"
        with self.assertRaises(ValueError): self.probe()
        with self.assertRaises(ValueError): server.D2XX("Ft123",1)
        self.assertEqual(self.calls,[])
        devices.save_exclusions(set())
        devices.check_device([self.port],"COM8","Ft123")

    def test_malformed(self):
        devices.exclusion_file().parent.mkdir()
        devices.exclusion_file().write_text("{}",encoding="utf8")
        with self.assertRaises(ValueError): self.probe()
        self.assertEqual(self.calls,[])

    def test_probe(self):
        self.assertEqual(self.probe(),0x55)
        self.assertEqual(self.calls[-4:],[("FT_SetBitMode",(0,1)),("FT_GetBitMode",()),
                           ("FT_SetBitMode",(0,0)),("FT_Close",())])
        self.assertNotIn("FT_Write",dict(self.calls))

    def test_wrong_com(self):
        self.port.device="COM9"
        with self.assertRaises(ValueError): self.probe()
        self.assertNotIn("FT_SetBitMode",dict(self.calls))
        self.assertEqual(self.calls[-1][0],"FT_Close")

    def test_read_failure(self):
        self.fail="FT_GetBitMode"
        with self.assertRaises(OSError): self.probe()
        self.assertEqual(self.calls[-2:],[("FT_SetBitMode",(0,0)),("FT_Close",())])

    def test_mode_failure(self):
        self.fail="FT_SetBitMode"
        with self.assertRaises(OSError): self.probe()
        self.assertEqual(self.calls[-1][0],"FT_Close")
        self.assertNotIn("FT_Write",dict(self.calls))

if __name__ == "__main__":
    unittest.main()
