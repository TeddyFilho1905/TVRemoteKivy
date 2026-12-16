"""Android TV Remote Protocol v2 adapter used by the Kivy application.

The library owns the protocol details (TLS, pairing, protobuf and key codes).
This adapter keeps its asyncio event loop on one worker thread, because the
underlying client binds its transports and futures to that loop.
"""
import asyncio
import threading
from pathlib import Path

from androidtvremote2 import AndroidTVRemote

KEYS = {
    "UP": "DPAD_UP", "DOWN": "DPAD_DOWN", "LEFT": "DPAD_LEFT",
    "RIGHT": "DPAD_RIGHT", "OK": "DPAD_CENTER", "DPAD_UP": "DPAD_UP",
    "DPAD_DOWN": "DPAD_DOWN", "DPAD_LEFT": "DPAD_LEFT",
    "DPAD_RIGHT": "DPAD_RIGHT", "DPAD_CENTER": "DPAD_CENTER",
    "BACK": "BACK", "HOME": "HOME", "MENU": "MENU",
    "SETTINGS": "SETTINGS", "POWER": "POWER", "TV_POWER": "TV_POWER",
    "TV_INPUT": "TV_INPUT", "VOLUME_UP": "VOLUME_UP",
    "VOLUME_DOWN": "VOLUME_DOWN", "VOLUME_MUTE": "VOLUME_MUTE",
    "MUTE": "MUTE", "CHANNEL_UP": "CHANNEL_UP", "CHANNEL_DOWN": "CHANNEL_DOWN",
    "MEDIA_PLAY_PAUSE": "MEDIA_PLAY_PAUSE",
}


class AndroidTVController:
    """Thread-safe synchronous facade over androidtvremote2's async API."""
    def __init__(self, ip, storage_dir, client_name="TV Remote", remote_class=None):
        self.ip = ip.strip()
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.certfile = self.storage_dir / "cert.pem"
        self.keyfile = self.storage_dir / "key.pem"
        self._remote_class = remote_class or AndroidTVRemote
        self.client_name = client_name
        self._remote = None
        self._connected = False
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._loop.run_forever, name="tv-remote-asyncio", daemon=True)
        self._thread.start()

    @property
    def connected(self):
        return self._connected

    def _run(self, coro, timeout=25):
        future = asyncio.run_coroutine_threadsafe(coro, self._loop)
        return future.result(timeout=timeout)

    async def _client(self):
        if self._remote is None:
            self._remote = self._remote_class(
                self.client_name, str(self.certfile), str(self.keyfile), self.ip,
                loop=self._loop, enable_ime=False,
            )
            await self._remote.async_generate_cert_if_missing()
        return self._remote

    def start_pairing(self, timeout=25):
        async def operation():
            remote = await self._client()
            await remote.async_start_pairing()
        self._run(operation(), timeout)
        return True

    def finish_pairing(self, code, timeout=35):
        code = str(code).strip()
        if len(code) != 6 or any(c not in "0123456789abcdefABCDEF" for c in code):
            raise ValueError("O código de pareamento deve conter 6 caracteres hexadecimais.")
        async def operation():
            remote = await self._client()
            await remote.async_finish_pairing(code)
            await remote.async_connect()
            remote.keep_reconnecting()
        self._run(operation(), timeout)
        self._connected = True
        return True

    def connect(self, timeout=20):
        async def operation():
            remote = await self._client()
            await remote.async_connect()
            remote.keep_reconnecting()
        self._run(operation(), timeout)
        self._connected = True
        return True

    def send_key(self, key, timeout=8):
        if not self._connected or self._remote is None:
            raise RuntimeError("Não conectado. Pareie ou conecte primeiro.")
        try:
            protocol_key = KEYS[key.upper()]
        except (AttributeError, KeyError):
            raise ValueError(f"Comando de tecla não suportado: {key!r}")
        # Sending a protobuf command is synchronous but must execute on the
        # library's event-loop thread where the transport lives.
        async def operation():
            self._remote.send_key_command(protocol_key)
        self._run(operation(), timeout)
        return True

    def disconnect(self, timeout=8):
        async def operation():
            if self._remote is not None:
                self._remote.disconnect()
                self._remote = None
        if not self._loop.is_closed():
            self._run(operation(), timeout)
        self._connected = False

    def close(self):
        try:
            self.disconnect()
        finally:
            if self._loop.is_running():
                self._loop.call_soon_threadsafe(self._loop.stop)
            if self._thread.is_alive():
                self._thread.join(timeout=2)
            if not self._loop.is_closed():
                self._loop.close()
