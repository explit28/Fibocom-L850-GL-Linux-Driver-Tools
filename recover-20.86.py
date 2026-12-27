#!/usr/bin/env python3
"""L850-GL 20.86 recovery on the tested original-BIOS X380 Yoga."""
import argparse
import datetime
import hashlib
import pathlib
import subprocess
import sys
import os
import shutil

os.environ.update(PATH="/usr/sbin:/usr/bin:/sbin:/bin", LC_ALL="C")

DIR = pathlib.Path(__file__).resolve().parent
FW = "18500.5001.00.01.20.86_5003.05_Secureboot.fls"
HASHES = {
    FW: "b8cdb47add86fc2d644e79e7b52d8dce367ccb1a382fd65c1ec39f3e5ca25595",
    "MiniDownloadTool": "b78d04c33f48718b69bf466b331ed23eeb134f2a4084ff5cea96716bc1db27bf",
    "FlsTool": "d126dbf895655466af8fa6f02c81a1bacde6844f8038961543a8accc47c139ea",
}
ROOT = "0000:00:1d.3"
ACPI = r"\_SB_.PCI0.RP12.PXSX._RST"
P = pathlib.Path("/sys/bus/pci/devices")
USB_IDS = {("8087", "07f5"), ("8087", "07ef"), ("8087", "0716"), ("058b", "0041")}

def run(*args):
    return subprocess.check_output(args, text=True, stderr=subprocess.STDOUT).strip()

def read(path):
    return path.read_text().strip()

