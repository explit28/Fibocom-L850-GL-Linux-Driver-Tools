// SPDX-License-Identifier: GPL-3.0-or-later
import Adw from 'gi://Adw';
import Gtk from 'gi://Gtk';
import {ExtensionPreferences} from 'resource:///org/gnome/Shell/Extensions/js/extensions/prefs.js';
import {t, profileLabel} from './language.js';
import {request} from './control.js';

export default class L850Prefs extends ExtensionPreferences {
    async fillPreferencesWindow(window) {
        const page = new Adw.PreferencesPage({title:t('Mobile broadband'), icon_name:'network-cellular-symbolic'});
        window.add(page);
        const box = new Adw.PreferencesGroup({
            title:t('APN profiles'),
            description:t('Save to select a profile. Reconnect LTE to apply a different APN.'),
        });
        page.add(box);
        const times = [0,15,30,60,120];
        const slot = new Adw.ComboRow({title:t('Current profile'), use_markup:false});
        const name = new Adw.EntryRow({title:t('Profile name')});
        const apn = new Adw.EntryRow({title:t('Access point name (APN)')});
        const poll = new Adw.ComboRow({title:t('Refresh signal'),
            model:Gtk.StringList.new([t('Manual'),t('15 seconds'),t('30 seconds'),t('60 seconds'),t('120 seconds')])});
        const buttons = new Gtk.Box({spacing:8, margin_top:12, homogeneous:true});
        const button = (label, style) => {
            const b = new Gtk.Button({label:t(label), css_classes:style ? [style] : []});
            buttons.append(b);
            return b;
        };
        const add = button('Add profile');
        const remove = button('Delete', 'destructive-action');
        const save = button('Save', 'suggested-action');
        const line = new Gtk.Label({label:t('Loading profiles…'), wrap:true, xalign:0, margin_top:10});
        for (const w of [slot,name,apn,poll,buttons,line])
            box.add(w);

        let cfg = null;
        let names = [];
        let adding = false;
        let loading = false;
        const selected = () => names[slot.selected];
        const controls = () => {
            slot.sensitive = !adding;
            slot.title = adding || selected() === cfg.profile ? t('Current profile') : t('Selected profile');
            name.visible = adding || selected() !== 'Default';
            remove.visible = !adding && selected() !== 'Default';
            add.label = adding ? t('Cancel') : t('Add profile');
        };
        const show = () => {
            const key = selected();
            if (loading || !key || !cfg)
                return;
            controls();
            name.set_text(adding ? '' : key);
            apn.set_text(adding ? '' : cfg.apns[key]);
            line.label = !adding && key === 'Default' ?
                (cfg.apns.Default ? t('Clear the APN and save to use /etc/xmm7360.') :
                    t('Enter the APN supplied by your carrier.')) : '';
        };
        const load = data => {
            loading = true;
            cfg = data;
            adding = false;
            names = Object.keys(cfg.apns);
            names.sort((a,b) => a === b ? 0 : a === 'Default' ? -1 : b === 'Default' ? 1 : a.localeCompare(b));
            slot.model = Gtk.StringList.new(names.map(profileLabel));
            slot.selected = names.indexOf(cfg.profile);
            poll.selected = times.indexOf(cfg.interval);
            loading = false;
            show();
        };
        const run = async (...args) => {
            box.sensitive = false;
            try {
                load(await request(...args));
                if (args[0] !== 'profiles' && cfg.apns[cfg.profile])
                    line.label = args[0] === 'delete' ? t('Profile deleted.') : t('Profile saved.');
            } catch (e) {
                line.label = e.message;
            } finally {
                box.sensitive = cfg !== null;
            }
        };
        slot.connect('notify::selected', show);
        add.connect('clicked', () => {
            adding = !adding;
            if (adding) {
                slot.selected = names.indexOf(cfg.profile);
                show();
                name.grab_focus();
            } else {
                load(cfg);
            }
        });
        save.connect('clicked', () => {
            const key = selected();
            const next = name.get_text().trim();
            let value = apn.get_text().trim();
            if (!next || (!adding && !key)) {
                line.label = t('Enter a profile name.');
                return;
            }
            if (!adding && key === 'Default' && cfg.inherited && value === cfg.apns.Default)
                value = '';
            const interval = String(times[poll.selected]);
            if (adding)
                run('add', next, value, interval);
            else
                run('edit', key, next, value, interval);
        });
        remove.connect('clicked', () => {
            const key = selected();
            if (!key || key === 'Default' || adding)
                return;
            const dialog = new Adw.AlertDialog({
                heading:t('Delete profile?'),
                body:t('Remove the saved APN for “%s”?').replace('%s', key),
            });
            dialog.add_response('cancel', t('Cancel'));
            dialog.add_response('delete', t('Delete'));
            dialog.set_response_appearance('delete', Adw.ResponseAppearance.DESTRUCTIVE);
            dialog.set_default_response('cancel');
            dialog.set_close_response('cancel');
            dialog.connect('response', (_dialog, id) => {
                if (id === 'delete')
                    run('delete', key);
            });
            dialog.present(window);
        });
        await run('profiles');
    }
}
