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
    "Next profile · ": "Nächstes Profil · ",
    "Unknown APN": "APN unbekannt",
    "wwan0 · No default IPv4 route": "wwan0 · IPv4-Standardroute fehlt",
    "Network · ": "Netz · ",
    "Signal unavailable": "Funkstatus nicht verfügbar",
    "Check status": "Status prüfen",
    "Mobile broadband": "Mobilfunk",
    "Profile for the next connection": "Profil für die nächste Verbindung",
    "SPAT reads /etc/xmm7360. Other profiles are stored separately. Turn LTE off and back on after switching profiles. The SIM stays the same.": "SPAT liest /etc/xmm7360. Die anderen Profile werden separat gespeichert. Nach einem Wechsel LTE trennen und erneut einschalten. Die SIM wird nicht automatisch gewechselt.",
    "Profile": "Profil",
    "Manual": "Manuell",
    "15 seconds": "15 Sekunden",
    "30 seconds": "30 Sekunden",
    "60 seconds": "60 Sekunden",
    "120 seconds": "120 Sekunden",
    "Loading profiles…": "Lade Profile …",
    "Apply": "Übernehmen",
    "SPAT · read only": "SPAT · nur lesbar",
    "Check the APN and apply": "APN prüfen und übernehmen",
    "Enter a valid APN": "Bitte gültigen APN eintragen",
    " saved for the next connection": " für den nächsten Start gespeichert",
    "Custom": "Eigen"
};

export function t(message) {
    return german ? (de[message] ?? message) : message;
}

export function profileLabel(name) {
    return name === 'Eigen' ? t('Custom') : name;
}
