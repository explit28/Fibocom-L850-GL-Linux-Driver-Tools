# Technical details / Technische Details

## Observed problem and solution

A modem may appear as an Intel XMM7360 PCIe device without exposing WWAN ports to IOSM or ModemManager. On Windows, check the parent device of `8087:0ACC`. If it appears below the XMM7360 emulated root hub, it uses PCIe USB emulation. The Linux recovery procedure waits for the native bootloader `8087:07f5`.

Under Linux, disabling the PCIe link and invoking the Lenovo ACPI device reset produced a native USB bootloader 8087:07f5 for approximately 1.2 seconds. Polling with lsusb after a delay missed it. Analysis of the original MiniDownloadTool showed libusb enumeration and explicit support for 8087:07f5, with a 100 ms polling interval and nominal 60 s detection timeout. We did not change the original downloader protocol or executable.

The Python wrapper verifies SHA256 hashes, hardware IDs (including the Lenovo subsystem), ACPI path, root port, Link Control and power. It invokes FlsTool to convert the signed FLS2 file to FLS3; then it starts MiniDownloadTool, waits for its readiness text, disables Link Control bit 0x10 and calls the ACPI reset once. This catches the native flashloader before it disappears.

For reference, the previously observed diagnostic sequence (do **not** run it concurrently with a flash or repeat it blindly):

```bash
sudo modprobe acpi_call
sudo modprobe -r iosm
sudo setpci -s 00:1d.3 CAP_EXP+10.w
sudo setpci -s 00:1d.3 CAP_EXP+10.w=0010:0010
printf '%s' '\_SB_.PCI0.RP12.PXSX._RST' | sudo tee /proc/acpi/call
sudo cat /proc/acpi/call
sudo dmesg | grep -Ei '8087|07f5'
```

Use the automated wrapper for actual firmware writing. Do not disable Link Control or execute a reset while a flash is in progress. This procedure is targeted to the verified X380 Yoga mapping. The wrapper never automatically repeats a reset or power-cycles the system.

## Successful observed log excerpts

20.86 recovery (tested on hardware):

```text
[main] st[0].vid[8087] st[0].pid[07f5]
LOG_PROC_FX: Boot tranfer PSI psi_info.size[131068]
LOG_PROC_FX: psi_alive_rsp[0xDD01]
LOG_PROC_FX: EBL: M2_7360_1910.200_M1S1   Version 1910,200
LOG_PROC_FX: Download file: 18500.5001.00.01.20.86.fls
LOG_PROC_FX: Success!
Upgrade Success
Downloader exit=0; Erfolgsmeldung=True; Reset ausgelöst=True.
```

After a cold start, Linux IOSM attached ports:

```text
wwan wwan0: port wwan0xmmrpc0 attached
wwan wwan0: port wwan0at0 attached
wwan wwan0: port wwan0at1 attached
```

27.30 firmware upgrade (tested on hardware):

```text
[main] st[0].vid[8087] st[0].pid[07f5]
LOG_PROC_FX: Boot tranfer PSI psi_info.size[131068]
LOG_PROC_FX: psi_alive_rsp[0xDD01]
LOG_PROC_FX: EBL: M2_7360_2226.500_M1S1   Version 2226,500
LOG_PROC_FX: Download file: 18500.5001.00.05.27.30.fls
LOG_PROC_FX: Success!
Upgrade Success
Downloader exit=0; Erfolgsmeldung=True; Reset ausgelöst=True.
```

A subsequent boot temporarily showed PCIe class 000000, unassigned BAR0/2 and subsystem 00000000, with IOSM probe error -5. A simple warm/cold start was insufficient. Disabling the built-in battery in Lenovo BIOS and temporarily unplugging AC restored class dword 0d400001 and subsystem 00208086. ModemManager then recognised the modem and reported firmware revision 18500.5001.07.05.27.30.

## Firmware and tools provenance

