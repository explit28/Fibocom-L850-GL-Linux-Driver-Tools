// SPDX-License-Identifier: GPL-3.0-or-later
import Gio from 'gi://Gio';

export function request(...args) {
    return new Promise((resolve, reject) => {
        const p = Gio.Subprocess.new(['/usr/local/bin/l850ctl', ...args],
            Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE);
        p.communicate_utf8_async(null, null, (proc, res) => {
            try {
                const [, text] = proc.communicate_utf8_finish(res);
                const data = JSON.parse(text);
                if (data.error)
                    throw new Error(data.error);
                resolve(data);
            } catch (e) {
                reject(e);
            }
        });
    });
}
