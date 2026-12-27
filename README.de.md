# Fibocom L850-GL Linux Driver & Tools

<p align="center">
  <img src="images/l850-gl-front.jpg" alt="Fibocom L850-GL Vorderseite" width="300">
  <img src="images/l850-gl-rear.jpg" alt="Fibocom L850-GL Rückseite" width="300">
</p>

*Vorderseite (links) und Rückseite (rechts) — Herstellermuster, © Fibocom Wireless Inc. [Quelle: L850-GL-Datenblatt, S. 1](https://www.fibocom.com/uploadfiles/2020/09/20200921203633746.pdf).*

[English](README.md) · [IOSM-Anleitung](docs/iosm.md) · [Firmware-Anleitung](docs/firmware.md) · [Technische Details](TECHNICAL.md)

Das Fibocom L850-GL mit Intel XMM7360 läuft über PCIe mit dem im Linux-Kernel enthaltenen Treiber `iosm`. ModemManager steuert das Modem. NetworkManager verwaltet die Verbindungen und stellt sie in den GNOME-Einstellungen bereit.

## Mobilfunk einrichten

```bash
lspci -nnk -d 8086:7360
ls -l /dev/wwan*
mmcli -L
nmcli radio
nmcli device status
nmcli -f NAME,UUID,TYPE,AUTOCONNECT connection show
```

Bei `Kernel driver in use: iosm`, einem XMMRPC-Port und einem GSM-Gerät mit dem Status `disconnected` ist das Modem für die manuelle Verbindung bereit. Bei PCI-Klasse `0000` nach einem Neustart zuerst vollständig herunterfahren, externe Stromversorgung und Dock trennen und kalt starten. Ein erneutes Flashen ist dafür kein sinnvoller erster Schritt.

<p align="center">
  <img src="images/mobile-network.png" width="48%" alt="Nachgestellte GNOME-Mobilfunkeinstellungen">
  <img src="images/iosm-status.png" width="48%" alt="Beispielausgabe der IOSM-Diagnose">
</p>

*Nachgestellte Ansichten mit anonymisierten Beispieldaten. Datenroaming nur einschalten, wenn es der Tarif erlaubt.*

Unter **Einstellungen → Mobilfunk** den Zugangspunkt des Anbieters auswählen. Für manuelle Verbindungen WWAN eingeschaltet lassen und die automatische Verbindung bei jedem Mobilfunkprofil deaktivieren. Die folgenden Befehle verwenden den Beispielnamen `Mobile LTE` für ein bereits eingerichtetes Profil. Vor dem Einschalten auch die anderen Profile prüfen.

```bash
sudo nmcli connection modify 'Mobile LTE' connection.autoconnect no
sudo nmcli radio wwan on
sudo nmcli --wait 120 connection up 'Mobile LTE'
```

Im Hauptverzeichnis des Projekts zeigt `status` den Zustand an. `verify` sendet eine HTTPS-Anfrage über Mobilfunk und kann Kosten verursachen. DNS wird separat geprüft.

```bash
python3 -I tools/L850-Native.py status
python3 -I tools/L850-Native.py verify
```

Zum Trennen genügt `sudo nmcli connection down 'Mobile LTE'`. Die [ausführliche englische Anleitung](docs/iosm.md) enthält Pakete für Arch Linux und Ubuntu, die FCC-Einrichtung, Dateipfade und Hilfe bei Problemen nach dem Aufwachen.

## Wiederherstellung und Update

**Nur für Lenovo 5003 im ThinkPad X380 Yoga mit Original-BIOS und passender PCIe- und ACPI-Zuordnung.** Die Einschränkung gilt für die Firmwarewerkzeuge. Ein Schreibfehler kann das Modem dauerhaft beschädigen. Für den normalen IOSM-Betrieb ist kein Flashvorgang erforderlich.

- [L850-USB-Recovery-5003.zip](L850-USB-Recovery-5003.zip) enthält 20.86 / 5003.05 zur Wiederherstellung.
- [L850-USB-Update-27.30-5003.zip](L850-USB-Update-27.30-5003.zip) enthält 27.30 / 5003.11 für ein optionales Update.

Vor dem Entpacken die [Prüfsummen](SHA256SUMS) abgleichen. Nur ein Paket auswählen. Die [vollständige Anleitung](docs/firmware.md) einschließlich Wiederherstellung des PCIe-Links und Kaltstart vor dem Schreiben lesen. Die [technischen Hinweise](TECHNICAL.md) enthalten Herkunft, Einschränkungen und Protokolle.
