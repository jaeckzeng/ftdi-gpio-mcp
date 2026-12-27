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

    def driver(self, obj, name, *args):
        self.calls.append((name, args[1:] if name=="FT_SetBitMode" else ()))
        if name == self.fail:
            raise OSError(name)
        if name == "FT_GetDeviceInfo":
            args[1]._obj.value = 5
            args[3].value = b"Ft123"
        elif name == "FT_GetComPortNumber":
            args[1]._obj.value = 7
        elif name == "FT_GetBitMode":
            args[1]._obj.value = 0x55

    def probe(self):
        driver = self.driver
        with patch.dict("sys.modules",{"serial.tools.list_ports":SimpleNamespace(comports=lambda:[self.port])}), \
             patch.object(server,"os",SimpleNamespace(name="nt")), \
             patch.object(server.c,"WinDLL",create=True), \
             patch.object(server.D2XX,"call",lambda *args:driver(*args)):
            return service.probe_device(self.port.device,"Ft123")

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
