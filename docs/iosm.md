# Native LTE with the Fibocom L850-GL

[Home](../README.md) · [Diagnostics](../tools/L850-Native.py) · [Troubleshooting](#troubleshooting)

Linux binds `iosm` to the PCIe modem. The kernel WWAN subsystem exposes control ports. ModemManager's Intel plugin handles the modem and NetworkManager manages profiles, routing and DNS. GNOME Settings presents those controls. Normal use requires neither a USB mode change nor a firmware write.

## 1. Check support

```bash
uname -r
lspci -nnk -d 8086:7360
modinfo -n iosm
modinfo -F depends iosm
lsmod | grep -E '^(iosm|wwan)[[:space:]]'
modprobe -c | grep -E '^blacklist[[:space:]]+iosm([[:space:]]|$)'
rfkill list
```

Look for `Kernel driver in use: iosm`. A mention under `Kernel modules` alone lists candidates. A blank blacklist check is expected. If a rule is active, find the file with `grep -nH iosm /etc/modprobe.d/*.conf /run/modprobe.d/*.conf /usr/lib/modprobe.d/*.conf 2>/dev/null`. Back up the relevant file and remove only the conflicting local rule. Check ownership before changing packaged files. On Arch run `sudo mkinitcpio -P` if the old configuration was embedded in the boot image.

The successful LTE session used an Arch development build of ModemManager (`1.25.95.r186.g2c0ecd73-1`), the Intel plugin, an XMMRPC port and firmware `18500.5001.07.05.27.30`. Detection on an older Ubuntu build alone did not establish data support. Check the installed package's XMM7360 support and keep `libmm-glib` and plugins from the same build. Package availability varies by distribution.

### Arch Linux

```bash
sudo pacman -S --needed networkmanager modemmanager mobile-broadband-provider-info \
    pciutils kmod util-linux iproute2 python curl
pacman -Q modemmanager libmm-glib
command -v xxd || sudo pacman -S --needed tinyxxd
```

### Ubuntu

```bash
sudo apt update
sudo apt install network-manager modemmanager mobile-broadband-provider-info \
    pciutils kmod rfkill iproute2 python3 curl xxd
```

### Start services

On a GNOME desktop using NetworkManager, work locally or over an independent connection. Check saved mobile profiles first if NetworkManager is already running. Existing automatic profiles can connect and incur roaming charges when radio service returns. Avoid switching network managers over SSH.

```bash
sudo modprobe iosm
sudo systemctl enable --now ModemManager.service NetworkManager.service
ModemManager --version
nmcli --version
ls -l /dev/wwan*
mmcli -L
nmcli radio
nmcli device status
```

Allow time for probing. Use the actual modem number from `mmcli -L` in place of `0` throughout. A working system may show `wwan0at1` as the primary control port, `wwan0xmmrpc0` for RPC and `wwan0` for IP traffic. An unused `wwan0at0` can also appear. Indexes can change across boots.

## 2. Boot and FCC handling

PCI module autoload usually suffices. For a system where service startup races module loading, first inspect existing settings.

```bash
systemctl cat ModemManager.service
systemctl show ModemManager.service -p ExecStartPre
systemctl is-enabled ModemManager.service NetworkManager.service
```

Optional manual configuration, using `sudo systemctl edit ModemManager.service` to add these lines in a drop-in **once**:

```ini
[Service]
ExecStartPre=/usr/bin/modprobe iosm
```

This loads the driver before the service starts. It does not wait for the SIM, run an unlock program or establish a data session. A missing module will block ModemManager startup. Use this only on a dedicated system with a confirmed working module.

If ModemManager explicitly reports **FCC locked**, check vendor instructions and local authorization first. A vendor-provided helper may already be configured. Use only a matching helper for approved hardware. Inspect before enabling it.

```bash
command -v xxd
helper=/usr/share/ModemManager/fcc-unlock.available.d/8086:7360
sudo ls -l "$helper"
sudo ls -l /etc/ModemManager/fcc-unlock.d/ /usr/lib/ModemManager/fcc-unlock.d/
```

If the packaged script is present, permitted and no equivalent hook is active, enable that one script. Restarting ModemManager interrupts active mobile sessions.

```bash
sudo test -x "$helper" &&
sudo install -d -m 0755 /etc/ModemManager/fcc-unlock.d &&
sudo ln -s "$helper" /etc/ModemManager/fcc-unlock.d/8086:7360 &&
sudo systemctl restart ModemManager
```

An existing link makes `ln` stop. Inspect it instead of overwriting it. ModemManager invokes the helper when needed during enablement. Avoid a second startup or resume script accessing the same RPC port. For rollback, remove only the link you created and restart ModemManager when disconnected. Never delete the packaged source. Missing ports, a SIM PIN and a hard radio block are separate problems.

## 3. Keep LTE ready and connect manually

```bash
nmcli -f NAME,UUID,TYPE,AUTOCONNECT connection show
```

For each GSM profile that should stay manual, use its actual UUID with `sudo nmcli connection modify uuid UUID-HERE connection.autoconnect no`. Leave Wi-Fi profiles alone. Then enable WWAN and check the modem:

```bash
sudo nmcli radio wwan on
mmcli -L
sudo mmcli -m 0 --enable
mmcli -m 0 -K | grep -E 'modem\.(generic\.(plugin|primary-port|state|revision)|3gpp\.registration-state)[[:space:]]*:'
nmcli device status
```

If the modem is already enabled, skip `--enable`. **Enabled + disconnected** is the desired standby state. **Unavailable** needs investigation.

In **Settings → Mobile Network**, enable the radio. Under **Access Point Names** select or add your carrier's APN. Enable **Mobile Data** to connect. Allow **Data Roaming** only if required and covered by your plan. Check autoconnect again after adding a profile in GNOME. The serving network can differ from the SIM provider while roaming.

Alternatively create one profile in the terminal. Replace `internet` with your carrier's APN. Skip creation if a suitable profile exists.

```bash
sudo nmcli connection add type gsm ifname '*' con-name 'Mobile LTE' \
    gsm.apn internet gsm.home-only yes connection.autoconnect no
nmcli -f connection.id,connection.autoconnect,gsm.apn,gsm.home-only connection show 'Mobile LTE'
```

```bash
# Optional, only when roaming is intended
sudo nmcli connection modify 'Mobile LTE' gsm.home-only no
```

```bash
sudo nmcli --wait 120 connection up 'Mobile LTE'
nmcli device status
ip -4 route show default
```

To disconnect without deleting the profile, use `sudo nmcli connection down 'Mobile LTE'`. To restrict it to the home network again, set `gsm.home-only yes`.

## Verify data

Run from the repository root. The status command reads the current state without changing the radio, profiles or routes. It filters out equipment and SIM identifiers. The optional verification uses mobile data, even when Wi-Fi is preferred.

```bash
python3 -I tools/L850-Native.py status
python3 -I tools/L850-Native.py verify
```

The verifier requires one connected IOSM modem and one associated IPv4 data interface. It binds HTTPS to that interface and discards the public IP. It does not test DNS. The equivalent checks below assume `wwan0`. Substitute the current interface. If systemd-resolved is active, the last command checks DNS on that link.

```bash
ip -4 route show default dev wwan0
curl -q -4 --noproxy '*' --interface 'if!wwan0' --max-time 15 \
    -fsS -o /dev/null -w 'HTTP %{http_code}\n' https://1.1.1.1/cdn-cgi/trace
resolvectl query -i wwan0 example.org
```

Wi-Fi can remain preferred when its default route has a lower metric. Avoid manually replacing routes managed by NetworkManager.

## Files and interfaces

| Path | Purpose |
| --- | --- |
| `/usr/lib/modules/$(uname -r)/kernel/drivers/net/wwan/iosm/` | Distribution module location on Arch. Use `modinfo -n iosm` for the installed path. |
| `/etc/modprobe.d/*.conf`, `/etc/modules-load.d/*.conf` | Local module rules and explicit boot loads. Review both when diagnosing startup. |
| `/sys/bus/pci/devices/<PCI-address>/` | `class`, `subsystem_vendor`, `subsystem_device` and `driver` show hardware enumeration and binding. |
| `/sys/class/wwan/`, `/dev/wwan*`, `/sys/class/net/wwan*` | Control port topology, device nodes and data links. |
| `/sys/class/rfkill/rfkill*/` | Radio type and hardware/software block flags. |
| `/etc/systemd/system/ModemManager.service.d/*.conf` | Optional service overrides. Inspect the merged unit with `systemctl cat`. |
| `/usr/share/ModemManager/fcc-unlock.available.d/8086:7360` | Packaged helper, when supplied. |
| `/etc/ModemManager/fcc-unlock.d/8086:7360` | Optional administrator-enabled link. |
| `/etc/NetworkManager/system-connections/` | System profiles may contain secrets. Use `nmcli` to edit them. |
| `/var/lib/NetworkManager/NetworkManager.state` | Saved radio preference. Use `nmcli radio` to change radio state. |

## Troubleshooting

| Symptom | First check |
| --- | --- |
| No PCI device | Check firmware settings, hardware and the WWAN slot. NetworkManager cannot create a missing PCI function. |
| PCI class `0000`, subsystem zeros, `rev ff`, BAR or D3cold errors | Save work, shut down fully and disconnect external power and docks. Cold-start before changing drivers or firmware. An internal battery can keep the card powered. |
| Driver bound but no XMMRPC port | Check PCI identity and kernel logs first. A bound driver alone does not establish a working modem. |
| Ports exist but `mmcli -L` stays empty | Inspect ModemManager probing, Intel plugin support and package consistency. Check udev rules for ignored ports. |
| GNOME shows no adapter | Compare `mmcli -L`, `nmcli radio`, `nmcli device status` and `rfkill list`. A hard block needs platform or hardware attention. A saved WWAN preference alone cannot clear it. |
| SIM missing or locked | Shut down before reseating the SIM. Use GNOME to enter the correct PIN. Avoid repeated guesses. |
| Modem enabled but no registration | Check coverage and roaming rights. An optional `sudo mmcli -m 0 --3gpp-scan --timeout=180` while disconnected lists visible networks. Visibility does not guarantee registration. |
| Failure after suspend or hibernation | Recheck ports, modem number and radio state. If ports are healthy and mobile data is disconnected, restart ModemManager once and allow it to probe again. |

```bash
sudo journalctl -b -k --no-pager | grep -Ei 'iosm|7360|wwan|D3cold|BAR 0'
sudo journalctl -b -u ModemManager -u NetworkManager --no-pager -n 100
# Read only, using the PCI address from lspci
sudo setpci -s 05:00.0 08.l 2c.l
```

On the observed Lenovo module, healthy reads were `0d400001` and `00208086`. A failed warm boot returned `00000001` and `00000000`. A cold start restored operation. Suspend and hibernation also worked on the tested setup. Results can vary with platform firmware. On ThinkPads, compare `/sys/devices/platform/thinkpad_acpi/hotkey_radio_sw` with rfkill. A false hard block can result from an incorrect ACPI `WLSW` implementation on a board without a physical radio switch.

Redact IMEI, IMSI, ICCID, phone numbers, profile identifiers, IP addresses and credentials before sharing logs.

## References

[Linux IOSM](https://docs.kernel.org/networking/device_drivers/wwan/iosm.html) · [ModemManager FCC procedure](https://modemmanager.org/docs/modemmanager/fcc-unlock/) · [NetworkManager GSM settings](https://networkmanager.pages.freedesktop.org/NetworkManager/NetworkManager/settings-gsm.html) · [GNOME mobile broadband](https://help.gnome.org/gnome-help/net-mobile.html) · [ArchWiki XMM7360](https://wiki.archlinux.org/title/Intel_XMM_7360) · [mmcli](https://man.archlinux.org/man/mmcli.1.en) · [nmcli](https://man.archlinux.org/man/nmcli.1.en)
