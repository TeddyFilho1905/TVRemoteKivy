"""Android TV Remote Protocol v2 adapter used by the Kivy application.

The library owns the protocol details (TLS, pairing, protobuf and key codes).
This adapter keeps its asyncio event loop on one worker thread, because the
underlying client binds its transports and futures to that loop.
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import logging
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

from androidtvremote2 import AndroidTVRemote
from androidtvremote2.exceptions import CannotConnect, ConnectionClosed, InvalidAuth

LOGGER = logging.getLogger(__name__)

KEYS = {
    "UP": "DPAD_UP",
    "DOWN": "DPAD_DOWN",
    "LEFT": "DPAD_LEFT",
    "RIGHT": "DPAD_RIGHT",
    "OK": "DPAD_CENTER",
    "DPAD_UP": "DPAD_UP",
    "DPAD_DOWN": "DPAD_DOWN",
    "DPAD_LEFT": "DPAD_LEFT",
    "DPAD_RIGHT": "DPAD_RIGHT",
    "DPAD_CENTER": "DPAD_CENTER",
    "BACK": "BACK",
    "HOME": "HOME",
    "MENU": "MENU",
    "SETTINGS": "SETTINGS",
    "POWER": "POWER",
    "TV_POWER": "TV_POWER",
    "TV_INPUT": "TV_INPUT",
    "VOLUME_UP": "VOLUME_UP",
    "VOLUME_DOWN": "VOLUME_DOWN",
    "VOLUME_MUTE": "VOLUME_MUTE",
    "MUTE": "MUTE",
    "CHANNEL_UP": "CHANNEL_UP",
    "CHANNEL_DOWN": "CHANNEL_DOWN",
    "MEDIA_PLAY_PAUSE": "MEDIA_PLAY_PAUSE",
}


class ProtocolTimeoutError(TimeoutError):
    """Raised when a protocol operation exceeds its caller-supplied timeout."""


def is_pairing_required(error: BaseException) -> bool:
    """Return true only for the protocol library's explicit pairing/auth error."""
    return isinstance(error, InvalidAuth)


