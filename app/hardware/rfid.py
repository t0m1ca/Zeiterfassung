"""RFID-Reader-Treiber (Adapter).

Erwartet per Standard einen RC522/PN532 ueber SPI bzw. USB. Die genaue
Ansteuerung haengt vom konkreten Modell ab; hier ein einfach austauschbarer
Adapter mit Demo-Modus.
"""
import asyncio
import os
import random

SIMULATE = os.environ.get("HARDWARE_SIMULATE", "1") != "0"


class RFIDReader:
    method = "rfid"

    def __init__(self, simulate: bool = SIMULATE):
        self.simulate = simulate
        self._reader = None
        if not simulate:
            # Beispiel (RC522 via mfrc522-Paket, SPI):
            # from mfrc522 import SimpleMFRC522
            # self._reader = SimpleMFRC522()
            raise NotImplementedError("RFID-Treiber fuer konkretes Modell einbinden")

    async def read(self) -> str | None:
        """Wartet auf eine Karte, liefert UID als Hex-String oder None."""
        if self.simulate:
            await asyncio.sleep(30)   # Demo: alle 30 s eine simulierte Karte
            return "04%012X" % random.getrandbits(48)
        loop = asyncio.get_running_loop()
        uid, _ = await loop.run_in_executor(None, self._reader.read_id)
        return f"{uid:016X}" if uid else None

    async def enroll(self) -> str:
        if self.simulate:
            return "04ENROLL%08X" % random.getrandbits(32)
        _, token = await asyncio.get_running_loop().run_in_executor(None, self._reader.write, b"")
        return token

    def close(self):
        if self._reader is not None:
            pass
