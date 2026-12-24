# Fibocom L850-GL · GNOME 51 and SPAT 2.5

Control LTE from GNOME Quick Settings or the terminal on Arch Linux. This package works with the [SPAT PCIe driver](https://github.com/SimPilotAdamT/xmm7360-pci-spat/tree/27c1b26) for the Intel XMM7360. It supplies a Shell extension and a local helper. It leaves the driver, firmware and NetworkManager profiles alone.

**Choose this package for a clean installation or an upgrade from 2.4.** A working modem needs no firmware flash.

## APN profiles in 2.5

Open **LTE · L850 → APN and profiles…**. A new installation includes one profile, **Default**. No carriers are preconfigured. You can override its APN, create profiles for different SIMs, rename them and remove ones you no longer need. [Manage profiles](#manage-profiles) explains each action.

## GNOME extension preview · 2.5

These previews reconstruct the layout from the 2.5 interface code using sample data.

<p align="center">
  <img src="../images/gnome/quick-settings-en.png" width="41%" alt="LTE Quick Settings showing Default as the current profile">
  <img src="../images/gnome/preferences-en.png" width="51%" alt="Default APN settings with Add profile and Save">
</p>

<details>
<summary>Add, edit and delete APN profiles</summary>

Choose **Add profile**, enter a name and your carrier’s APN, then select **Save**. You can now edit or delete the profile. **Default** is always available and cannot be deleted.

<p align="center">
  <img src="../images/gnome/add-profile-en.png" width="47%" alt="Creating a Travel SIM profile with a sample APN">
  <img src="../images/gnome/edit-profile-en.png" width="47%" alt="Editing the saved Travel SIM profile with Delete and Save controls">
</p>

</details>

### Original screenshot from Michael Ruck’s project

<p align="center">
  <img src="../images/gnome/upstream-toggle.png" width="342" alt="Orange Mobile Data toggle from the original GNOME extension">
</p>

The original extension puts the operator and signal on the tile. In 2.5, the arrow on the LTE tile opens the signal details and gives you access to the profile settings.

Unmodified [screenshot by Michael Ruck](https://github.com/michaelruck/fibocom-l850-gnome-lte/blob/92399c946a95043f1099edae2fdb6d6d5e16a0fd/docs/screenshot-toggle.png) from *fibocom-l850-gnome-lte* · [GPL-3.0-or-later](LICENSE).

## Before installation

Use your regular GNOME account. You need sudo for installation, a running systemd system with logind, GNOME Shell 51, iproute2, Python, pyroute2, configargparse and Python D-Bus bindings. The installer targets the Arch packages and filesystem layout below. See [SPAT revision 27c1b26](https://github.com/SimPilotAdamT/xmm7360-pci-spat/tree/27c1b26) for the utility interface used here.

~~~bash
gnome-shell --version
pacman -Q xmm7360-pci-spat-dkms-git xmm7360-pci-spat-utils-git
lspci -nnk -d 8086:7360
ls -l /dev/xmm0/rpc /sys/class/net/wwan0/device/driver
~~~

Look for kernel driver in use **xmm7360**, the RPC device and wwan0. If iosm owns the modem, configure SPAT separately before installation. Use one connection manager at a time. Review the scripts before granting sudo. Do not start a connection during installation.

## Install or update

From the directory containing the ZIP, run the commands below. If you cloned the repository, enter the gnome directory instead and run the two install.sh commands there.

~~~bash
unzip L850-Update-2.5.zip
cd L850-Update-2.5
bash install.sh --check && bash install.sh --install
~~~

The installer accepts a clean installation or an unmodified 2.4 installation. For 2.3, [install 2.4 first](packages/README.md#24--language-support-and-direct-installation). An upgrade keeps populated profiles, the refresh interval and the connection record. Empty carrier slots disappear. The former SPAT profile becomes Default. Existing custom names, including the old internal name Eigen, can be changed. Finish any work before signing out. **Sign out of GNOME and sign in again** to load the updated JavaScript. Enable the extension from a local terminal.

~~~bash
gnome-extensions enable l850-spat@x380yoga.local
gnome-extensions prefs l850-spat@x380yoga.local
~~~

## Language

Quick Settings, preferences, installer messages and l850ctl diagnostics default to English. A German message locale such as de_DE.UTF-8, de_AT.UTF-8 or de_CH.UTF-8 enables German automatically. The first nonempty value of LC_ALL, LC_MESSAGES and LANG wins in each process. Other languages and the C locale use English. The app has no separate language switch. A terminal opened over SSH can have a different locale from GNOME. Sign out and back in after changing your desktop language.

The extension UUID is unchanged. Release 2.5 uses GNOME metadata revision 25. The CLI uses the key `Default` in every language.

## Manage profiles

Open the arrow beside **LTE · L850** and choose **APN and profiles…**.

- **Default** initially reads the APN from `/etc/xmm7360`. Set an override and save, or clear the field and save to follow the system setting again. This profile always exists. Its name is fixed. The helper leaves the system file untouched.
- **Add profile** opens a blank form. Enter a name and your carrier’s APN, then choose **Save**. **Cancel** discards the new entry.
- **Edit or switch** by choosing a profile in the list. Change its name or APN if needed. **Save** selects it. A name change alone keeps a matching session available for reuse.
- **Delete** removes a custom profile after confirmation. Deleting the selected profile selects Default. A running connection remains open until you disconnect.
- **Current profile** in Quick Settings shows the saved selection when offline. Online, it shows the profile associated with the verified session record, or **Unknown** if that record cannot be matched. When the saved selection differs, the menu shows it separately. Turn LTE off and on to apply changes. The serving network can differ from the SIM provider when roaming.

Names are unique ignoring case. Use 1–40 characters, starting with a letter or digit. Spaces, dots, underscores, hyphens and parentheses are also allowed after the first character. Default, Standard and SPAT are reserved. You can store up to 64 profiles including Default. An APN starts with a letter or digit and accepts ASCII letters, digits, dots, underscores and hyphens up to 100 characters.

## Connect

Use the tile or the commands below. Replace `internet` with the APN supplied by your carrier. Connecting can incur data or roaming charges.

~~~bash
l850ctl add "Travel SIM" internet 30
l850ctl on
l850ctl status
l850ctl radio
~~~

| Command | Effect |
| --- | --- |
| l850ctl profiles | Show the selection, APNs, refresh interval and whether Default follows the system |
| l850ctl add "Travel SIM" internet 30 | Create and select a new profile |
| l850ctl edit "Travel SIM" "Work SIM" office.net 30 | Rename, update and select an existing profile |
| l850ctl select Default | Select a saved profile without modifying its APN |
| l850ctl delete "Work SIM" | Remove a custom profile immediately, without a CLI prompt |
| l850ctl save "Work SIM" office.net 30 | Create or update and select a profile. Refresh intervals are 0, 15, 30, 60 or 120 seconds. Zero disables automatic polling. |
| l850ctl save Default "" 30 | Restore the system APN for Default |
| l850ctl on | Resume a matching session or start a full connection when the link is down |
| l850ctl off | Bring wwan0 down. This interrupts LTE traffic. The modem can stay registered. |
| l850ctl resume | Try only an existing matching session |
| l850ctl forget | Clear the session record while the link is down. Profiles remain. |
| l850ctl status | Show link, address, route, busy state and last attempt |
| l850ctl radio | Query signal when the interface is up with an IP address |
| l850ctl probe | Explicitly request radio data even if the interface is down |
| l850ctl last | Show the last connection attempt, including full or resume when available |
| l850ctl adopt NAME APN | Legacy migration of a working 2.2 session with that exact profile and APN. Skip this on a normal 2.5 installation. |

## How reconnection works

The full connection path uses SPAT without its D-Bus handoff or its default route and resolver changes. After SPAT confirms the data channel, the helper adds a missing IPv4 default route on wwan0 with metric 1000. An existing Wi-Fi default route at metric 600 takes priority under ordinary routing. Where systemd-resolved is available, the helper can set per-link DNS using the modem's IPv4 DNS servers. Otherwise name resolution depends on the system configuration.

After a successful full connection the helper records the boot ID, PCI path, interface index, IPv4 address, profile, APN and DNS values under /var/lib/l850-spat51. A matching session lets the helper restore the interface and route without opening a second data channel. Off is a link switch. It does not turn off the radio. A SIM swap or lost network session can invalidate service even if the saved values still match. Before a SIM change, turn LTE off and use l850ctl forget. Follow the laptop manufacturer's power instructions for SIM replacement.

## Troubleshooting

If Quick Settings shows No SPAT, check the device paths above. If the helper is unavailable, check the socket and the active local graphical session. Use Wi-Fi or Ethernet for remote administration. Turning off LTE will interrupt SSH over LTE.

~~~bash
systemctl status l850-spat51.socket --no-pager
l850ctl last
ip -4 addr show dev wwan0
ip -4 route show default
bash diagnose.sh
~~~

An IP address and a route alone cannot establish that traffic is flowing. To check the LTE path while Wi-Fi remains connected, optionally run the following command. It sends traffic over LTE to a public IP address. This check does not exercise DNS.

~~~bash
ping -4 -I wwan0 -c 3 -W 3 1.1.1.1
~~~

If the channel stopped working, switch off, run l850ctl forget and switch on once. Repeating full connections on a busy modem can fail. Avoid simultaneous use of lte up and l850ctl. Review diagnostics for personal information before posting them.

## Access and rollback

The installer places the extension in the user's GNOME extensions directory. System files reside in /usr/local/lib/l850-spat51, /usr/local/bin/l850ctl and /etc/systemd/system. A private systemd socket accepts commands from one UID. Each request runs in a separate privileged helper that checks for an active local graphical session. Other processes under that account, including SSH sessions while the desktop is active, can issue the same commands.

To revert an upgrade from 2.4, run the following from the extracted 2.5 directory when no LTE operation is running. Sign out and in afterwards. Version 2.5 reads the previous `profiles.json` until the first profile change, then uses its own `profiles-25.json` under `/var/lib/l850-spat51`. Rolling back restores the 2.4 code and uses the original profiles. Changes saved in 2.5 remain separate and are available again on reinstall.

~~~bash
bash install.sh --rollback
~~~

A fresh install has no 2.4 backup. To disable the extension and service on a fresh install, first disconnect locally if the link is up. These commands leave the installed files and saved profiles in place.

~~~bash
gnome-extensions disable l850-spat@x380yoga.local
sudo systemctl disable --now l850-spat51.socket
~~~

## Credits and license

GPL-3.0-or-later. See [LICENSE](LICENSE). The radio decoder adapts [Michael Ruck's status utility](https://github.com/michaelruck/fibocom-l850-gnome-lte/blob/main/bin/fibocom-l850-status). The [SPAT driver and utilities](https://github.com/SimPilotAdamT/xmm7360-pci-spat/tree/27c1b26) are separate dependencies.
