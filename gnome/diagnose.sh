#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Read-only. Never print SIM data, credentials or profile contents.
export LC_ALL=C
gnome-shell --version
uname -r
lspci -nnk -d 8086:7360
for d in /sys/bus/pci/devices/*; do
    [[ $(<"$d/vendor") == 0x8086 && $(<"$d/device") == 0x7360 ]] || continue
    echo "PCI ${d##*/}"
    for field in class subsystem_vendor subsystem_device; do
        printf '%s %s\n' "$field" "$(<"$d/$field")"
    done
    printf 'driver %s\n' "$(readlink "$d/driver" || echo 'unbound')"
done
ls -ld /dev/xmm0/rpc /sys/class/net/wwan0/device/driver
ip -br link show dev wwan0 | awk '{print $1, $2}'
type -a lte
pacman -Qlq xmm7360-pci-spat-utils-git | grep -E '(/bin/|/lte|\.ini$|\.service$)'
gnome-extensions info l850-spat@x380yoga.local
systemctl is-active l850-spat51.socket
loginctl show-user "$(id -u)" -p Display
/usr/local/bin/l850ctl status
