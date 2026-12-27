# L850-GL firmware recovery and update

[Home](../README.md) · [Check IOSM first](iosm.md) · [Image provenance and historical logs](../TECHNICAL.md)

> [!WARNING]
> Flashing can permanently disable the modem. Both kits write the modem's signed firmware. They leave the computer BIOS and separate carrier customization file alone. A missing GNOME panel, an FCC message, an unregistered SIM or a temporary PCI class of `0000` is insufficient reason to flash. Start with a complete shutdown and the [diagnostic table](iosm.md#troubleshooting).

## Choose one operation

| Archive | When to use it | Wrapper source |
| --- | --- | --- |
| [L850-USB-Recovery-5003.zip](../L850-USB-Recovery-5003.zip) | Emergency recovery with `20.86 / 5003.05` from 2019. Never downgrade a working modem just to follow this guide. | [recover-20.86.py](../recover-20.86.py) |
| [L850-USB-Update-27.30-5003.zip](../L850-USB-Update-27.30-5003.zip) | Optional update of a matching module to `27.30 / 5003.11` from 2022. Skip if already installed. | [recover-27.30.py](../recover-27.30.py) |

The two downloads are independent. If recovery was necessary, cold-start and verify operation **before** considering any update. Neither image is advertised as the newest release. Both original procedures succeeded on hardware. The revised wrappers have been checked offline only.

## Compatibility and preparation

- Required host for both wrappers: ThinkPad X380 Yoga (20LH or 20LJ), original Lenovo BIOS, x86-64 Linux with systemd. The tested mapping uses PCI root `0000:00:1d.3`, Link Control `0042` and ACPI `\_SB_.PCI0.RP12.PXSX`. Device bus numbers may vary.
- Confirm the actual module is a Lenovo **5003**, PCI `8086:7360`, subsystem `8086:0020`. Do not mix 5001, 5005, 5021, 5029 or unknown variants. Do not use these wrappers with coreboot. A matching PCI vendor and device alone does not establish compatibility.
- Use a local console and disconnect mobile data. Install a charged internal battery (at least 25%), plug in AC and prevent sleep. Keep the lid open. Never disconnect power or reset a running downloader.
- Both archives include `README.txt`, `recover.py`, one `.fls` image, `FlsTool` and `MiniDownloadTool`. Review the wrapper and verify the source before granting root access. Hashes detect mismatches but do not authenticate the publisher.

Example preparation on Ubuntu with matching kernel headers:

```bash
sudo apt update
sudo apt install python3 pciutils usbutils unzip libusb-1.0-0 \
    linux-headers-$(uname -r) acpi-call-dkms modemmanager
```

On Arch with the standard `linux` kernel, use the matching `linux-headers` and `acpi_call-dkms` package. A running kernel must match its installed modules. Resolve any pending reboot first.

```bash
sudo pacman -S --needed python pciutils usbutils unzip libusb linux-headers acpi_call-dkms modemmanager
```

The `acpi_call` dependency is exclusive to firmware work. If the running kernel cannot load it, stop here.

## Verify and extract

From a clean repository checkout, select **one** archive. If downloading separately, save [SHA256SUMS](../SHA256SUMS) beside the selected ZIP and work in that directory.

```bash
zip=L850-USB-Update-27.30-5003.zip
# Emergency recovery only: substitute the following assignment instead
# zip=L850-USB-Recovery-5003.zip
grep -F "  $zip" SHA256SUMS | sha256sum -c -
```

Only after an `OK` result, run the following in the same shell. Each attempt needs a fresh private directory on a filesystem that permits executables.

```bash
work=$(mktemp -d "$HOME/L850.XXXXXXXX") &&
unzip "$zip" -d "$work" &&
cd "$work" &&
chmod +x FlsTool MiniDownloadTool &&
sudo modprobe acpi_call &&
sudo python3 -I recover.py --check
```

The check validates the files and host without a link change, reset or flash. If a check fails, stop. Do not edit the guards. Run the bundled `recover.py` from this directory.

## Write the modem firmware

**Destructive operation.** Only proceed after a successful check and independent hardware confirmation. Close other modem clients.

```bash
sudo systemctl stop ModemManager &&
sudo python3 -I recover.py --flash
```

Type `FLASH` when ready. The script rechecks the host, converts the image to FLS3, unloads IOSM if present and starts the downloader **before** triggering one reset. Do not type a second reset command when the downloader asks for a reboot. The script handles that prompt.

Wait for the downloader and script to exit. Inspect the full log in the extraction directory.

```bash
sudo cat flash-*.log
```

Look for `Upgrade Success` and `Downloader exit=0, success message=True, reset requested=True.` If there is a timeout, reset error, unexpected response or ambiguous result, preserve the log and stop. Never run repeated resets or flash attempts. The script leaves the link disabled after the reset.

## Restore the link and cold-start

**Only after a completed successful flash on the verified root port**, save open work, clear the Link Disable bit and shut down:

```bash
sudo setpci -s 00:1d.3 CAP_EXP+10.w=0000:0010 &&
sudo systemctl poweroff
```

Start again, allow time for probing, then check:

```bash
sudo systemctl start ModemManager
lspci -nnk -d 8086:7360
ls -l /dev/wwan*
mmcli -L
# Replace 0 with the current modem index
mmcli -m 0 | grep -i firmware
```

After the 27.30 write the modem reported `18500.5001.07.05.27.30`. The image filename contains `00` where this report contains `07`. Confirm the final version components and check [native data service](iosm.md#verify-data).

If class `0000`, `rev ff` or unassigned BARs persist, a warm restart may leave the modem powered. After the flash is complete, on the **original X380 Yoga BIOS only**, enter setup with F1, unplug AC and the dock, choose **Config → Power → Disable Built-in Battery** and confirm. The laptop powers off. Wait about 30 seconds, reconnect AC and power on. Consult the manufacturer's manual if the option differs. Avoid further flashing while the device identity is incomplete.
