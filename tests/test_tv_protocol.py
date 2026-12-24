import asyncio
import tempfile
import threading
import unittest
from pathlib import Path

from tv_protocol import (
    KEYS,
    AndroidTVController,
    CannotConnect,
    InvalidAuth,
    ProtocolTimeoutError,
    is_pairing_required,
)


class FakeRemote:
    instances = []
    connect_delay = 0.0
    connect_error = None
    connect_started = None

    def __init__(self, client_name, certfile, keyfile, host, **kwargs):
        self.client_name = client_name
        self.certfile = certfile
        self.keyfile = keyfile
        self.host = host
        self.kwargs = kwargs
        self.calls = []
        self.invalid_auth_callback = None
        type(self).instances.append(self)

    async def async_generate_cert_if_missing(self):
        self.calls.append("generate_cert")

    async def async_start_pairing(self):
        self.calls.append("start_pairing")

    async def async_finish_pairing(self, code):
        self.calls.append(("finish_pairing", code))

    async def async_connect(self):
        self.calls.append("connect")
        if type(self).connect_started is not None:
            type(self).connect_started.set()
        if type(self).connect_delay:
            await asyncio.sleep(type(self).connect_delay)
        if type(self).connect_error is not None:
            raise type(self).connect_error

    def keep_reconnecting(self, invalid_auth_callback=None):
        self.calls.append("keep_reconnecting")
        self.invalid_auth_callback = invalid_auth_callback

    def send_key_command(self, key):
        self.calls.append(("key", key))

    def disconnect(self):
        self.calls.append("disconnect")


class AndroidTVControllerTests(unittest.TestCase):
    def setUp(self):
        FakeRemote.instances.clear()
        FakeRemote.connect_delay = 0.0
        FakeRemote.connect_error = None
        FakeRemote.connect_started = None
        self.temp = tempfile.TemporaryDirectory()
        self.controller = AndroidTVController(
            " 192.168.1.128 ",
            self.temp.name,
            client_name="Kivy Test",
            remote_class=FakeRemote,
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

    def test_connection_errors_keep_their_typed_identity(self):
        FakeRemote.connect_error = CannotConnect("TV is unreachable")
        with self.assertRaises(CannotConnect):
            self.controller.connect()
        self.assertFalse(self.controller.connected)

    def test_pairing_required_error_is_not_rewritten_as_network_failure(self):
        FakeRemote.connect_error = InvalidAuth("Need to pair")
        with self.assertRaises(InvalidAuth):
            self.controller.connect()
        self.assertFalse(self.controller.connected)

    def test_only_explicit_invalid_auth_requires_pairing(self):
        self.assertTrue(is_pairing_required(InvalidAuth("Need to pair")))
        self.assertFalse(is_pairing_required(CannotConnect("TV is unreachable")))
        self.assertFalse(is_pairing_required(TimeoutError("timed out")))

    def test_invalid_auth_during_reconnect_clears_state_and_notifies(self):
        notifications = []
        self.controller.close()
        self.controller = AndroidTVController(
            "192.168.1.128",
            self.temp.name,
            remote_class=FakeRemote,
            on_invalid_auth=lambda: notifications.append("pairing-required"),
        )
        self.controller.connect()
        remote = FakeRemote.instances[-1]
        remote.invalid_auth_callback()
        self.assertFalse(self.controller.connected)
        self.assertEqual(notifications, ["pairing-required"])

    def test_all_app_button_commands_map_to_supported_protocol_names(self):
        self.controller.connect()
        for command, expected in {
            "UP": "DPAD_UP",
            "OK": "DPAD_CENTER",
            "HOME": "HOME",
            "VOLUME_UP": "VOLUME_UP",
            "POWER": "POWER",
            "TV_INPUT": "TV_INPUT",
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
        self.assertFalse(
            any(
                call[0] == "key"
                for call in FakeRemote.instances[0].calls
                if isinstance(call, tuple)
            )
        )

    def test_pairing_code_must_be_six_hex_characters(self):
        for invalid_code in ("12a4", "12G456", "ABCDEF1"):
            with self.subTest(code=invalid_code):
                with self.assertRaisesRegex(ValueError, "6 caracteres hexadecimais"):
                    self.controller.finish_pairing(invalid_code)
        self.assertEqual(FakeRemote.instances, [])

    def test_timed_out_operation_is_cancelled_and_controller_remains_usable(self):
        FakeRemote.connect_delay = 0.2
        with self.assertRaises(ProtocolTimeoutError):
            self.controller.connect(timeout=0.01)

        FakeRemote.connect_delay = 0.0
        self.assertTrue(self.controller.connect(timeout=2))
        self.assertTrue(self.controller.connected)
        self.assertEqual(FakeRemote.instances[0].calls.count("keep_reconnecting"), 1)

    def test_close_cancels_in_flight_operation_and_is_idempotent(self):
        FakeRemote.connect_started = threading.Event()
        FakeRemote.connect_delay = 10
        errors = []

        def connect_in_background():
            try:
                self.controller.connect(timeout=20)
            except Exception as exc:
                errors.append(exc)

        worker = threading.Thread(target=connect_in_background)
        worker.start()
        self.assertTrue(FakeRemote.connect_started.wait(timeout=2))

        self.controller.close(timeout=2)
        worker.join(timeout=2)
        self.controller.close(timeout=2)

        self.assertFalse(worker.is_alive())
        self.assertFalse(self.controller._thread.is_alive())
        self.assertTrue(self.controller._loop.is_closed())
        self.assertFalse(self.controller.connected)
        self.assertTrue(errors)

    def test_key_table_covers_existing_kivy_controls(self):
        for key in [
            "UP",
            "DOWN",
            "LEFT",
            "RIGHT",
            "OK",
            "BACK",
            "HOME",
            "MENU",
            "SETTINGS",
            "POWER",
            "TV_INPUT",
            "VOLUME_UP",
            "VOLUME_DOWN",
            "VOLUME_MUTE",
            "CHANNEL_UP",
            "CHANNEL_DOWN",
            "MEDIA_PLAY_PAUSE",
        ]:
            self.assertIn(key, KEYS)


if __name__ == "__main__":
    unittest.main(verbosity=2)
