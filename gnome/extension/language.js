// SPDX-License-Identifier: GPL-3.0-or-later
import GLib from 'gi://GLib';

// Use the active message locale only. A secondary fallback must not opt in.
const locale = GLib.getenv('LC_ALL') || GLib.getenv('LC_MESSAGES') || GLib.getenv('LANG') || 'C';
const german = /^de(?:$|[_.@-])/i.test(locale);
const de = {
    "Checking…": "Prüfe …",
    "Refresh signal": "Funkstatus abfragen",
    "APN and profiles…": "APN und Profile …",
    "Connecting…": "Verbinde …",
    "Disconnecting…": "Trenne …",
    "No SPAT": "SPAT fehlt",
    "Off": "Aus",
    "No IP": "Keine IP",
    "No route": "Keine Route",
    "IP active": "IP aktiv",
    "Unknown APN": "APN unbekannt",
    "wwan0 · No default IPv4 route": "wwan0 · IPv4-Standardroute fehlt",
    "Network · ": "Netz · ",
    "Signal unavailable": "Funkstatus nicht verfügbar",
    "Check status": "Status prüfen",
    "Mobile broadband": "Mobilfunk",
    "Manual": "Manuell",
    "15 seconds": "15 Sekunden",
    "30 seconds": "30 Sekunden",
    "60 seconds": "60 Sekunden",
    "120 seconds": "120 Sekunden",
    "Loading profiles…": "Lade Profile …",
    "APN profiles": "APN-Profile",
    "Profile name": "Profilname",
    "Access point name (APN)": "Zugangspunkt (APN)",
    "Current profile": "Aktuelles Profil",
    "Selected profile": "Ausgewähltes Profil",
    "Default": "Standard",
    "Save to select a profile. Reconnect LTE to apply a different APN.": "Speichern wählt das Profil aus. Verbinde LTE erneut, um einen anderen APN zu nutzen.",
    "Clear the APN and save to use /etc/xmm7360.": "Leere das APN-Feld und speichere, um /etc/xmm7360 zu verwenden.",
    "Add profile": "Profil hinzufügen",
    "Save": "Speichern",
    "Cancel": "Abbrechen",
    "Delete": "Löschen",
    "Delete profile?": "Profil löschen?",
    "Remove the saved APN for “%s”?": "Gespeicherten APN für „%s“ entfernen?",
    "Enter the APN supplied by your carrier.": "Bitte den APN deines Anbieters eintragen.",
    "Profile deleted.": "Profil gelöscht.",
    "Profile saved.": "Profil gespeichert.",
    "Enter a profile name.": "Bitte einen Profilnamen eingeben.",
    "Unknown": "Unbekannt",
    "After reconnecting": "Nach Neuverbindung"
};

export function t(message) {
    return german ? (de[message] ?? message) : message;
}

export function profileLabel(name) {
    return name === 'Default' ? t('Default') : name;
}
