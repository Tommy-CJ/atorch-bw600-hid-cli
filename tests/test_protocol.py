import struct
import unittest
from bw_hid_adapter.protocol import (CMD_CHARGE_STOP_VOLTAGE, MODE_COMMANDS, SettingsFrame,
    TelemetryFrame, mode_frame, parse_frame, setting_frame, setpoint_frame, start_stop_frame)

TELEMETRY = bytes.fromhex(
    "aa 05 01 05 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 "
    "77 96 98 00 b2 13 00 00 17 a8 0d 00 18 79 00 00 b7 69 00 00 "
    "6e 6f 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 ee ff")
SETTINGS = bytes.fromhex(
    "aa 05 01 03 3f 80 00 00 3f 80 00 00 3f 7e 57 58 3f 69 b2 7a "
    "40 49 99 9a 40 8c cc cd 3d 4c cc cd 41 f0 00 00 43 16 00 00 "
    "42 96 00 00 42 f0 00 00 00 01 09 03 3c 00 00 66 66 66 66 66 66 66 ee ff")

TELEMETRY = TELEMETRY[:-2] + bytes((0, 0)) + TELEMETRY[-2:]

class ProtocolTests(unittest.TestCase):
    def test_telemetry(self):
        f = parse_frame(TELEMETRY, "t")
        self.assertIsInstance(f, TelemetryFrame)
        self.assertAlmostEqual(f.resistance_ohm, 9999.991)
        self.assertAlmostEqual(f.energy_wh, 5.042)
        self.assertAlmostEqual(f.capacity_mah, 894.999)
        self.assertAlmostEqual(f.cpu_c, 31.0)
        self.assertAlmostEqual(f.ntc_c, 27.063)
        self.assertAlmostEqual(f.mos_c, 28.526)
    def test_settings(self):
        f = parse_frame(SETTINGS, "t")
        self.assertIsInstance(f, SettingsFrame)
        self.assertAlmostEqual(f.values[0], 1.0)
        self.assertAlmostEqual(f.values[4], 3.15, places=5)
        self.assertAlmostEqual(f.values[5], 4.4, places=5)
    def test_control(self):
        self.assertEqual(start_stop_frame(True)[:9].hex(), "5505012501000000ee")
        self.assertEqual(start_stop_frame(False)[:9].hex(), "5505012500000000ee")
        f = setting_frame(CMD_CHARGE_STOP_VOLTAGE, 4.6)
        self.assertEqual(f[:4].hex(), "5505002a")
        self.assertEqual(f[4:8].hex(), "40933333")
        self.assertEqual(f[8:10], b"\xee\xff")

if __name__ == "__main__":
    unittest.main()
