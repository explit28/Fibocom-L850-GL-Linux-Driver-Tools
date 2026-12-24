#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
export PATH=/usr/bin:/bin
cd -- "$(dirname -- "$0")"
locale_name=${LC_ALL:-${LC_MESSAGES:-${LANG:-C}}}
say() {
    case "$locale_name" in
      de|de[_.@-]*) echo "$2" ;;
      *) echo "$1" ;;
    esac
}
fail() { say "$1" "$2" >&2; exit 1; }
[[ $EUID -ne 0 ]] || fail 'Run as your GNOME user without sudo.' 'Als GNOME-Benutzer ohne sudo starten.'
mode=${1:---check}
case "$mode" in --check|--install|--rollback) ;; *) echo 'bash install.sh --check | --install | --rollback'; exit 2 ;; esac
uuid=l850-spat@x380yoga.local
parent="${XDG_DATA_HOME:-$HOME/.local/share}/gnome-shell/extensions"
dest="$parent/$uuid"
backup="${XDG_STATE_HOME:-$HOME/.local/state}/l850-spat51/pre-2.4"
lib=/usr/local/lib/l850-spat51
bin=/usr/local/bin/l850ctl
sock=l850-spat51.socket
svc=l850-spat51@.service
units=/etc/systemd/system
rpc=/usr/lib/xmm7360-pci-spat/rpc
idnum=$(id -u)
hashfile() { sha256sum -- "$1" | cut -d' ' -f1; }
match() {
    [[ -f $1 && ! -L $1 && $(hashfile "$1") == "$2" ]] ||
        fail "Missing or modified file — $1" "Datei fehlt oder wurde geändert — $1"
}
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
for u in "$sock" "$svc"; do
    sed "s/@UID@/$idnum/g" "system/$u" > "$tmp/$u"
done
verify_units() {
    for u in "$sock" "$svc"; do
        match "$units/$u" "$(hashfile "$tmp/$u")"
    done
    match "$lib/radio.py" "$(hashfile system/radio.py)"
}
oldpy=851db3111b046a4e53f17641188148d3dc86245883a35897f3d1251ea25193eb
oldcli=67732af68c1e9d56ece6f436505a7ac43cc92de41a71ca0e588d31d4c9d9b2ae
# Use files in root-owned directories for the privileged rollback.
replace_system() {
    sudo install -o root -g root -m 644 "$1" "$lib/backend.py.next24"
    sudo install -o root -g root -m 755 "$2" "$bin.next24"
    sudo mv -fT "$lib/backend.py.next24" "$lib/backend.py"
    sudo mv -fT "$bin.next24" "$bin"
}
done_msg() {
    say 'Sign out of GNOME, sign in again and enable the extension.' 'Aus GNOME abmelden, wieder anmelden und die Erweiterung aktivieren.'
    echo "gnome-extensions enable $uuid"
}
if [[ $mode == --rollback ]]; then
    verify_units
    match "$lib/backend.py" "$(hashfile system/backend.py)"
    match "$bin" "$(hashfile system/l850ctl)"
    match "$lib/backend.py.before-24" "$oldpy"
    match "$bin.before-24" "$oldcli"
    [[ -d $backup && ! -L $backup && -d $dest && ! -L $dest ]] || fail 'Missing 2.3 backup.' 'Sicherung von 2.3 fehlt.'
    for f in extension/*; do match "$dest/${f##*/}" "$(hashfile "$f")"; done
    replace_system "$lib/backend.py.before-24" "$bin.before-24"
    install -m 644 "$backup"/{extension,control,prefs}.js "$backup/metadata.json" "$dest/"
    rm -f -- "$dest/language.js"
    say 'Restored 2.3.' '2.3 wiederhergestellt.'
    done_msg
    exit 0
fi
[[ $(LC_ALL=C gnome-shell --version) == 'GNOME Shell 51.'* || $(LC_ALL=C gnome-shell --version) == 'GNOME Shell 51' ]] ||
    fail 'GNOME Shell 51 required.' 'GNOME Shell 51 erforderlich.'
