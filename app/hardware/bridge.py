"""Hardware-Bruecke: RFID und Fingerprint hinter einer gemeinsamen Schnittstelle.

Beide Treiber liefern bei erfolgreicher Identifikation ein ID-Token; die
Bridge macht daraus Events fuer die Weboberflaeche (Server-Sent-Events).
"""
import asyncio
import json
import os
from typing import AsyncIterator

from .rfid import RFIDReader
from .fingerprint import FingerprintSensor

SIMULATE = os.environ.get("HARDWARE_SIMULATE", "1") != "0"


class HardwareUnavailable(Exception):
    pass


class Identified:
    def __init__(self, id_token: str, method: str):
        self.id_token = id_token
        self.method = method


class HardwareBridge:
    """Vermittelt zwischen Treibern, DB und Web-Frontend."""

    def __init__(self, simulate: bool = SIMULATE):
        self.simulate = simulate
        self.rfid = RFIDReader(simulate=simulate)
        self.finger = FingerprintSensor(simulate=simulate)
        self._subscribers: set[asyncio.Queue] = set()
        self._tasks = []

    async def start_event_listener(self, on_event):
        """Startet Hintergrund-Loops der Sensoren."""
        self._tasks = [
            asyncio.create_task(self._loop(self.rfid, on_event)),
            asyncio.create_task(self._loop(self.finger, on_event)),
        ]

    async def stop(self):
        self.rfid.close()
        self.finger.close()

    async def _loop(self, device, on_event):
        while True:
            try:
                token = await device.read()
            except Exception:
                await asyncio.sleep(5)
                continue
            if token:
                await self._publish({"method": device.method, "token": token})
                await on_event({"method": device.method, "token": token})

    async def identify(self, method: str) -> Identified:
        """Blockierende Identifikation auf Anforderung der UI (PIN-Flow)."""
        device = {"rfid": self.rfid, "fingerprint": self.finger}.get(method)
        if device is None:
            raise HardwareUnavailable(f"Methode {method} unterstuetzt")
        token = await device.read()
        if not token:
            raise HardwareUnavailable("Kein Lesegeraet erreichbar")
        return Identified(id_token=token, method=method)

    async def enroll(self, method: str) -> str:
        """Registriert neue Karte bzw. neuen Finger und liefert das Token."""
        device = {"rfid": self.rfid, "fingerprint": self.finger}[method]
        return await device.enroll()

    def sse_stream(self) -> AsyncIterator[str]:
        queue: asyncio.Queue = asyncio.Queue()

        async def gen():
            self._subscribers.add(queue)
            try:
                while True:
                    yield {"data": json.dumps(await queue.get())}
            finally:
                self._subscribers.discard(queue)

        return gen()

    async def _publish(self, event: dict):
        for queue in list(self._subscribers):
            await queue.put(event)