class AndroidTVController:
    """Thread-safe synchronous facade over androidtvremote2's async API."""

    def __init__(
        self,
        ip: str,
        storage_dir: str | Path,
        client_name: str = "TV Remote",
        remote_class: type[Any] | None = None,
        on_invalid_auth: Callable[[], None] | None = None,
    ) -> None:
        self.ip = ip.strip()
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.certfile = self.storage_dir / "cert.pem"
        self.keyfile = self.storage_dir / "key.pem"
        self._remote_class = remote_class or AndroidTVRemote
        self.client_name = client_name
        self._on_invalid_auth = on_invalid_auth
        self._remote: Any | None = None
        self._connected = False
        self._closing = False
        self._closed = False
        self._lock = threading.RLock()
        self._close_lock = threading.Lock()
        self._close_future: concurrent.futures.Future[None] | None = None
        self._loop = asyncio.new_event_loop()
        self._loop_ready = threading.Event()
        self._thread = threading.Thread(
            target=self._run_loop,
            name="tv-remote-asyncio",
            daemon=True,
        )
        self._thread.start()
        if not self._loop_ready.wait(timeout=5):
            raise RuntimeError("The Android TV event loop did not start.")

    @property
    def connected(self) -> bool:
        """Whether the adapter currently considers the remote connected."""
        with self._lock:
            return self._connected

    def _run_loop(self) -> None:
        asyncio.set_event_loop(self._loop)
        self._loop.call_soon(self._loop_ready.set)
        try:
            self._loop.run_forever()
        finally:
            pending = asyncio.all_tasks(self._loop)
            for task in pending:
                task.cancel()
            if pending:
                self._loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
            self._loop.close()

    def _run(self, coro: Any, timeout: float = 25) -> Any:
        if timeout <= 0:
            coro.close()
            raise ValueError("timeout must be greater than zero")
        with self._lock:
            if self._closing or self._closed or not self._loop.is_running():
                coro.close()
                raise RuntimeError("The Android TV controller is closing or closed.")
            future = asyncio.run_coroutine_threadsafe(coro, self._loop)
        try:
            return future.result(timeout=timeout)
        except concurrent.futures.TimeoutError as exc:
            future.cancel()
            raise ProtocolTimeoutError(
                f"The protocol operation exceeded its {timeout:g}-second timeout."
            ) from exc

    async def _client(self) -> Any:
        if self._remote is None:
            self._remote = self._remote_class(
                self.client_name,
                str(self.certfile),
                str(self.keyfile),
                self.ip,
                loop=self._loop,
                enable_ime=False,
            )
            await self._remote.async_generate_cert_if_missing()
        return self._remote

    def _keep_reconnecting(self, remote: Any) -> None:
        remote.keep_reconnecting(invalid_auth_callback=self._handle_invalid_auth)

    def _handle_invalid_auth(self) -> None:
        with self._lock:
            self._connected = False
        if self._on_invalid_auth is not None:
            try:
                self._on_invalid_auth()
            except Exception:
                LOGGER.exception("Invalid-auth callback failed")

    def _mark_connected(self) -> None:
        with self._lock:
            if self._closing or self._closed:
                raise RuntimeError("The controller closed while the connection was starting.")
            self._connected = True

    def start_pairing(self, timeout: float = 25) -> bool:
        async def operation() -> None:
            remote = await self._client()
            await remote.async_start_pairing()

        self._run(operation(), timeout)
        return True

    def finish_pairing(self, code: str, timeout: float = 35) -> bool:
        code = str(code).strip()
        if len(code) != 6 or any(char not in "0123456789abcdefABCDEF" for char in code):
            raise ValueError("O código de pareamento deve conter 6 caracteres hexadecimais.")

        async def operation() -> None:
            remote = await self._client()
            await remote.async_finish_pairing(code)
            await remote.async_connect()
            self._keep_reconnecting(remote)

        self._run(operation(), timeout)
        self._mark_connected()
        return True

    def connect(self, timeout: float = 20) -> bool:
        async def operation() -> None:
            remote = await self._client()
            await remote.async_connect()
            self._keep_reconnecting(remote)

        self._run(operation(), timeout)
        self._mark_connected()
        return True

    def send_key(self, key: str, timeout: float = 8) -> bool:
        with self._lock:
            if not self._connected or self._remote is None:
                raise RuntimeError("Não conectado. Pareie ou conecte primeiro.")
            remote = self._remote

        try:
            protocol_key = KEYS[key.upper()]
        except (AttributeError, KeyError) as exc:
            raise ValueError(f"Comando de tecla não suportado: {key!r}") from exc

        async def operation() -> None:
            remote.send_key_command(protocol_key)

        self._run(operation(), timeout)
        return True

    def disconnect(self, timeout: float = 8) -> None:
        async def operation() -> None:
            if self._remote is not None:
                self._remote.disconnect()
                self._remote = None

        try:
            self._run(operation(), timeout)
        finally:
            with self._lock:
                self._connected = False

    async def _shutdown_remote(self) -> None:
        if self._remote is not None:
            self._remote.disconnect()
            self._remote = None
        with self._lock:
            self._connected = False

    def close(self, timeout: float = 8) -> None:
        """Disconnect and stop the event-loop thread; safe to call repeatedly."""
        if timeout <= 0:
            raise ValueError("timeout must be greater than zero")

        with self._close_lock:
            with self._lock:
                if self._closed:
                    return
                self._closing = True
                if self._close_future is None and self._loop.is_running():
                    self._close_future = asyncio.run_coroutine_threadsafe(
                        self._shutdown_remote(), self._loop
                    )
                shutdown_future = self._close_future

            if shutdown_future is not None and not shutdown_future.done():
                try:
                    shutdown_future.result(timeout=timeout)
                except concurrent.futures.TimeoutError:
                    shutdown_future.cancel()
                    LOGGER.warning("Timed out while disconnecting the Android TV remote")
                except concurrent.futures.CancelledError:
                    pass
                except Exception:
                    LOGGER.exception("Failed to disconnect the Android TV remote cleanly")

            if self._loop.is_running():
                self._loop.call_soon_threadsafe(self._loop.stop)
            self._thread.join(timeout=timeout)
            if self._thread.is_alive():
                raise ProtocolTimeoutError(
                    f"The Android TV event-loop thread did not stop within {timeout:g} seconds."
                )
            with self._lock:
                self._closed = True
                self._connected = False
                self._remote = None


__all__ = [
    "AndroidTVController",
    "CannotConnect",
    "ConnectionClosed",
    "InvalidAuth",
    "is_pairing_required",
    "KEYS",
    "ProtocolTimeoutError",
]
