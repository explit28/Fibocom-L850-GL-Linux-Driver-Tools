# Fibocom L850-GL Linux Driver & Tools

<p align="center">
  <img src="images/l850-gl-front.jpg" alt="Fibocom L850-GL front" width="300">
  <img src="images/l850-gl-rear.jpg" alt="Fibocom L850-GL rear" width="300">
</p>

*Front (left) and rear (right) — manufacturer sample, © Fibocom Wireless Inc. [Source: L850-GL datasheet, p. 1](https://www.fibocom.com/uploadfiles/2020/09/20200921203633746.pdf).*

[Deutsche Anleitung](README.de.md) · [Technical notes](TECHNICAL.md)

## GNOME 51 and LTE on Arch Linux

**[Download L850 2.4](gnome/packages/L850-Update-2.4.zip?raw=1)** · [Install and use](gnome/README.md) · [All packages and upgrade history](gnome/packages/README.md) · [Source code](gnome/) · [Checksums](gnome/packages/SHA256SUMS)

Use the GNOME extension to switch LTE, choose an APN, read the signal and resume a data session. If your modem already works, start here and skip the firmware steps. The extension requires the separate [XMM7360 SPAT PCIe driver and utilities](https://github.com/SimPilotAdamT/xmm7360-pci-spat/tree/27c1b26). It provides its own tile in Quick Settings.

The 16 GB ThinkPad X380 Yoga running coreboot, Arch Linux and GNOME 51.2 carried LTE traffic on a roaming MEO SIM. Version 2.3 was confirmed working. Version 2.4 keeps that connection logic and adds a full installer and English and German messages. It defaults to English unless the active message locale is German.

### GNOME extension preview · 2.4

These illustrations use the 2.4 interface code with sample data. The layout is a reconstruction. Open the arrow beside **LTE · L850** to see the signal and serving network or choose **APN and profiles…**.

<p align="center">
  <img src="images/gnome/quick-settings-en.png" width="41%" alt="LTE menu showing the MEO profile, signal strength and Telekom.de as the serving network">
  <img src="images/gnome/preferences-en.png" width="51%" alt="Profile preferences showing the MEO slot, internet APN and a 30-second signal refresh interval">
</p>

<details>
<summary>Original screenshot from Michael Ruck’s project</summary>

<p align="center">
  <img src="images/gnome/upstream-toggle.png" width="342" alt="Orange Mobile Data toggle from the original GNOME extension">
</p>

The original extension puts the operator and signal on the tile. Version 2.4 moves the details into the menu and adds a profile picker.

Unmodified [screenshot by Michael Ruck](https://github.com/michaelruck/fibocom-l850-gnome-lte/blob/92399c946a95043f1099edae2fdb6d6d5e16a0fd/docs/screenshot-toggle.png) from *fibocom-l850-gnome-lte* · [GPL-3.0-or-later](gnome/LICENSE).

</details>

## USB recovery and firmware update

A documented, hardware-tested recovery for a Fibocom L850-GL (Intel XMM7360) that enumerates on PCIe but exposes no usable modem interfaces. The recovery uses the modem's **native USB bootloader** rather than Windows' PCIe USB device emulation.

**Tested on 24 December 2026:** ThinkPad X380 Yoga (8 GB / i7-8550U), original Lenovo BIOS, Ubuntu, kernel 6.8.0-149-generic; PCI ID 8086:7360, subsystem 8086:0020 (Lenovo 5003 firmware). The PCIe endpoint was 0000:3f:00.0, root port 0000:00:1d.3, ACPI device `\_SB_.PCI0.RP12.PXSX`.

Both recovery to 20.86 and upgrade to 27.30 completed successfully. After a full power interruption, the modem was detected through Linux IOSM and ModemManager, reporting firmware revision **18500.5001.07.05.27.30**. The separate 16 GB X380 Yoga subsequently passed LTE data tests with SPAT under Arch Linux. The firmware procedure below was performed on the 8 GB machine with the original BIOS.

## Firmware downloads

| Package | Purpose | Result on test device |
| --- | --- | --- |
| [L850-USB-Recovery-5003.zip](L850-USB-Recovery-5003.zip) | Restore signed 2019 firmware 18500.5001.00.01.20.86 / 5003.05 | Successful |
| [L850-USB-Update-27.30-5003.zip](L850-USB-Update-27.30-5003.zip) | Upgrade to signed 2022 firmware 18500.5001.00.05.27.30 / 5003.11 | Successful after full power interruption |

The ZIPs contain Lenovo firmware, the original Intel/Fibocom `FlsTool` and `MiniDownloadTool`, our Python wrapper and a README. The independently written wrapper sources are available as [recover-20.86.py](recover-20.86.py) and [recover-27.30.py](recover-27.30.py). Run the copy named `recover.py` **inside the appropriate extracted ZIP**, alongside its binaries and firmware.

[SHA256 checksums](SHA256SUMS) · [Firmware sources and limitations](TECHNICAL.md)

## 1. Prerequisites and risks

- These packages are specifically for the tested Lenovo **8086:0020 / 5003** module on the X380 Yoga with the original Lenovo BIOS. Do not use them with HP 5001, other Lenovo 5005/5021/5029 or unknown variants.
- Firmware flashing can render a modem unusable. Connect the power adapter and install a charged battery (at least 25%). Do not suspend, unplug power, reboot or interrupt a running flash. The wrapper explicitly asks for confirmation.
- Use the local console, or SSH over Ethernet/Wi-Fi (not the modem being updated). Use a persistent terminal session if the SSH connection is unstable.
- The script checks IDs, ACPI path, root port, link-control value, firmware/tool hashes and power state before flashing. It aborts rather than guessing if they differ.
- The original download utility writes modem firmware; it does not flash the laptop BIOS. The separate carrier/NVM customization file is **not** written by this procedure. The recovery method does not bypass signed firmware checks.

Install dependencies on Ubuntu:

```bash
sudo apt update
sudo apt install python3 pciutils usbutils unzip libusb-1.0-0 \
    linux-headers-$(uname -r) acpi-call-dkms modemmanager
sudo modprobe acpi_call
ls -l /proc/acpi/call
```

If Secure Boot prevents loading the DKMS module, use a properly signed/enrolled module or follow your distribution's documented procedure. The test system had Secure Boot disabled.

## 2. Diagnose the modem

```bash
lspci -nnk -d 8086:7360
lspci -t
sudo dmesg | grep -Ei 'iosm|xmm7360|wwan|feedb007'
lsusb
rfkill list
ls -l /dev/wwan* 2>/dev/null
mmcli -L
```

For this test device, verify the expected PCIe root port and ACPI path:

```bash
cat /sys/bus/pci/devices/0000:3f:00.0/firmware_node/path
sudo setpci -s 00:1d.3 CAP_EXP+10.w
sudo setpci -s 3f:00.0 08.l 2c.l
```

Expected normal class/subsystem dwords: `0d400001` / `00208086`; tested root-port Link Control: `0042`. The PCI addresses may differ on other machines. Do not substitute guessed addresses into register-write or ACPI-reset commands.

## 3. Recover with 20.86

Download the first ZIP above to your home directory (if using another computer, copy over SSH, e.g. `scp L850-USB-Recovery-5003.zip user@Yoga:~/`).

```bash
cd ~
mkdir -p L850-Recovery
unzip L850-USB-Recovery-5003.zip -d L850-Recovery
cd L850-Recovery
chmod +x MiniDownloadTool FlsTool
sudo python3 recover.py --check
```

Proceed **only if the check reports OK**:

```bash
sudo systemctl stop ModemManager
sudo python3 recover.py --flash
```

Type `FLASH` when prompted. Wait until the downloader has fully exited. A successful attempt prints `Upgrade Success` and the wrapper prints `Downloader exit=0; Erfolgsmeldung=True`. Read the full `flash-*.log` before doing anything else.

The recovery wrapper automatically converts the firmware to FLS3, unloads IOSM, starts the USB downloader **before** the reset, waits for its readiness message, sets the PCIe Link Disable bit and invokes the tested ACPI reset once. The downloader catches USB device **8087:07f5**, performs the PSI/EBL handshake, and flashes the signed image.

## 4. Restore the PCIe link and cold-start

Only after a completed successful flash:

```bash
sudo setpci -s 00:1d.3 CAP_EXP+10.w=0000:0010
sudo poweroff
```

Start the machine again. **If the modem is missing, unclassified, or has unassigned BARs, completely remove power from the modem** (a normal reboot or unplugging the charger alone may not be enough with an internal battery connected).

On the original Lenovo BIOS of the X380 Yoga, the following resolved the post-update initialisation issue:

1. Boot to BIOS setup (F1).
2. Disconnect the AC adapter.
3. Choose **Config → Power → Disable Built-in Battery** and confirm. The laptop powers off.
4. Wait about 30 seconds; reconnect AC power and turn the laptop on.

Do this only after the flash has completed, never while it is writing. Restore the battery/AC power before any next flash.

## 5. Verify the first recovery

```bash
sudo systemctl start ModemManager
lspci -nnk -d 8086:7360
sudo dmesg | grep -Ei 'iosm|xmm7360|wwan|feedb007'
ls -l /dev/wwan* 2>/dev/null
mmcli -L
mmcli -m 0 | grep -i firmware
```

On the test machine, IOSM attached `wwan0xmmrpc0`, `wwan0at0` and `wwan0at1`; ModemManager detected the Fibocom L850. No native modem USB interfaces are expected in normal PCIe operation.

## 6. Upgrade to 27.30 in a separate directory

Retain the known-good recovery ZIP. Copy the second ZIP into your home directory.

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

Type `FLASH`. Wait for `Upgrade Success` and exit 0. Repeat step 4, including a complete power interruption if needed, and step 5.

The test modem reported:

```text
firmware revision: 18500.5001.07.05.27.30
```

The version returned by the modem has a different component (`07`) from the firmware filename (`00`); the final version components match 27.30.

## 7. ModemManager checks

```bash
sudo systemctl start ModemManager
mmcli -L
mmcli -m 0
sudo mmcli -m 0 --enable
nmcli device status
```

Use the modem index printed by `mmcli -L` if it is not 0. SIM, carrier registration, APN and data connection must be verified separately.

## Troubleshooting

- Flash tool times out: check the flash log and USB enumeration; do not loop resets.
- `rev ff`, D3cold → D0 failed, MSI failure: the PCIe endpoint is inaccessible after flash; cold-start after completion.
- Class `000000`, subsystem dword `00000000`, BAR 0 not claimed: do a **complete power interruption** using the BIOS battery-disable procedure. This exact condition occurred after 27.30 and resolved after removing power. Don't manually assign BARs or keep reflashing.
- If the checks fail because the subsystem or ACPI path is missing, do not disable the safeguards; diagnose why the firmware has not initialised.
- Do not install the 5029 firmware supplied with the source Linux tool on the 5003 device.

See [TECHNICAL.md](TECHNICAL.md) for the observed failure modes, short success logs, and package provenance.
