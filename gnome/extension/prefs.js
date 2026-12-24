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
            title:t('Profile for the next connection'),
            description:t('SPAT reads /etc/xmm7360. Other profiles are stored separately. Turn LTE off and back on after switching profiles. The SIM stays the same.'),
        });
        page.add(box);
        const names = ['SPAT','MEO','o2','Eigen'];
        const times = [0,15,30,60,120];
        const slot = new Adw.ComboRow({title:t('Profile'), model:Gtk.StringList.new(names.map(profileLabel))});
        const apn = new Adw.EntryRow({title:'Access Point Name (APN)'});
        const poll = new Adw.ComboRow({title:t('Refresh signal'),
            model:Gtk.StringList.new([t('Manual'),t('15 seconds'),t('30 seconds'),t('60 seconds'),t('120 seconds')])});
        const line = new Adw.ActionRow({title:t('Loading profiles…'),use_markup:false});
        const save = new Gtk.Button({label:t('Apply'),valign:Gtk.Align.CENTER,css_classes:['suggested-action']});
        line.add_suffix(save);
        for (const w of [slot,apn,poll,line])
            box.add(w);
        const busy = b => {
            slot.sensitive = poll.sensitive = save.sensitive = !b;
            apn.sensitive = !b && slot.selected !== 0;
        };
        let profiles = {};
        const change = () => {
            apn.set_text(profiles[names[slot.selected]] || '');
            apn.sensitive = slot.selected !== 0;
            line.title = slot.selected === 0 ? t('SPAT · read only') : t('Check the APN and apply');
        };
        slot.connect('notify::selected',change);
        busy(true);
        request('profiles').then(cfg => {
            profiles = cfg.apns;
            slot.selected = Math.max(0, names.indexOf(cfg.profile));
            poll.selected = Math.max(0, times.indexOf(cfg.interval));
            change();
            busy(false);
        }).catch(e => { line.title = e.message; });
        save.connect('clicked', async () => {
            const name = names[slot.selected];
            const value = apn.get_text().trim();
            if (name !== 'SPAT' && !/^[a-zA-Z0-9][a-zA-Z0-9._-]{0,99}$/.test(value)) {
                line.title = t('Enter a valid APN');
                return;
            }
            busy(true);
            try {
                const cfg = await request('save', name, value, String(times[poll.selected]));
                profiles = cfg.apns;
                line.title = profileLabel(name) + t(' saved for the next connection');
            } catch (e) {
                line.title = e.message;
            } finally {
                busy(false);
            }
        });
    }
}
