"""Fingerprint-Sensor-Treiber (Adapter).

Erwartet per Standard einen AS608/R30x-Sensor ueber UART (z. B.
Adafruit-Fingerprint-Bibliothek). Demo-Modus ohne Hardware.
"""
import asyncio
import os
import random

SIMULATE = os.environ.get("HARDWARE_SIMULATE", "1") != "0"


class FingerprintSensor:
    method = "fingerprint"

    def __init__(self, simulate: bool = SIMULATE):
        self.simulate = simulate
        self._sensor = None
        if not simulate:
            # Beispiel (Adafruit AS608 via UART):
            # import adafruit_fingerprint
            # import board, busio
            # uart = busio.UART(board.TX, board.RX, baudrate=57600)
            # self._sensor = adafruit_fingerprint.Adafruit_Fingerprint(uart)
            raise NotImplementedError("Fingerprint-Treiber fuer konkretes Modell einbinden")

    async def read(self) -> str | None:
        """Wartet auf einen Finger, liefert Template-ID als String oder None."""
        if self.simulate:
            await asyncio.sleep(45)
            return f"fp-{random.randint(1, 127)}"
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, self._read_blocking)

    def _read_blocking(self) -> str | None:
        # Platzhalter: 2 Scans abgleichen und Template-ID zurueckgeben
        return None

    async def enroll(self) -> str:
        if self.simulate:
            return f"fp-{random.randint(1, 127)}"
        return await asyncio.get_running_loop().run_in_executor(None, self._enroll_blocking)

    def _enroll_blocking(self) -> str:
        raise NotImplementedError("Enrollment fuer konkretes Modell implementieren")

    def close(self):
        pass