pacman -Q xmm7360-pci-spat-dkms-git xmm7360-pci-spat-utils-git
/usr/bin/python3 -I -B -c 'import pyroute2, configargparse, dbus'
for f in /etc/xmm7360 /usr/bin/lte "$rpc"/{open_xdatachannel,rpc,rpc_call_ids,rpc_unsol_table}.py; do
    [[ -f $f && ! -w $f && $(stat -Lc %u "$f") == 0 ]] || fail "Check ownership and permissions — $f" "Eigentümer und Rechte prüfen — $f"
    if [[ $f != /etc/xmm7360 ]]; then
        [[ $(pacman -Qoq -- "$f") == xmm7360-pci-spat-utils-git ]] || fail "Check package — $f" "Paket prüfen — $f"
    fi
done
for word in --noresolv --nodefaultroute UtaRPCPSConnectSetupReq 'if not cfg.dbus:'; do
    grep -Fq -- "$word" "$rpc/open_xdatachannel.py" || fail 'Unsupported SPAT utility.' 'SPAT-Version nicht unterstützt.'
done
[[ -c /dev/xmm0/rpc && $(basename "$(readlink -f /sys/class/net/wwan0/device/driver || true)") == xmm7360 ]] ||
    fail 'Load the SPAT driver first. See bash diagnose.sh.' 'Zuerst SPAT laden. Siehe bash diagnose.sh.'
if [[ -f $lib/backend.py ]]; then
    verify_units
    [[ -d $dest && ! -L $dest && -O $dest ]] || fail 'Wrong GNOME account.' 'Falsches GNOME-Konto.'
    if [[ $(hashfile "$lib/backend.py") == "$(hashfile system/backend.py)" ]]; then
        match "$bin" "$(hashfile system/l850ctl)"
        for f in extension/*; do match "$dest/${f##*/}" "$(hashfile "$f")"; done
        say '2.4 already installed.' '2.4 ist bereits installiert.'
        exit 0
    fi
    match "$lib/backend.py" "$oldpy"
    match "$bin" "$oldcli"
    match "$dest/extension.js" 4a49eb50a0510c5d6721f3fde51f0af578dde26c9c3e14cd611b1f37ad881bbc
    match "$dest/metadata.json" 83f829a3340df0e7b5b1ce74cc5fb15855474e32db86879aa874c0186ba4c81a
    match "$dest/control.js" 366b46b0ce05b7d5215977bcbcca08b32b5a43c0473046408d8433e60094138f
    match "$dest/prefs.js" 49429b804930fbe4ec54c7e84e1c384a463e2fef3d72b538978f7643f9ad91dc
    [[ ! -e $dest/language.js ]] || fail 'Unexpected language.js.' 'Unerwartete language.js.'
    say 'Upgrade from 2.3 to 2.4.' 'Update von 2.3 auf 2.4.'
    [[ $mode == --install ]] || exit 0
    sudo -v
    mkdir -p -- "$(dirname "$backup")"
    if [[ ! -e $backup ]]; then cp -a -- "$dest" "$backup"; fi
    for f in control.js prefs.js extension.js metadata.json; do match "$backup/$f" "$(hashfile "$dest/$f")"; done
    if [[ ! -e $lib/backend.py.before-24 ]]; then sudo cp -n -- "$lib/backend.py" "$lib/backend.py.before-24"; fi
    if [[ ! -e $bin.before-24 ]]; then sudo cp -n -- "$bin" "$bin.before-24"; fi
    match "$lib/backend.py.before-24" "$oldpy"
    match "$bin.before-24" "$oldcli"
    replace_system system/backend.py system/l850ctl
else
    for p in "$dest" "$lib" "$bin" "$units/$sock" "$units/$svc" /run/l850-spat51.sock; do
        [[ ! -e $p && ! -L $p ]] || fail "Already exists — $p" "Bereits vorhanden — $p"
    done
    say 'New installation of 2.4.' 'Neuinstallation von 2.4.'
    [[ $mode == --install ]] || exit 0
    sudo -v
    mkdir -p -- "$parent"
    mkdir -- "$dest"
    sudo install -d -o root -g root -m 755 "$lib"
    if [[ ! -d /usr/local/bin ]]; then sudo install -d -m 755 /usr/local/bin; fi
    sudo install -o root -g root -m 644 system/{backend,radio}.py "$lib/"
    sudo install -o root -g root -m 755 system/l850ctl "$bin"
    sudo install -o root -g root -m 644 "$tmp/$sock" "$tmp/$svc" "$units/"
    sudo systemctl daemon-reload
    sudo systemctl enable --now "$sock"
fi
install -m 644 extension/{control,language,prefs,extension}.js extension/metadata.json "$dest/"
done_msg
