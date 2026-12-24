# L850 2.5 for GNOME Shell 51

[Download L850-Update-2.5.zip](L850-Update-2.5.zip?raw=1) · [SHA256SUMS](SHA256SUMS?raw=1) · [Installation and commands](../README.md) · [Source code](../)

This ZIP is a complete installer for the desktop integration on Arch Linux. GNOME Shell 51 support is built in. No separate GNOME patch is required.

| Component | Purpose |
| --- | --- |
| GNOME Shell extension | LTE tile, signal details and APN profile editor |
| `l850ctl` | Control LTE and manage profiles from the terminal |
| Python helper and systemd units | Process requests from the installing user through a local socket |

Install the [SPAT PCIe driver and utilities](https://github.com/SimPilotAdamT/xmm7360-pci-spat/tree/27c1b26) separately. The installer checks for a working SPAT setup and leaves modem firmware untouched.

## Verify and install

Save the ZIP and `SHA256SUMS` in the same directory. Check the [requirements](../README.md#before-installation) first. Run the following as your regular desktop user from that directory.

~~~bash
sha256sum -c SHA256SUMS &&
unzip L850-Update-2.5.zip &&
cd L850-Update-2.5 &&
bash install.sh --check &&
bash install.sh --install
~~~

After installation, sign out of GNOME and sign in again. Enable the extension and open its preferences.

~~~bash
gnome-extensions enable l850-spat@x380yoga.local
gnome-extensions prefs l850-spat@x380yoga.local
~~~

## Firmware packages

The two firmware archives are separate from the GNOME installer. Keep them in separate directories. Read the [hardware requirements, power precautions and full commands](../../README.md#1-prerequisites-and-risks) first. Both require the tested Lenovo 5003 module with PCI subsystem 8086:0020 and the documented original Lenovo BIOS setup.

| Package | Use | Instructions |
| --- | --- | --- |
| [L850-USB-Recovery-5003.zip](../../L850-USB-Recovery-5003.zip) | Restore signed 20.86 on the supported device | [Recover and cold-start](../../README.md#3-recover-with-2086) |
| [L850-USB-Update-27.30-5003.zip](../../L850-USB-Update-27.30-5003.zip) | Update the recovered modem to 27.30 | [Upgrade and verify](../../README.md#6-upgrade-to-2730-in-a-separate-directory) |

The firmware tools and vendor images have separate terms. The GNOME code license applies to the GNOME component.
