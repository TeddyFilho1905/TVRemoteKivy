import tempfile
import unittest
from pathlib import Path

from tv_protocol import AndroidTVController, KEYS


class FakeRemote:
    instances = []

    def __init__(self, client_name, certfile, keyfile, host, **kwargs):
        self.client_name = client_name
        self.certfile = certfile
        self.keyfile = keyfile
        self.host = host
        self.kwargs = kwargs
        self.calls = []
        type(self).instances.append(self)

    async def async_generate_cert_if_missing(self):
        self.calls.append("generate_cert")

    async def async_start_pairing(self):
        self.calls.append("start_pairing")

    async def async_finish_pairing(self, code):
        self.calls.append(("finish_pairing", code))

    async def async_connect(self):
        self.calls.append("connect")

    def keep_reconnecting(self):
        self.calls.append("keep_reconnecting")

    def send_key_command(self, key):
        self.calls.append(("key", key))

    def disconnect(self):
        self.calls.append("disconnect")


class AndroidTVControllerTests(unittest.TestCase):
    def setUp(self):
        FakeRemote.instances.clear()
        self.temp = tempfile.TemporaryDirectory()
        self.controller = AndroidTVController(
            " 192.168.1.128 ", self.temp.name, client_name="Kivy Test", remote_class=FakeRemote
        )

    def tearDown(self):
        self.controller.close()
        self.temp.cleanup()

    def test_creates_remote_on_expected_host_with_private_app_storage(self):
        self.controller.start_pairing()
        remote = FakeRemote.instances[0]
        self.assertEqual(remote.host, "192.168.1.128")
        self.assertEqual(remote.client_name, "Kivy Test")
        self.assertEqual(Path(remote.certfile), Path(self.temp.name) / "cert.pem")
        self.assertEqual(Path(remote.keyfile), Path(self.temp.name) / "key.pem")
        self.assertIn("generate_cert", remote.calls)
        self.assertIn("start_pairing", remote.calls)

    def test_pairing_finishes_then_connects_and_keeps_reconnecting(self):
        self.controller.start_pairing()
        self.controller.finish_pairing(" 1A2B3C ")
        remote = FakeRemote.instances[0]
        self.assertIn(("finish_pairing", "1A2B3C"), remote.calls)
        self.assertIn("connect", remote.calls)
        self.assertIn("keep_reconnecting", remote.calls)
        self.assertTrue(self.controller.connected)

    def test_connect_uses_existing_client_certificate(self):
        self.controller.connect()
        self.assertTrue(self.controller.connected)
        self.assertEqual(FakeRemote.instances[0].calls.count("generate_cert"), 1)
        self.assertIn("keep_reconnecting", FakeRemote.instances[0].calls)

    def test_all_app_button_commands_map_to_supported_protocol_names(self):
        self.controller.connect()
        for command, expected in {
            "UP": "DPAD_UP", "OK": "DPAD_CENTER", "HOME": "HOME",
            "VOLUME_UP": "VOLUME_UP", "POWER": "POWER", "TV_INPUT": "TV_INPUT",
        }.items():
            self.controller.send_key(command)
            self.assertIn(("key", expected), FakeRemote.instances[0].calls)

    def test_command_requires_connected_session(self):
        with self.assertRaisesRegex(RuntimeError, "Não conectado"):
            self.controller.send_key("HOME")

    def test_unknown_key_is_rejected_without_sending(self):
        self.controller.connect()
        with self.assertRaisesRegex(ValueError, "não suportado"):
            self.controller.send_key("UNKNOWN_KEY")
        self.assertFalse(any(call[0] == "key" for call in FakeRemote.instances[0].calls if isinstance(call, tuple)))

    def test_pairing_code_must_be_six_hex_characters(self):
        for invalid_code in ("12a4", "12G456", "ABCDEF1"):
            with self.subTest(code=invalid_code):
                with self.assertRaisesRegex(ValueError, "6 caracteres hexadecimais"):
                    self.controller.finish_pairing(invalid_code)
        self.assertEqual(FakeRemote.instances, [])

    def test_key_table_covers_existing_kivy_controls(self):
        for key in ["UP", "DOWN", "LEFT", "RIGHT", "OK", "BACK", "HOME", "MENU",
                    "SETTINGS", "POWER", "TV_INPUT", "VOLUME_UP", "VOLUME_DOWN",
                    "VOLUME_MUTE", "CHANNEL_UP", "CHANNEL_DOWN", "MEDIA_PLAY_PAUSE"]:
            self.assertIn(key, KEYS)


if __name__ == "__main__":
    unittest.main(verbosity=2)
