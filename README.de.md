# Fibocom L850-GL Linux Driver & Tools

<p align="center">
  <img src="images/l850-gl-front.jpg" alt="Fibocom L850-GL Vorderseite" width="300">
  <img src="images/l850-gl-rear.jpg" alt="Fibocom L850-GL Rückseite" width="300">
</p>

*Vorderseite (links) und Rückseite (rechts) — Herstellermuster, © Fibocom Wireless Inc. [Quelle: L850-GL-Datenblatt, S. 1](https://www.fibocom.com/uploadfiles/2020/09/20200921203633746.pdf).*

[English README](README.md) · [Technische Dokumentation](TECHNICAL.md)

## GNOME 51 und LTE unter Arch Linux

**[Version 2.4 herunterladen](gnome/packages/L850-Update-2.4.zip?raw=1)** · [Installation und Bedienung auf Englisch](gnome/README.md) · [Alle Pakete und Updates](gnome/packages/README.md) · [Quellcode](gnome/) · [Prüfsummen](gnome/packages/SHA256SUMS)

Die Erweiterung steuert LTE über die GNOME-Schnelleinstellungen. Sie verwaltet APNs, zeigt die Signalstärke an und kann eine vorhandene Datensitzung wiederverwenden. Voraussetzung ist der separat installierte [SPAT-Treiber für XMM7360](https://github.com/SimPilotAdamT/xmm7360-pci-spat/tree/27c1b26). Für ein funktionierendes Modem ist kein Firmware-Update erforderlich.

Version 2.3 funktionierte auf dem X380 Yoga mit 16 GB RAM, coreboot und GNOME 51.2. Version 2.4 unterstützt eine Neuinstallation und das direkte Update von 2.3. Bei deutscher Systemsprache erscheint die Oberfläche automatisch auf Deutsch. Sonst verwendet sie Englisch.

### Vorschau der GNOME-Erweiterung 2.4

Die Abbildungen zeigen das Menü und die APN-Einstellungen mit Beispieldaten. Beschriftungen und Werte stammen aus dem 2.4-Code. Das Layout ist nachgebildet.

<p align="center">
  <img src="images/gnome/quick-settings-de.png" width="41%" alt="LTE-Menü mit Profil MEO, Signalstärke und besuchtem Netz Telekom.de">
  <img src="images/gnome/preferences-de.png" width="51%" alt="APN-Einstellungen mit dem Profil MEO, dem APN internet und einem Abfrageintervall von 30 Sekunden">
</p>

<details>
<summary>Original-Screenshot aus Michael Rucks Projekt</summary>

<p align="center">
  <img src="images/gnome/upstream-toggle.png" width="342" alt="Oranger Mobile-Data-Schalter der ursprünglichen GNOME-Erweiterung">
</p>

Der ursprüngliche Schalter zeigt Netz und Signal direkt in der Kachel. In Version 2.4 öffnet der Pfeil neben „LTE · L850“ weitere Details und die Profilverwaltung.

Unveränderter [Screenshot von Michael Ruck](https://github.com/michaelruck/fibocom-l850-gnome-lte/blob/92399c946a95043f1099edae2fdb6d6d5e16a0fd/docs/screenshot-toggle.png) aus *fibocom-l850-gnome-lte* · [GPL-3.0-or-later](gnome/LICENSE).

</details>

## USB-Recovery und Firmware-Update

Am 24.12.2026 auf einem ThinkPad X380 Yoga (8 GB, i7-8550U, originales Lenovo-BIOS, Ubuntu mit Kernel 6.8.0-149-generic) erfolgreich getestet. Das Modem war über PCIe sichtbar, stellte aber keine WWAN-Schnittstellen zur Verfügung. Die Wiederherstellung über den nativen USB-Bootloader und das anschließende Update funktionierten. Nach vollständiger Stromunterbrechung meldete ModemManager Firmware **18500.5001.07.05.27.30**. Auf dem zweiten X380 Yoga mit 16 GB RAM und coreboot funktionierte die LTE-Datenverbindung anschließend unter Arch Linux mit SPAT.

## Firmware-Downloads

- [L850-USB-Recovery-5003.zip](L850-USB-Recovery-5003.zip) — Firmware 20.86 / 5003.05, Wiederherstellung.
- [L850-USB-Update-27.30-5003.zip](L850-USB-Update-27.30-5003.zip) — Firmware 27.30 / 5003.11, erfolgreich aktualisiert.
- [SHA256-Prüfsummen](SHA256SUMS)
- [Quellcode Recovery](recover-20.86.py), [Quellcode Update](recover-27.30.py)

Die ZIPs enthalten die originale Firmware, FlsTool, MiniDownloadTool und unseren Python-Wrapper. Jeweils die Datei `recover.py` aus dem entpackten ZIP verwenden.

## 1. Voraussetzungen

**Achtung: Es wird echte Modem-Firmware geschrieben.** Variante 8086:0020 (Lenovo 5003), nicht HP 5001 oder andere Lenovo-Varianten. Akku einbauen, mindestens 25 % Ladung, Netzteil anschließen. Nicht während des Schreibens ausschalten. Lokales Terminal oder SSH über WLAN/LAN, nicht über LTE. Die Skripte prüfen die Hardware und brechen bei unerwarteten Werten ab. Keine separaten Carrier-NVM-Dateien werden geflasht.

```bash
sudo apt update
sudo apt install python3 pciutils usbutils unzip libusb-1.0-0 \
    linux-headers-$(uname -r) acpi-call-dkms modemmanager
sudo modprobe acpi_call
ls -l /proc/acpi/call
```

Falls Secure Boot das DKMS-Modul blockiert, ein korrekt signiertes Modul beziehungsweise die dokumentierte Prozedur der Distribution verwenden. Beim Test war Secure Boot deaktiviert.

## 2. Diagnose

```bash
lspci -nnk -d 8086:7360
lspci -t
sudo dmesg | grep -Ei 'iosm|xmm7360|wwan|feedb007'
lsusb
rfkill list
ls -l /dev/wwan* 2>/dev/null
mmcli -L
cat /sys/bus/pci/devices/0000:3f:00.0/firmware_node/path
sudo setpci -s 00:1d.3 CAP_EXP+10.w
sudo setpci -s 3f:00.0 08.l 2c.l
```

Beim getesteten X380 Yoga: PCIe-Endpoint 3f:00.0, Root-Port 00:1d.3, ACPI-Pfad `\_SB_.PCI0.RP12.PXSX`, Link-Control 0042. Normale Klasse/Subsystem: `0d400001` und `00208086`. Nicht blind auf andere Geräte übertragen.

## 3. Recovery auf 20.86

ZIP herunterladen beziehungsweise per SCP übertragen:

```bash
scp L850-USB-Recovery-5003.zip user@Yoga:~/
```

Auf dem Yoga:

```bash
cd ~
mkdir -p L850-Recovery
unzip L850-USB-Recovery-5003.zip -d L850-Recovery
cd L850-Recovery
chmod +x MiniDownloadTool FlsTool
sudo python3 recover.py --check
```

Nur bei erfolgreicher Prüfung:

```bash
sudo systemctl stop ModemManager
sudo python3 recover.py --flash
```

`FLASH` eingeben. Auf `Upgrade Success` und Exit 0 warten. Währenddessen nicht neu starten. Das Skript startet den USB-Downloader vor dem ACPI-Reset, damit er den kurzzeitig erscheinenden Flashloader 8087:07f5 übernehmen kann. Das Log liegt als `flash-*.log` im Verzeichnis.

## 4. PCIe wieder aktivieren, Kaltstart

Erst nach erfolgreichem Flash:

```bash
sudo setpci -s 00:1d.3 CAP_EXP+10.w=0000:0010
sudo poweroff
```

Wenn das Gerät nach dem Start nicht funktioniert, vollständige Stromunterbrechung:

1. Ins Lenovo-BIOS (F1) gehen, Netzteil abziehen.
2. **Config → Power → Disable Built-in Battery** ausführen. Das Yoga schaltet sich aus.
3. Etwa 30 Sekunden warten, Netzteil anschließen und einschalten.

Dieser Schritt hat das konkrete Initialisierungsproblem nach dem 27.30-Update behoben. Anschließend wieder für ausreichende Akkuladung und Netzstrom sorgen.

```bash
sudo systemctl start ModemManager
lspci -nnk -d 8086:7360
sudo dmesg | grep -Ei 'iosm|xmm7360|wwan|feedb007'
ls -l /dev/wwan* 2>/dev/null
mmcli -L
mmcli -m 0 | grep -i firmware
```

## 5. Update auf 27.30

Erstes ZIP aufbewahren. Zweites Paket herunterladen bzw. per SCP übertragen, dann:

```bash
cd ~
mkdir -p L850-Update
unzip L850-USB-Update-27.30-5003.zip -d L850-Update
cd L850-Update
chmod +x MiniDownloadTool FlsTool
sudo python3 recover.py --check
sudo systemctl stop ModemManager
sudo python3 recover.py --flash
```

`FLASH` bestätigen und `Upgrade Success` abwarten. Schritt 4 wiederholen, einschließlich vollständiger Stromunterbrechung, falls die Initialisierung fehlschlägt. Erwartete tatsächlich gemeldete Firmware:

```text
firmware revision: 18500.5001.07.05.27.30
```

## 6. Modem testen

```bash
sudo systemctl start ModemManager
mmcli -L
mmcli -m 0
sudo mmcli -m 0 --enable
nmcli device status
```

Falls ein anderer Modemindex angezeigt wird, diesen statt 0 verwenden. SIM, Registrierung und LTE-Datenverbindung gesondert testen. Bei PCIe-Betrieb sind die WWAN-Ports unter /dev/wwan* sichtbar und das Modem muss nicht in lsusb auftauchen.

## Troubleshooting

- `rev ff` / D3cold → D0 / MSI-Fehler: PCIe-Gerät nach dem Flash nicht erreichbar. Kaltstart.
- `class 000000`, Subsystem 00000000, BAR nicht zugewiesen: vollständige Stromunterbrechung über BIOS wie oben. Genau dieses Problem wurde so behoben.
- Unerwartete Hardware-Prüfung: nicht einfach Sicherheitsprüfungen entfernen.
- Bei Flash-Fehler das Log prüfen, nicht fortlaufend Resets auslösen.

Weitere Hintergründe und Quellen: [TECHNICAL.md](TECHNICAL.md).
