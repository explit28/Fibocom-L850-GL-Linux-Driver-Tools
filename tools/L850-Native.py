#!/usr/bin/env python3
"""Inspect an L850-GL on Linux. Only 'verify' sends network traffic."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import sys

SYS = Path("/sys")
ENV = dict(os.environ, LC_ALL="C", PATH="/usr/sbin:/usr/bin:/sbin:/bin")


def read(path):
    try:
        return path.read_text().strip()
    except OSError:
        return "?"


def run(*args):
    try:
        return subprocess.check_output(args, env=ENV, text=True, timeout=20,
                                       stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.SubprocessError) as error:
        print(f"{args[0]} failed ({type(error).__name__})", file=sys.stderr)
        return ""


def children(device, kind):
    return sorted(p.name for p in (SYS / "class" / kind).glob("wwan*")
                  if device.resolve() in p.resolve().parents)


def modem(device):
    if run("systemctl", "is-active", "ModemManager") != "active":
        return {}
    for idx in re.findall(r"/Modem/(\d+)", run("mmcli", "-L")):
        lines = run("mmcli", "-m", idx, "-K").splitlines()
        data = {k.strip(): v.strip() for k, sep, v in
                (line.partition(":") for line in lines) if sep}
        if any(device.name in data.get("modem.generic." + key, "").split("/")
               for key in ("device", "physdev")):
            return data
    return {}


def status(device, driver, data):
    print("PCI", device.name, "8086:7360", "class", read(device / "class"))
    print("Driver", driver)
    print("Ports", " ".join(children(device, "wwan")) or "none")
    for p in sorted((SYS / "class/rfkill").glob("rfkill*")):
        if read(p / "type") == "wwan":
            print("RF", read(p / "name"), "hard", read(p / "hard"), "soft", read(p / "soft"))
    if not data:
        print("No matching ModemManager object. Check ports and service logs.")
    for key in ("generic.plugin", "generic.revision", "generic.state",
                "generic.state-failed-reason", "generic.power-state",
                "generic.primary-port", "3gpp.registration-state", "3gpp.operator-name"):
        value = data.get("modem." + key)
        if value and value != "--":
            print(key, value)
    if run("systemctl", "is-active", "NetworkManager") == "active":
        print("WWAN", run("nmcli", "-t", "-f", "WWAN", "radio") or "unknown")
        for line in run("nmcli", "-t", "-f", "DEVICE,TYPE,STATE", "device", "status").splitlines():
            if ":gsm:" in line:
                print("NetworkManager", line)
    for name in children(device, "net"):
        route = run("ip", "-4", "route", "show", "default", "dev", name)
        print(name, "IPv4 default route" if route else "no IPv4 default route")


def verify(device, driver, data):
    if driver != "iosm" or data.get("modem.generic.state") != "connected":
        sys.exit("Connect the IOSM modem in NetworkManager first.")
    links = [name for name in children(device, "net")
             if run("ip", "-4", "-o", "addr", "show", "dev", name, "scope", "global")]
    if len(links) != 1:
        sys.exit("Expected one WWAN data interface with IPv4.")
    name = links[0]
    print(f"Testing HTTPS over {name} to Cloudflare 1.1.1.1", flush=True)
    response = run("curl", "-q", "-4", "--noproxy", "*", "--interface", "if!" + name,
                   "--max-time", "15", "-fsS", "https://1.1.1.1/cdn-cgi/trace")
    if "h=1.1.1.1" not in response.splitlines():
        sys.exit("HTTPS unconfirmed. Check interface binding, IPv4 and routing.")
    print(f"HTTPS over {name} succeeded. DNS was not tested.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["status", "verify"], nargs="?", default="status")
    args = parser.parse_args()
    matches = [p for p in (SYS / "bus/pci/devices").glob("*")
               if read(p / "vendor") == "0x8086" and read(p / "device") == "0x7360"]
    if len(matches) != 1:
        sys.exit(f"Expected one PCI device 8086:7360, found {len(matches)}.")
    dev = matches[0]
    driver = (dev / "driver").resolve().name if (dev / "driver").exists() else "unbound"
    action = status if args.command == "status" else verify
    action(dev, driver, modem(dev))


if __name__ == "__main__":
    main()