The firmware files and original binaries are unmodified. The repository owner has confirmed the rights necessary for redistribution of the packaged files. No blanket open-source license is asserted for the proprietary vendor firmware or binaries; applicable vendor licenses remain applicable.

| Version | Original package | Archive path |
| --- | --- | --- |
| 20.86 / 5003.05 | [Lenovo nz3wj22w.exe](https://download.lenovo.com/pccbbs/mobiles/nz3wj22w.exe), 2019 | FwUpdateDriver/M2_7360_NAND.flz → FwP49_5003Secureboot.zip |
| 27.30 / 5003.11 | [Lenovo nz3wj37w_v1.exe](https://download.lenovo.com/pccbbs/mobiles/nz3wj37w_v1.exe), 2022 | FwUpdateDriver/M2_7360_NAND.flz → L850_5003Secureboot.zip |

[Lenovo official support page for X380 Yoga / DS503062](https://pcsupport.lenovo.com/de/de/products/laptops-and-netbooks/thinkpad-x-series-laptops/thinkpad-x380-yoga/downloads/ds503062). The listed release was 27 September 2022. The 2022 package's fbconfig.ini explicitly maps SSID_00208086 to 5003. Each selected file is the matching generic carrier (id 1) firmware image in package_info.xml. Other OEM variants are not interchangeable. The separate carrier-specific NVM files in the packages were not flashed here.

The original 64-bit Linux FlsTool (Lite v6.01) and MiniDownloadTool (MINI_DOWNLOADTOOL_V00.03_T07) are from the user-supplied Lenovo Linux firmware update package dated September 2020. The associated 5029 firmware is not included in our 5003 packages.

Locally calculated SHA256 hashes (not independently published vendor checksums):

| File | SHA256 |
| --- | --- |
| 18500.5001.00.01.20.86_5003.05_Secureboot.fls | `b8cdb47add86fc2d644e79e7b52d8dce367ccb1a382fd65c1ec39f3e5ca25595` |
| 18500.5001.00.05.27.30_5003.11_Secureboot.fls | `2036e5eb6ec03d602bf382392b66b85562f97b20d5d0aabe9764883b1fb8288c` |
| FlsTool | `d126dbf895655466af8fa6f02c81a1bacde6844f8038961543a8accc47c139ea` |
| MiniDownloadTool | `b78d04c33f48718b69bf466b331ed23eeb134f2a4084ff5cea96716bc1db27bf` |
| nz3wj37w_v1.exe | `132974f02af50f69ac92a4f9bff785ec8249fecc89464e364fe871103a65951d` |

Related prior work: [xmm7360-usb-modeswitch](https://github.com/xmm7360/xmm7360-usb-modeswitch), which uses the PCIe link and ACPI reset mechanism to switch the modem.

## Limitations

- This is a device-specific recovery recipe, not a general L850 flashing service.
- The 20.86 wrapper can report an unexpected ACPI `0x0` return even after a successful reset. Check the downloader result. The 27.30 wrapper strips trailing NUL characters before comparing the value.
- The older firmware should not be assumed to be safe on other module versions or to bypass any firmware anti-rollback mechanism.

## LTE operation with SPAT

- **Driver detection.** Verify that the PCI class and subsystem are populated before diagnosing the desktop extension. The GNOME helper expects the `xmm7360` driver, `wwan0` and `/dev/xmm0/rpc`.
- **Roaming.** The displayed operator identifies the serving network. The SIM provider may differ.
- **Data channel.** When NetworkManager has no device path for `wwan0`, the SPAT D-Bus handoff can fail with a `devpath` error. The helper skips this handoff, checks the modem’s setup response and adds a missing IPv4 default route with metric 1000.
- **Reconnection.** The modem can retain a data session while the interface is down. The helper checks whether the existing session can be reused before opening a second channel. If the network session expires, the interface can still have an address and route. Check traffic through `wwan0` and DNS separately.

See the [GNOME guide](gnome/README.md) and [package contents](gnome/packages/README.md) for permissions, commands and limitations.
