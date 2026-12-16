import math
import queue
import struct
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import xr16_xr18_remote as xr


class ParseParameterTests(unittest.TestCase):
    def test_channel_and_main(self):
        self.assertEqual(xr.parse_parameter("/ch/01/mix/fader"), [("fader", 1)])
        self.assertEqual(xr.parse_parameter("/lr/mix/on"), [("mute", xr.MAIN_STRIP)])

    def test_bus_fx_dca_and_usb(self):
        self.assertEqual(xr.parse_parameter("/bus/6/config/name"), [("name", "b6")])
        self.assertEqual(xr.parse_parameter("/rtn/4/mix/fader"), [("fader", "f4")])
        self.assertEqual(xr.parse_parameter("/dca/2/on"), [("mute", "d2")])
        self.assertEqual(
            xr.parse_parameter("/rtn/aux/mix/fader"), [("fader", xr.USB_STRIP)]
        )

    def test_unknown_and_out_of_range(self):
        self.assertEqual(xr.parse_parameter("/ch/99/mix/fader"), [])
        self.assertEqual(xr.parse_parameter("/unknown/address"), [])


class ConversionTests(unittest.TestCase):
    def test_meter_blob(self):
        blob = struct.pack("<i3h", 3, -256, 0, 512)
        self.assertEqual(xr.parse_meter_blob(blob), [-1.0, 0.0, 2.0])
        self.assertEqual(xr.parse_meter_blob(b"bad"), [])
        self.assertEqual(xr.parse_meter_blob(None), [])

    def test_clamp_and_bool_reject_non_finite(self):
        self.assertEqual(xr._clamp01(-1), 0.0)
        self.assertEqual(xr._clamp01(2), 1.0)
        self.assertTrue(xr._to_bool(1.0))
        self.assertFalse(xr._to_bool(0))
        for value in (math.nan, math.inf, -math.inf):
            with self.assertRaises(ValueError):
                xr._clamp01(value)
            with self.assertRaises(ValueError):
                xr._to_bool(value)

    def test_norm_round_trip(self):
        for kind, lo, hi in (("lin", -80.0, 0.0), ("log", 20.0, 20000.0)):
            for norm in (0.0, 0.25, 0.5, 1.0):
                real = xr.norm_to_real(kind, lo, hi, norm)
                self.assertAlmostEqual(xr.real_to_norm(kind, lo, hi, real), norm)

    def test_model_channel_count(self):
        self.assertEqual(xr.channel_count_from_model("XR16"), 16)
        self.assertEqual(xr.channel_count_from_model("X18"), 18)
        self.assertIsNone(xr.channel_count_from_model("X32"))


class OscMixerTests(unittest.TestCase):
    def setUp(self):
        self.events = queue.Queue()
        self.mixer = xr.OscMixer(self.events)
        self.mixer._target_ip = "192.168.1.10"

    def test_ignores_packets_from_other_senders(self):
        self.mixer._handle_message(("192.168.1.99", 10024), "/ch/01/mix/fader", 0.5)
        self.assertTrue(self.events.empty())

    def test_accepts_selected_mixer(self):
        self.mixer._handle_message(("192.168.1.10", 10024), "/ch/01/mix/fader", 0.5)
        self.assertEqual(self.events.get_nowait(), ("fader", 1, 0.5))

    def test_only_latest_meter_batch_is_kept(self):
        for level in (-256, 0):
            blob = struct.pack("<i1h", 1, level)
            self.mixer._handle_message(
                ("192.168.1.10", 10024), xr.METER_SUBSCRIPTION, blob
            )
        self.assertTrue(self.events.empty())
        self.assertEqual(self.mixer.take_latest_meters(), [0.0])
        self.assertIsNone(self.mixer.take_latest_meters())


class ConfigTests(unittest.TestCase):
    def test_update_config_writes_atomically(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "xr_remote_config.json"
            with mock.patch.object(xr, "CONFIG_FILE", config):
                self.assertTrue(xr.update_config(mixer_ip="192.168.1.10"))
                self.assertEqual(xr.load_config(), {"mixer_ip": "192.168.1.10"})
                self.assertFalse(config.with_name(config.name + ".tmp").exists())


if __name__ == "__main__":
    unittest.main()
