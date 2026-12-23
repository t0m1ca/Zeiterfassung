"""Zeiterfassungs-Terminal Backend.

FastAPI-App: stellt die API fuer die Kiosk-Weboberflaeche bereit und
koppelt RFID-Reader, Fingerprint-Sensor und lokale SQLite-Datenbank.
"""
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from .db import Database
from .hardware import HardwareBridge, HardwareUnavailable

SIMULATE = os.environ.get("HARDWARE_SIMULATE", "1") != "0"
STATIC_DIR = Path(__file__).parent / "static"

db = Database(os.environ.get("DB_PATH", "/var/lib/zeiterfassung/terminal.sqlite"))
hw = HardwareBridge(simulate=SIMULATE)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await db.connect()
    task = hw.start_event_listener(db.on_hardware_event)
    yield
    await hw.stop()
    task.cancel()


app = FastAPI(title="Zeiterfassung Terminal", lifespan=lifespan)


class IdentifyResult(BaseModel):
    method: str          # "rfid" | "fingerprint" | "pin"
    employee_id: str
    name: str


class Booking(BaseModel):
    employee_id: str
    action: str          # "in" | "out" | "break_start" | "break_end"
    method: str


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/events")
async def events():
    """Server-Sent-Events: Hardware-Ereignisse (Karte/Finger) an die UI."""
    from sse_starlette.sse import EventSourceResponse
    return EventSourceResponse(hw.sse_stream())


@app.post("/api/identify", response_model=IdentifyResult)
async def identify(method: str):
    """Identifiziert eine Person per RFID, Fingerprint oder PIN."""
    try:
        result = await hw.identify(method)
    except HardwareUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    employee = await db.get_employee(result.id_token, method)
    if employee is None:
        raise HTTPException(status_code=404, detail="Unbekannter Ausweis/Finger")
    return IdentifyResult(method=method, employee_id=employee["id"], name=employee["name"])


@app.post("/api/booking")
async def booking(b: Booking):
    """Legt eine Buchung an. Offline zuerst in SQLite, Sync-Queue follow-up."""
    entry = await db.add_booking(b.employee_id, b.action, b.method)
    return {"ok": True, "entry": entry}


@app.post("/api/enroll")
async def enroll(employee_id: str, method: str, supervisor_token: str):
    """Neue Karte/einen Finger registrieren; benoetigt Admin-Freigabe."""
    await db.require_supervisor(supervisor_token)
    token = await hw.enroll(method)
    await db.bind_credential(employee_id, method, token)
    return {"ok": True}
