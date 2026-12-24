# SPDX-License-Identifier: GPL-3.0-or-later
"""Run with python3 -B tests/test_profiles.py. No modem or administrator access needed."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'system'))
import backend as b


def request(*args):
    return b.command(list(args))


class Profiles(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.legacy = root / 'profiles.json'
        for mock in (patch.object(b, 'ROOT', root), patch.object(b, 'SESSION', root / 'session.json'),
                     patch.object(b, 'default_apn', return_value='system.apn')):
            mock.start()
            self.addCleanup(mock.stop)

    def test_default_override_and_reset(self):
        self.assertEqual(request('profiles')['apns'], {'Default': 'system.apn'})
        request('edit', 'Default', 'Default', 'my.apn', '0')
        self.assertFalse(request('profiles')['inherited'])
        self.assertEqual(request('profiles')['apns']['Default'], 'my.apn')
        request('save', 'Default', '', '15')
        self.assertEqual(request('profiles')['apns'], {'Default': 'system.apn'})

    def test_legacy_and_rollback(self):
        before = json.dumps(dict(profile='MEO', interval=60, apns=dict(MEO='internet', o2='', Eigen='home')))
        self.legacy.write_text(before)
        cfg = request('profiles')
        self.assertEqual(cfg['apns'], {'Default':'system.apn', 'MEO':'internet', 'Eigen':'home'})
        self.assertEqual((cfg['profile'], cfg['interval']), ('MEO', 60))
        request('delete', 'MEO')
        self.assertEqual(request('profiles')['profile'], 'Default')
        self.assertNotIn('MEO', request('profiles')['apns'])
        self.assertEqual(self.legacy.read_text(), before)

    def test_crud(self):
        request('add', 'SIM Büro', 'provider.net', '60')
        request('add', 'Travel', 'roam', '30')
        request('select', 'SIM Büro')
        self.assertEqual(request('delete', 'Travel')['profile'], 'SIM Büro')
        cfg = request('edit', 'SIM Büro', 'SIM 2', 'new.net', '15')
        self.assertEqual(cfg['apns'], {'Default':'system.apn', 'SIM 2':'new.net'})
        self.assertEqual(cfg['profile'], 'SIM 2')
        self.assertEqual(request('delete', 'SIM 2')['profile'], 'Default')

    def test_reject_without_data_loss(self):
        before = request('save','My SIM','a','30')
        for args in [('delete','Default'), ('edit','Default','Bad','a','15'),
                     ('add','my sim','b','30'), ('add','Bad;name','a','30'),
                     ('edit','My SIM','Default','b','30'), ('select','missing'),
                     ('add','SIM','bad apn','15'), ('save','SIM','a','99'),
                     ('edit','unknown','SIM','b','30'), ('add','SIM','','0')]:
            with self.assertRaises(b.Fail):
                request(*args)
            self.assertEqual(request('profiles'), before)

    def test_active_session_and_selection(self):
        key = lambda name, apn: dict(profile=name, apn=apn, boot='same')
        with patch.object(b,'identity',side_effect=key), patch.object(b,'state', return_value=dict(up=True,ip=True)):
            b.store_session(dict(key=key('SPAT','system.apn'),dns=[]))
            self.assertIsNotNone(b.cached('Default','system.apn'))
            request('add','Work','office','30')
            info = request('status')
            self.assertEqual((info['profile'], info['active_profile']), ('Work','Default'))
            b.remember('Work','office',[])
            request('edit','Work','Home','office','15')
            self.assertIsNotNone(b.cached('Home','office'))
            request('edit','Home','Home','mobile','30')
            self.assertIsNone(b.cached('Home','mobile'))
            self.assertEqual(request('status')['active_apn'],'office')
            request('delete','Home')
            self.assertEqual(request('status')['active_profile'],'Home')
            self.assertEqual(request('status')['profile'],'Default')


if __name__ == '__main__':
    unittest.main()
