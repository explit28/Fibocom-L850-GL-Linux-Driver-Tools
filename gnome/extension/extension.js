// SPDX-License-Identifier: GPL-3.0-or-later
import GLib from 'gi://GLib';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {QuickMenuToggle, SystemIndicator} from 'resource:///org/gnome/shell/ui/quickSettings.js';
import {PopupMenuItem, PopupSeparatorMenuItem} from 'resource:///org/gnome/shell/ui/popupMenu.js';
import {t, profileLabel} from './language.js';
import {request} from './control.js';

const ICON = 'network-cellular-symbolic';
const LEVELS = ['none','weak','ok','good','excellent'];

export default class L850 extends Extension {
    enable() {
        this._panel = new SystemIndicator();
        this._tile = new QuickMenuToggle({
            title: 'LTE · L850', subtitle: t('Checking…'),
            iconName: ICON, toggleMode: false, menuEnabled: true,
        });
        this._pending = false;
        this._interval = 30;
        this._last = 0;
        this._radio = {};
        const tile = this._tile;
        const menu = tile.menu;
        menu.setHeader(ICON, 'Fibocom L850-GL', 'SPAT · wwan0');
        const info = () => {
            const row = new PopupMenuItem('…', {reactive:false, can_focus:false});
            menu.addMenuItem(row);
            return row.label;
        };
        this._profile = info();
        const pending = new PopupMenuItem('', {reactive:false, can_focus:false});
        this._selection = pending;
        pending.visible = false;
        menu.addMenuItem(pending);
        this._signal = info();
        this._network = info();
        this._link = info();
        menu.addMenuItem(new PopupSeparatorMenuItem());
        menu.addAction(t('Refresh signal'), () => this._run('radio'));
        menu.addAction(t('APN and profiles…'), () => {
            Main.panel.statusArea.quickSettings.menu.close();
            this.openPreferences();
        });
        tile.connect('clicked', () => {
            if (this._pending)
                return;
            if (!this._ready) {
                this._run('status');
                return;
            }
            Main.panel.statusArea.quickSettings.menu.close();
            this._run(tile.checked ? 'off' : 'on');
        });
        this._panel.quickSettingsItems.push(tile);
        Main.panel.statusArea.quickSettings.addExternalIndicator(this._panel);
        this._run('status');
        this._timer = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 5, () => {
            const sec = GLib.get_monotonic_time() / 1000000;
            const poll = this._interval > 0 && tile.checked && sec - this._last >= this._interval;
            if (poll || sec - this._updated > 12)
                this._run(poll ? 'radio' : 'status');
            return GLib.SOURCE_CONTINUE;
        });
    }

    async _run(action) {
        if (this._pending)
            return;
        this._pending = true;
        const tile = this._tile;
        if (action === 'on' || action === 'off')
            tile.subtitle = action === 'on' ? t('Connecting…') : t('Disconnecting…');
        try {
            const s = await request(action);
            if (this._tile !== tile)
                return;
            this._ready = s.ready;
            this._interval = s.interval;
            if (action === 'radio') {
                this._radio = s;
                this._last = GLib.get_monotonic_time() / 1000000;
            }
            if (!s.up || !s.ip)
                this._radio = {};
            const r = this._radio;
            tile.checked = !!s.up;
            tile.iconName = !s.up ? 'network-cellular-disabled-symbolic' :
                (Number.isInteger(r.bars) ? 'network-cellular-signal-' + LEVELS[r.bars] + '-symbolic' :
                    'network-cellular-connected-symbolic');
            const state = !s.ready ? t('No SPAT') : !s.up ? t('Off') : !s.ip ? t('No IP') :
                !s.route ? t('No route') : t('IP active');
            const signal = Number.isInteger(r.rsrp_dbm) ? r.rsrp_dbm + ' dBm' : '';
            tile.subtitle = s.up && s.ip && s.route ?
                (signal || t('IP active')) : state;
            const describe = (name, apn) => profileLabel(name) + ' · ' + (apn || t('Unknown APN'));
            const selected = describe(s.profile, s.apn);
            const current = s.active_profile ? describe(s.active_profile, s.active_apn) : t('Unknown');
            this._profile.text = t('Current profile') + ' · ' + (s.up ? current : selected);
            this._selection.visible = !!s.up && (s.active_profile !== s.profile || s.active_apn !== s.apn);
            this._selection.label.text = (s.active_profile ? t('After reconnecting') : t('Selected profile')) + ' · ' + selected;
            this._link.text = s.up && s.ip && !s.route ? t('wwan0 · No default IPv4 route') : 'wwan0 · ' + state;
            this._network.text = t('Network · ') + (r.operator || '—') + (r.rat ? ' · ' + r.rat : '');
            this._signal.text = r.radio_error ? t('Signal unavailable') :
                'RSRP · ' + (signal || '—') + (r.earfcn ? ' · EARFCN ' + r.earfcn : '');
        } catch (e) {
            if (this._tile !== tile)
                return;
            this._ready = false;
            tile.subtitle = t('Check status');
            this._link.text = e.message;
            if (action === 'on' || action === 'off')
                Main.notify('L850', e.message);
        } finally {
            if (this._tile === tile) {
                this._updated = GLib.get_monotonic_time() / 1000000;
                this._pending = false;
            }
        }
    }

    disable() {
        if (this._timer)
            GLib.Source.remove(this._timer);
        this._timer = 0;
        this._tile?.destroy();
        this._panel?.destroy();
        this._panel = this._tile = this._selection = this._profile = this._link = this._network = this._signal = null;
        this._ready = false;
    }
}
