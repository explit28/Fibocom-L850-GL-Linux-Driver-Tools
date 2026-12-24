# Package guide and development history

Start with [2.5](L850-Update-2.5.zip?raw=1) for a new GNOME 51 installation or a working 2.4 system. See the [installation and command reference](../README.md). The older packages below are preserved in their original form, including their German text. This English guide explains how to use each one.

## Choose a package

| Package | Starting point | Main change |
| --- | --- | --- |
| [L850-GNOME51.zip](L850-GNOME51.zip?raw=1) | Original GNOME installation with SPAT | Quick Settings and privileged LTE commands |
| [L850-GNOME51-v2.zip](L850-GNOME51-v2.zip?raw=1) | 1.0 | Per-user socket, APN slots, signal and preferences |
| [L850-Diagnose.py](L850-Diagnose.py?raw=1) | 2.0 | 2.1 diagnostic patch with probe and last |
| [L850-Update-2.2.zip](L850-Update-2.2.zip?raw=1) | 2.1 | Confirmed data channel, IPv4 route and link DNS |
| [L850-Update-2.3.zip](L850-Update-2.3.zip?raw=1) | 2.2 | Reuse a working LTE session |
| [L850-Update-2.4.zip](L850-Update-2.4.zip?raw=1) | Clean installation or 2.3 | English by default, German from the session locale, full installer |
| [L850-Update-2.5.zip](L850-Update-2.5.zip?raw=1) | Clean installation or 2.4 | One default profile, editable APNs, profile selection and deletion |

All GNOME packages depend on a working [SPAT driver](https://github.com/SimPilotAdamT/xmm7360-pci-spat/tree/27c1b26) and its Arch utilities. The original source for each stage is inside the corresponding archive or patch. The [current source](../) can be browsed directly.

If you cloned the repository, verify these files from gnome/packages with the following command.

~~~bash
sha256sum -c SHA256SUMS
~~~

For downloaded files, keep the archive and checksum file together and check only the package you downloaded.

~~~bash
grep '  L850-Update-2.5.zip$' SHA256SUMS | sha256sum -c -
~~~

## Historical installation sequence

Use this sequence only to reproduce older builds or bring an existing installation forward. Enter at the first package after your installed version. Run each block from the directory containing the downloaded files. Stop if a step fails or identifies a different installed version. Use the same desktop account throughout. Allow pending LTE operations to finish first.

### 1.0 · GNOME Quick Settings

The first version uses the packaged LTE command through pkexec. Authentication prompts when switching LTE are expected. The installer targets a fresh extension directory. Sign out and back in after installing.

~~~bash
unzip L850-GNOME51.zip
(cd L850-GNOME51 && bash install.sh --check && bash install.sh --install)
~~~

~~~bash
gnome-extensions enable l850-spat@x380yoga.local
~~~

### 2.0 · Profiles and local service

Requires the original 1.0 extension. The installer saves version 1 and sets up a systemd socket for the installing account. This allows switching without a password prompt for each action. Sign out and back in again before opening preferences. Run status once to initialize the service state directory.

~~~bash
unzip L850-GNOME51-v2.zip
(cd L850-GNOME51-v2 && bash install.sh --check && bash install.sh --install)
~~~

~~~bash
gnome-extensions enable l850-spat@x380yoga.local
gnome-extensions prefs l850-spat@x380yoga.local
l850ctl status
~~~

The SPAT slot reads /etc/xmm7360. Other slots store independent APNs. The signal display identifies a serving network, which can differ from the SIM provider when roaming.

### 2.1 · Connection diagnostics

This single Python file patches the original 2.0 backend. It verifies the previous file and backs it up. It adds progress and error reporting without initiating a connection. The probe command requests radio information.

~~~bash
sudo /usr/bin/python3 -I L850-Diagnose.py
l850ctl status
l850ctl probe
l850ctl last
~~~

### 2.2 · Data channel and routing

Requires the diagnostic patch. The original SPAT D-Bus handoff could fail when NetworkManager had no wwan0 device path. This version skips the handoff for its own connection command, checks the modem response, and adds a missing IPv4 default route with metric 1000. The backend is available on the next request. Sign out and in to refresh the GNOME label.

~~~bash
unzip L850-Update-2.2.zip
(cd L850-Update-2.2 && bash install.sh --check && bash install.sh --install)
~~~

### 2.3 · Session reuse

Requires 2.2. After a successful connection the modem could retain its data channel when the interface went down. Reopening the channel could fail even when the interface still had an address. This version can bring the same link back up without repeating the full setup.

~~~bash
unzip L850-Update-2.3.zip
(cd L850-Update-2.3 && bash install.sh --install)
~~~

Only if your active 2.2 connection used the MEO slot and the internet APN on this boot, you can import that working session with the following command. Otherwise skip it. The next successful full connection will be recorded automatically.

~~~bash
l850ctl adopt MEO internet
~~~

### 2.4 · Language support and direct installation

The same archive handles new installations and upgrades from 2.3. It keeps existing profile keys, the socket owner and the 2.3 session record during an upgrade. It selects German only for German message locales and falls back to English elsewhere.

~~~bash
unzip L850-Update-2.4.zip
(cd L850-Update-2.4 && bash install.sh --check && bash install.sh --install)
~~~

Sign out and back in to load GNOME code.

### 2.5 · Manage APN profiles

Install from scratch or over 2.4. Populated 2.4 profiles are imported as editable entries. The old profile file is retained for rollback. Select **APN and profiles…** in the LTE menu to add, edit or delete custom profiles. The current connection stays up when you change the saved selection.

~~~bash
unzip L850-Update-2.5.zip
(cd L850-Update-2.5 && bash install.sh --check && bash install.sh --install)
~~~

Sign out and back in to load GNOME code. See [2.5 operation, permissions and rollback](../README.md).

### Roll back one stage

Use only the command corresponding to the installed upgrade, from the original extraction directory's parent. Backups must still exist. Save your work and disconnect LTE locally before reverting. Version 2.0 rollback disables the socket and removes its service files. Reload the GNOME session after changes to the extension.

| Installed upgrade | Command |
| --- | --- |
| 2.5 over 2.4 | `bash L850-Update-2.5/install.sh --rollback` |
| 2.4 over 2.3 | `bash L850-Update-2.4/install.sh --rollback` |
| 2.3 over 2.2 | `bash L850-Update-2.3/install.sh --rollback` |
| 2.2 over 2.1 | `bash L850-Update-2.2/install.sh --rollback` |
| 2.1 over 2.0 | `sudo /usr/bin/python3 -I L850-Diagnose.py --rollback` |
| 2.0 over 1.0 | `bash L850-GNOME51-v2/install.sh --rollback` |

## Firmware packages

The two firmware archives are independent of this sequence. Keep them in separate directories. Read the [hardware requirements, power precautions and full commands](../../README.md#1-prerequisites-and-risks) first. Both require the tested Lenovo 5003 module with PCI subsystem 8086:0020 and the documented original Lenovo BIOS setup.

| Package | Use | Instructions |
| --- | --- | --- |
| [L850-USB-Recovery-5003.zip](../../L850-USB-Recovery-5003.zip) | Restore signed 20.86 on the supported device | [Recover and cold-start](../../README.md#3-recover-with-2086) |
| [L850-USB-Update-27.30-5003.zip](../../L850-USB-Update-27.30-5003.zip) | Update the recovered modem to 27.30 | [Upgrade and verify](../../README.md#6-upgrade-to-2730-in-a-separate-directory) |

The firmware tools and vendor images have separate terms. The GNOME code license applies to the GNOME component.
