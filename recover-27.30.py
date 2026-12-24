#!/usr/bin/env python3
"""One-shot L850-GL recovery on the tested original-BIOS X380 Yoga."""
import argparse
import datetime
import hashlib
import pathlib
import subprocess
import sys
import os

DIR = pathlib.Path(__file__).resolve().parent
FW = "18500.5001.00.05.27.30_5003.11_Secureboot.fls"
HASHES = {
    FW: "2036e5eb6ec03d602bf382392b66b85562f97b20d5d0aabe9764883b1fb8288c",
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
        raise RuntimeError("Als root starten: sudo python3 recover.py --check")
    if os.uname().machine != "x86_64":
        raise RuntimeError("Original-Tool benötigt x86_64.")
    for name, digest in HASHES.items():
        if hashlib.sha256((DIR/name).read_bytes()).hexdigest() != digest:
            raise RuntimeError("SHA256 stimmt nicht: " + name)
    bios = read(pathlib.Path("/sys/class/dmi/id/bios_vendor"))
    if bios.upper() != "LENOVO":
        raise RuntimeError(f"Nur für Original-Lenovo-BIOS vorgesehen, erkannt: {bios}")
    matches = [
        p for p in P.iterdir()
        if read(p/"vendor") == "0x8086" and read(p/"device") == "0x7360"
    ]
    if len(matches) != 1:
        raise RuntimeError(f"Genau ein XMM7360 erwartet, gefunden: {len(matches)}")
    modem = matches[0]
    if (read(modem/"subsystem_vendor"), read(modem/"subsystem_device")) != ("0x8086", "0x0020"):
        raise RuntimeError("Subsystem passt nicht zur 5003-Firmware.")
    if modem.resolve().parent.name != ROOT:
        raise RuntimeError(f"Unerwarteter PCIe-Root-Port: {modem.resolve().parent.name}")
    path = read(modem/"firmware_node/path")
    if path not in (r"\_SB_.PCI0.RP12.PXSX", r"\_SB.PCI0.RP12.PXSX"):
        raise RuntimeError(f"Unerwarteter ACPI-Pfad: {path}")
    ctrl = int(run("setpci", "-s", ROOT, "CAP_EXP+10.w"), 16)
    if ctrl != 0x0042:
        raise RuntimeError(f"Link Control ist {ctrl:04x}, erwartet 0042. Vor dem Flash prüfen.")
    for p in pathlib.Path("/sys/bus/usb/devices").iterdir():
        try:
            pair = (read(p/"idVendor"), read(p/"idProduct"))
        except OSError:
            continue
        if pair in USB_IDS:
            raise RuntimeError(f"Bereits vorhandener Flashloader {pair} an {p.name}; keinen automatischen Reset ausführen.")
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
        raise RuntimeError("Akku (mindestens 25 %) und angeschlossenes Netzteil erforderlich.")
    deps = run("ldd", str(DIR/"MiniDownloadTool"))
    if "not found" in deps:
        raise RuntimeError(deps)
    print(f"OK: {modem.name}, Subsystem 8086:0020, Root-Port {ROOT}, {path}, Link Control {ctrl:04x}.", flush=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="Nur prüfen; kein Reset, kein Flash.")
    mode.add_argument("--flash", action="store_true", help="Einmaliger Reset und Firmware-Schreibversuch.")
    args = parser.parse_args()
    verify()
    if args.check:
        return 0
    if subprocess.run(["systemctl", "is-active", "--quiet", "ModemManager"]).returncode == 0:
        raise RuntimeError("Vor dem Update ModemManager anhalten: sudo systemctl stop ModemManager")
    print("ACHTUNG: Modem-Firmware wird möglicherweise geschrieben. Akku einsetzen, Netzteil anschließen; nicht abbrechen.", flush=True)
    if input("FLASH eingeben, um zu starten: ") != "FLASH":
        return 1
    os.chdir(DIR)
    for name in ("MiniDownloadTool", "FlsTool"):
        (DIR/name).chmod(0o755)
    # Convert the verified image afresh, before USB polling begins.
    converted = DIR/(FW+"3")
    converted.unlink(missing_ok=True)
    subprocess.run(["./FlsTool", "--to-fls3", FW], check=True)
    if not converted.is_file() or converted.stat().st_size == 0:
        raise RuntimeError("Firmware-Konvertierung fehlgeschlagen.")
    subprocess.run(["modprobe", "acpi_call"], check=True)
    if not pathlib.Path("/proc/acpi/call").is_file():
        raise RuntimeError("/proc/acpi/call fehlt.")
    if pathlib.Path("/sys/module/iosm").exists():
        subprocess.run(["modprobe", "-r", "iosm"], check=True)
    log = DIR/("flash-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S") + ".log")
    reset = False
    success = False
    with log.open("x", buffering=1) as out:
        def report(line):
            print(line, flush=True)
            out.write(line + "\n")

        report(f"Starte USB-Downloader; Log: {log}")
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
                    report("Downloader wartet – deaktiviere PCIe-Link und löse EINEN ACPI-Reset aus.")
                    subprocess.run(["setpci", "-s", ROOT, "CAP_EXP+10.w=0010:0010"], check=True)
                    pathlib.Path("/proc/acpi/call").write_text(ACPI)
                    acpi_result = read(pathlib.Path("/proc/acpi/call")).rstrip("\x00").strip()
                    report(f"ACPI-Rückgabe: {acpi_result}")
                    if acpi_result != "0x0":
                        report("ACPI-Rückgabe unerwartet. Kein weiterer Reset.")
                except (OSError, subprocess.SubprocessError) as exc:
                    report(f"Reset-Fehler: {exc}. Kein weiterer Versuch; Downloader läuft bis zum eigenen Ende.")
            if "Upgrade Success" in line:
                success = True
        rc = proc.wait()
        report(f"Downloader exit={rc}; Erfolgsmeldung={success}; Reset ausgelöst={reset}.")
        report("Kein automatischer Neustart oder weiterer Reset. Log zuerst prüfen.")
    return 0 if rc == 0 and success else 2

if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"STOP: {exc}", file=sys.stderr, flush=True)
        sys.exit(1)