def verify():
    if os.geteuid() != 0:
        raise RuntimeError("Run sudo python3 -I recover.py --check")
    if os.uname().machine != "x86_64":
        raise RuntimeError("Vendor tools require x86_64 Linux.")
    for name, digest in HASHES.items():
        if (DIR / name).is_symlink() or not (DIR / name).is_file():
            raise RuntimeError(f"Expected a regular file: {name}")
        if hashlib.sha256((DIR/name).read_bytes()).hexdigest() != digest:
            raise RuntimeError("SHA256 mismatch for " + name)
    bios = read(pathlib.Path("/sys/class/dmi/id/bios_vendor"))
    if bios.upper() != "LENOVO":
        raise RuntimeError(f"Original Lenovo BIOS required. Found {bios}")
    dmi = pathlib.Path("/sys/class/dmi/id")
    product = read(dmi / "product_name").upper()
    if not product.startswith(("20LH", "20LJ")):
        raise RuntimeError("Only ThinkPad X380 Yoga machine types 20LH and 20LJ are supported.")
    for program in ("setpci", "modprobe", "ldd", "stdbuf", "systemctl"):
        if not shutil.which(program):
            raise RuntimeError(f"Missing program: {program}")
    for tool in ("FlsTool", "MiniDownloadTool"):
        if not os.access(DIR / tool, os.X_OK):
            raise RuntimeError("Run chmod +x FlsTool MiniDownloadTool in the extracted directory.")
    matches = [
        p for p in P.iterdir()
        if read(p/"vendor") == "0x8086" and read(p/"device") == "0x7360"
    ]
    if len(matches) != 1:
        raise RuntimeError(f"Expected exactly one XMM7360. Found {len(matches)}")
    modem = matches[0]
    if (read(modem/"subsystem_vendor"), read(modem/"subsystem_device")) != ("0x8086", "0x0020"):
        raise RuntimeError("Subsystem does not match Lenovo 5003.")
    if modem.resolve().parent.name != ROOT:
        raise RuntimeError(f"Unexpected PCIe root port: {modem.resolve().parent.name}")
    path = read(modem/"firmware_node/path")
    if path not in (r"\_SB_.PCI0.RP12.PXSX", r"\_SB.PCI0.RP12.PXSX"):
        raise RuntimeError(f"Unexpected ACPI path: {path}")
    ctrl = int(run("setpci", "-s", ROOT, "CAP_EXP+10.w"), 16)
    if ctrl != 0x0042:
        raise RuntimeError(f"Link Control is {ctrl:04x}. Expected 0042. Check hardware before proceeding.")
    for p in pathlib.Path("/sys/bus/usb/devices").iterdir():
        try:
            pair = (read(p/"idVendor"), read(p/"idProduct"))
        except OSError:
            continue
        if pair in USB_IDS:
            raise RuntimeError(f"Flash loader {pair} already present at {p.name}. Refusing a second reset.")
    supplies = pathlib.Path("/sys/class/power_supply")
    batteries = []
    mains = []
    for supply in supplies.iterdir():
        try:
            kind = read(supply/"type")
            if kind == "Battery" and read(supply/"present") == "1":
                batteries.append(int(read(supply/"capacity")))
            elif kind in ("Mains", "USB", "USB_C", "USB_PD") and (supply/"online").exists():
                mains.append(read(supply/"online") == "1")
        except (OSError, ValueError):
            continue
    if not batteries or max(batteries) < 25 or not any(mains):
        raise RuntimeError("Connect AC power and a battery charged to at least 25%.")
    deps = run("ldd", str(DIR/"MiniDownloadTool"))
    if "not found" in deps:
        raise RuntimeError(deps)
    print(f"OK: {modem.name}, Subsystem 8086:0020, root port {ROOT}, {path}, Link Control {ctrl:04x}.", flush=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="Check hardware and files without resetting or flashing.")
    mode.add_argument("--flash", action="store_true", help="Attempt one modem reset and firmware write.")
    args = parser.parse_args()
    os.umask(0o077)
    verify()
    if args.check:
        return 0
    if run("systemctl", "show", "ModemManager.service", "-p", "ActiveState", "--value") != "inactive":
        raise RuntimeError("Stop ModemManager before flashing: sudo systemctl stop ModemManager")
    print("WARNING: This writes modem firmware. Keep the battery and AC connected. Do not interrupt.", flush=True)
    if input("Type FLASH to proceed: ") != "FLASH":
        return 1
    verify()
    os.chdir(DIR)
    # Convert the verified image afresh, before USB polling begins.
    converted = DIR/(FW+"3")
    if converted.exists() or converted.is_symlink():
        raise RuntimeError("Existing conversion found. Use a fresh directory.")
    subprocess.run(["./FlsTool", "--to-fls3", FW], check=True)
    if not converted.is_file() or converted.stat().st_size == 0:
        raise RuntimeError("Conversion to FLS3 failed.")
    subprocess.run(["modprobe", "acpi_call"], check=True)
    if not pathlib.Path("/proc/acpi/call").is_file():
        raise RuntimeError("Missing /proc/acpi/call.")
    if pathlib.Path("/sys/module/iosm").exists():
        subprocess.run(["modprobe", "-r", "iosm"], check=True)
    log = DIR/("flash-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S") + ".log")
    reset = False
    success = False
    with log.open("x", buffering=1) as out:
        def report(line):
            print(line, flush=True)
            out.write(line + "\n")

        report(f"Starting USB downloader. Log: {log}")
        proc = subprocess.Popen(
            ["stdbuf", "-oL", "-eL", "./MiniDownloadTool", converted.name],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            bufsize=1, errors="replace"
        )
        assert proc.stdout is not None
        for line in proc.stdout:
            line = line.rstrip("\r\n")
            report(line)
            if "Please Reboot Your 3G Or 4G Devices" in line and not reset:
                reset = True
                try:
                    # Only change the Link Disable bit, as tested on this Yoga.
                    report("Downloader ready. Disabling the PCIe link and requesting one ACPI reset.")
                    subprocess.run(["setpci", "-s", ROOT, "CAP_EXP+10.w=0010:0010"], check=True)
                    pathlib.Path("/proc/acpi/call").write_text(ACPI)
                    acpi_result = read(pathlib.Path("/proc/acpi/call")).rstrip("\x00").strip()
                    report(f"ACPI response: {acpi_result}")
                    if acpi_result != "0x0":
                        report("Unexpected ACPI response. No further reset.")
                except (OSError, subprocess.SubprocessError) as exc:
                    report(f"Reset error: {exc}. No retry. Wait for the downloader to exit.")
            if "Upgrade Success" in line:
                success = True
        rc = proc.wait()
        report(f"Downloader exit={rc}, success message={success}, reset requested={reset}.")
        report("No automatic reboot or further reset. Check the log before proceeding.")
    return 0 if rc == 0 and success and reset else 2

if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"STOP: {exc}", file=sys.stderr, flush=True)
        sys.exit(1)
