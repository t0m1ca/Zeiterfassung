"""SQLite-Wrapper: Offline-Zwischenspeicher aller Buchungen und Credentials."""
import aiosqlite

SCHEMA = """
CREATE TABLE IF NOT EXISTS employees (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    pin_hash TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS credentials (
    employee_id TEXT NOT NULL REFERENCES employees(id),
    method TEXT NOT NULL,          -- rfid | fingerprint
    token TEXT NOT NULL,           -- UID bzw. Finger-Template-ID
    approved_by TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (method, token)
);

CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_id TEXT NOT NULL REFERENCES employees(id),
    action TEXT NOT NULL,          -- in | out | break_start | break_end
    method TEXT NOT NULL,
    booked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    synced INTEGER NOT NULL DEFAULT 0
);
"""


class Database:
    def __init__(self, path: str):
        self.path = path
        self.conn: aiosqlite.Connection | None = None

    async def connect(self):
        self.conn = await aiosqlite.connect(self.path)
        await self.conn.executescript(SCHEMA)
        await self.conn.commit()

    async def get_employee(self, token: str, method: str):
        cur = await self.conn.execute(
            """SELECT e.id, e.name FROM employees e
               JOIN credentials c ON c.employee_id = e.id
               WHERE c.token = ? AND c.method = ?""",
            (token, method),
        )
        return await cur.fetchone()

    async def add_booking(self, employee_id: str, action: str, method: str):
        cur = await self.conn.execute(
            "INSERT INTO bookings (employee_id, action, method) VALUES (?, ?, ?)",
            (employee_id, action, method),
        )
        await self.conn.commit()
        return {"id": cur.lastrowid, "employee_id": employee_id, "action": action}

    async def bind_credential(self, employee_id: str, method: str, token: str, approved_by="admin"):
        await self.conn.execute(
            "INSERT OR REPLACE INTO credentials (employee_id, method, token, approved_by) VALUES (?, ?, ?, ?)",
            (employee_id, method, token, approved_by),
        )
        await self.conn.commit()

    async def require_supervisor(self, supervisor_token: str):
        # Platzhalter: Supervisor-Pruefung (Admin-NFC oder Backend-Freigabe)
        if not supervisor_token:
            raise PermissionError("Freigabe erforderlich")

    async def on_hardware_event(self, event: dict):
        """Wird vom Hardware-Bridge bei Identifikation per NFC/Finger aufgerufen."""
        # UI-Benachrichtigung bzw. sofortige Buchung -> vom Frontend per SSE empfangen
        return event
