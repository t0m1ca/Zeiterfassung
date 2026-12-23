# Zeiterfassung – Terminal

Zeiterfassungs-Terminal auf Basis eines Raspberry Pi 4 mit Touch-Display, RFID-Reader und Fingerprint-Sensor.

## Architektur

- **OS:** Raspberry Pi OS Lite (64-bit), komplett provisioniert aus diesem Repo
- **Backend:** Python (FastAPI), UART/USB-Anbindung von RFID-Reader und Fingerprint-Sensor
- **Frontend:** statische Web-Oberfläche (`app/static/`), im Kiosk-Browser auf dem Display
- **Datenhaltung:** lokale SQLite-Datenbank als Offline-Zwischenspeicher, Synchronisation an das Backend/Server
- **CI/CD:** GitHub Actions baut ein fertiges Raspberry-Pi-OS-Image (pi-gen) inkl. App, Kiosk-Modus und Boot-Splash-Screen

```
┌────────────────────────────────────────────┐
│ Raspberry Pi 4                             │
│  ┌──────────┐   ┌───────────────────────┐  │
│  │ Display   │   │ kiosk-browser (chromium) │  │
│  └────┬─────┘   └──────────┬────────────┘  │
│       │ http://localhost    │ /api/events   │
│  ┌────▼─────────────────────▼─────┐        │
│  │ FastAPI (systemd: zeiterfassung)│        │
│  │  · /api/identify               │        │
│  │  · /api/booking                │        │
│  │  · /api/enroll                 │        │
│  │  · SQLite (offline queue)      │        │
│  └────┬──────────────┬────────────┘        │
│   ┌───▼───┐      ┌───▼─────────┐           │
│   │ RFID  │      │ Fingerprint │           │
│   └───────┘      └─────────────┘           │
└────────────────────────────────────────────┘
```

## Ablauf Provisionierung

1. Push auf `main` triggert `.github/workflows/build.yml`
2. pi-gen baut ein Raspberry-Pi-OS-Lite-Image mit:
   - Plymouth-Splash-Screen mit eigenem Logo (`config/splash/`)
   - installierter App + systemd-Diensten (Backend, Kiosk-Browser, Sync)
   - aktiviertem UART/USB für RFID und Fingerprint
3. fertiges Image (`*.img.xz`) wird als GitHub-Artifact/Release bereitgestellt
4. Image mit Raspberry Pi Imager auf die SD-Karte flashen, Pi starten, fertig

## Projektstruktur

```
app/                 FastAPI-Backend
  main.py            API + App-Start
  db.py              SQLite-Schema und -Zugriff
  hardware/rfid.py   RFID-Reader (Platzhalter je nach Modell)
  hardware/fingerprint.py  Fingerprint-Sensor
  static/index.html  Web-Oberfläche (Kiosk-Frontend)
config/splash/       Plymouth-Theme (eigenes Boot-Logo)
deploy/              systemd-Units, Install-Skripte
.github/workflows/   CI: Image-Bau mit pi-gen
```

## Hardware (Annahmen, in der Praxis anpassen)

- RFID: RC522 / PN532 über SPI bzw. USB
- Fingerprint: Adafruit AS608 (R30x-Protokoll) über UART
- Display: offizielles 7-Zoll-Touch oder HDMI-Touch

Die Hardware-Module sind bewusst als Adapter mit klarer Schnittstelle (`identify()` → Methode + ID) umgesetzt, damit Modelle getauscht werden können.

## Entwicklung lokal

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
# http://localhost:8000
```

Ohne echte Hardware laufen die Sensoren im Demo-Modus (`HARDWARE_SIMULATE=1`).
