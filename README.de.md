# Fibocom L850-GL Linux Driver & Tools

<p align="center">
  <img src="images/l850-gl-front.jpg" alt="Fibocom L850-GL Vorderseite" width="300">
  <img src="images/l850-gl-rear.jpg" alt="Fibocom L850-GL Rückseite" width="300">
</p>

*Vorderseite (links) und Rückseite (rechts) — Herstellermuster, © Fibocom Wireless Inc. [Quelle: L850-GL-Datenblatt, S. 1](https://www.fibocom.com/uploadfiles/2020/09/20200921203633746.pdf).*

[English README](README.md) · [Technische Dokumentation](TECHNICAL.md)

## GNOME 51 und LTE unter Arch Linux

**[Version 2.5 herunterladen](gnome/packages/L850-Update-2.5.zip?raw=1)** · [Installation und Bedienung auf Englisch](gnome/README.md) · [Paketinhalt und Prüfung](gnome/packages/README.md) · [Quellcode](gnome/) · [Prüfsummen](gnome/packages/SHA256SUMS)

**Ein ZIP enthält die Erweiterung für GNOME Shell 51, die Profileinstellungen, `l850ctl` und den lokalen systemd-Dienst.** Der Installer richtet alle Komponenten ein. Ein separater Patch für GNOME Shell 51 ist nicht erforderlich. Installiere zuerst den [SPAT-Treiber für XMM7360 und die zugehörigen Programme](https://github.com/SimPilotAdamT/xmm7360-pci-spat/tree/27c1b26). Ein funktionierendes Modem braucht kein Firmware-Update.

Über die LTE-Kachel in den Schnelleinstellungen kannst du LTE umschalten, einen APN auswählen, die Signalstärke ablesen und eine Datensitzung fortsetzen.

### APN-Profile in 2.5

Öffne **LTE · L850 → APN und Profile …**. Bei einer Neuinstallation gibt es nur **Standard**. Über **Profil hinzufügen** legst du einen Namen und APN fest. Eigene Profile kannst du bearbeiten oder löschen. **Aktuelles Profil** zeigt bei bestehender Verbindung das verwendete Profil. Wenn du ein anderes auswählst, verbinde LTE erneut.

### Vorschau der GNOME-Erweiterung 2.5

Die Vorschau bildet die Oberfläche von Version 2.5 anhand des Codes mit Beispieldaten nach.

<p align="center">
  <img src="images/gnome/quick-settings-de.png" width="41%" alt="LTE-Menü mit Standard als aktuellem Profil">
  <img src="images/gnome/preferences-de.png" width="51%" alt="Standardprofil mit den Schaltflächen Profil hinzufügen und Speichern">
</p>

<details>
<summary>Eigene APN-Profile anlegen, bearbeiten und löschen</summary>

Wähle **Profil hinzufügen**, gib einen Namen und den APN deines Anbieters ein und klicke auf **Speichern**. Danach kannst du das Profil bearbeiten oder löschen. Das Profil **Standard** bleibt immer erhalten.

<p align="center">
  <img src="images/gnome/add-profile-de.png" width="47%" alt="Neues Profil Reise-SIM mit einem Beispiel-APN">
  <img src="images/gnome/edit-profile-de.png" width="47%" alt="Gespeichertes Profil Reise-SIM mit den Optionen Löschen und Speichern">
</p>

</details>

<details>
<summary>Original-Screenshot aus Michael Rucks Projekt</summary>

<p align="center">
  <img src="images/gnome/upstream-toggle.png" width="342" alt="Oranger Mobile-Data-Schalter der ursprünglichen GNOME-Erweiterung">
</p>

Der ursprüngliche Schalter zeigt Netz und Signal direkt in der Kachel. In Version 2.5 öffnet der Pfeil neben „LTE · L850“ weitere Details und die Profilverwaltung.

Unveränderter [Screenshot von Michael Ruck](https://github.com/michaelruck/fibocom-l850-gnome-lte/blob/92399c946a95043f1099edae2fdb6d6d5e16a0fd/docs/screenshot-toggle.png) aus *fibocom-l850-gnome-lte* · [GPL-3.0-or-later](gnome/LICENSE).

</details>

## USB-Recovery und Firmware-Update

Die Wiederherstellung über den **nativen USB-Bootloader** ist für Module gedacht, die über PCIe erkannt werden, aber keine nutzbaren Modemanschlüsse bereitstellen.

**Vor dem Flashen die Kompatibilität prüfen.** Die Skripte setzen die Modulvariante Lenovo 5003 (`8086:7360`, Subsystem `8086:0020`) und die PCIe- und ACPI-Zuordnung des ThinkPad X380 Yoga mit Original-BIOS voraus. Diese Einschränkungen gelten nur für die Firmware-Wiederherstellung und das Firmware-Update.

## Firmware-Downloads

- [L850-USB-Recovery-5003.zip](L850-USB-Recovery-5003.zip) — Firmware 20.86 / 5003.05, Wiederherstellung.
- [L850-USB-Update-27.30-5003.zip](L850-USB-Update-27.30-5003.zip) — Firmware 27.30 / 5003.11, Aktualisierung.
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

Falls Secure Boot das DKMS-Modul blockiert, ein korrekt signiertes Modul beziehungsweise die dokumentierte Prozedur der Distribution verwenden.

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

Die Skripte erwarten den PCIe-Endpunkt `0000:3f:00.0`, den Root-Port `0000:00:1d.3`, den ACPI-Pfad `\_SB_.PCI0.RP12.PXSX` und den Link-Control-Wert `0042`. Die normalen Registerwerte für Klasse und Subsystem sind `0d400001` und `00208086`. Bei abweichender Hardwarezuordnung hier abbrechen.

## 3. Recovery auf 20.86

Die ZIP-Datei im Home-Verzeichnis speichern oder per SCP übertragen. Dabei `user@host` durch den Benutzernamen und den Hostnamen des Zielrechners ersetzen.

```bash
scp L850-USB-Recovery-5003.zip user@host:~/
```

Auf dem Zielrechner die Dateien entpacken und die Voraussetzungen prüfen.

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
2. **Config → Power → Disable Built-in Battery** ausführen. Der Rechner schaltet sich aus.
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
