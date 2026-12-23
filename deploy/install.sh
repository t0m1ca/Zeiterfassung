#!/usr/bin/env bash
# Installiert die Zeiterfassungs-App auf einem Raspberry Pi OS Lite-System.
# Wird normalerweise vom pi-gen-Image-Aufbau aufgerufen; geht aber auch manuell.
set -euo pipefail

APP_DIR=/opt/zeiterfassung
DATA_DIR=/var/lib/zeiterfassung
USER=terminal

[ "$(id -u)" -eq 0 ] || { echo "Bitte als root ausfuehren"; exit 1; }

id -u "$USER" &>/dev/null || useradd -m -s /usr/bin/bash "$USER"
mkdir -p "$APP_DIR" "$DATA_DIR"
chown -R "$USER:$USER" "$DATA_DIR"

# Abhaengigkeiten
apt-get update
apt-get install -y --no-install-recommends \
  python3-venv python3-pip chromium-browser \
  plymouth plymouth-themes \
  python3-rpi.gpio i2c-tools

# UART/SPI fuer RFID & Fingerprint aktivieren
grep -q '^enable_uart=1' /boot/config.txt 2>/dev/null || echo 'enable_uart=1' >> /boot/config.txt
grep -q '^dtparam=spi=on' /boot/config.txt 2>/dev/null || echo 'dtparam=spi=on' >> /boot/config.txt

# App
rsync -a --delete "$(dirname "$0")/../app/" "$APP_DIR/app/"
rsync -a "$(dirname "$0")/../requirements.txt" "$APP_DIR/"
sudo -u "$USER" python3 -m venv "$APP_DIR/.venv"
sudo -u "$USER" "$APP_DIR/.venv/bin/pip" install -r "$APP_DIR/requirements.txt"

# Plymouth-Splash mit eigenem Logo installieren
cp -r "$(dirname "$0")/../config/splash" /usr/share/plymouth/themes/zeiterfassung
plymouth-set-default-theme -R zeiterfassung

# Dienste
cp "$(dirname "$0")"/{zeiterfassung,kiosk}.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable zeiterfassung.service kiosk.service

echo "Installation abgeschlossen. Neustart empfohlen."
