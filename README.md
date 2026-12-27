# Fibocom L850-GL Linux Driver & Tools

<p align="center">
  <img src="images/l850-gl-front.jpg" alt="Fibocom L850-GL front" width="300">
  <img src="images/l850-gl-rear.jpg" alt="Fibocom L850-GL rear" width="300">
</p>

*Front (left) and rear (right) — manufacturer sample, © Fibocom Wireless Inc. [Source: L850-GL datasheet, p. 1](https://www.fibocom.com/uploadfiles/2020/09/20200921203633746.pdf).*

[Deutsch](README.de.md) · [Linux setup](docs/iosm.md) · [Recovery and update](docs/firmware.md) · [Technical notes](TECHNICAL.md)

Use the Fibocom L850-GL (Intel XMM7360) over PCIe with Linux’s built-in **IOSM** driver, ModemManager, NetworkManager and GNOME Settings. The repository provides diagnostics, setup instructions and two optional Lenovo firmware kits. The kernel supplies the driver.

## Start here

```bash
lspci -nnk -d 8086:7360
ls -l /dev/wwan*
mmcli -L
nmcli radio
nmcli device status
```

| What you see | Next step |
| --- | --- |
| `iosm`, XMMRPC and a GSM device marked `disconnected` | Ready for [manual connection](docs/iosm.md#3-keep-lte-ready-and-connect-manually). |
| WWAN ports exist but no modem appears | Check [ModemManager support and services](docs/iosm.md#1-check-support). |
| ModemManager reports `FCC locked` | Check the [packaged helper](docs/iosm.md#2-boot-and-fcc-handling). |
| Class `0000`, missing ports or a missing adapter after reboot | [Cold-start and check the PCI device](docs/iosm.md#troubleshooting) before considering firmware. |

## GNOME and ModemManager

<p align="center">
  <img src="images/mobile-network.png" width="48%" alt="Illustrative GNOME Mobile Network settings showing roaming, network selection, APNs and modem details">
  <img src="images/iosm-status.png" width="48%" alt="Example diagnostic output with IOSM, Intel plugin, roaming registration and an interface-bound HTTPS test">
</p>

*Illustrations based on the [GNOME Mobile Network panel](https://github.com/GNOME/gnome-control-center/blob/main/panels/wwan/cc-wwan-device-page.blp) and anonymized example output. The example uses roaming. Leave it off unless your plan allows it.*

Open **Settings → Mobile Network → Access Point Names** and select your provider’s APN. Keep WWAN enabled and turn off automatic connection for each GSM profile if you prefer to connect manually. Open **Modem Details** for hardware information.

Run the [diagnostic tool](tools/L850-Native.py) from a checkout. `status` reads local state. Run `verify` only after connecting. It sends a small HTTPS request over mobile data even when Wi-Fi is active.

```bash
python3 -I tools/L850-Native.py status
python3 -I tools/L850-Native.py verify
```

[Complete Arch Linux and Ubuntu instructions, file locations, commands and resume checks](docs/iosm.md)

## Optional firmware tools

> [!WARNING]
> **Only for the Lenovo 5003 module in a ThinkPad X380 Yoga with the original Lenovo BIOS and the verified PCIe and ACPI layout.** Flashing can permanently disable the modem. Routine IOSM setup does not require either archive.

| Download | Intended use | Source |
| --- | --- | --- |
| [L850-USB-Recovery-5003.zip](https://github.com/explit28/Fibocom-L850-GL-Linux-Driver-Tools/raw/main/L850-USB-Recovery-5003.zip) | Emergency recovery · 20.86 / 5003.05 | [Python wrapper](recover-20.86.py) |
| [L850-USB-Update-27.30-5003.zip](https://github.com/explit28/Fibocom-L850-GL-Linux-Driver-Tools/raw/main/L850-USB-Update-27.30-5003.zip) | Optional firmware update · 27.30 / 5003.11 | [Python wrapper](recover-27.30.py) |

Read the [hardware checks, flashing procedure and cold-start instructions](docs/firmware.md) before use. Verify [SHA256SUMS](SHA256SUMS). See [technical notes](TECHNICAL.md) for historical logs, package origins and limitations.
