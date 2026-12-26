import plistlib
import unittest

from build import FW, JOBS, PLIST, QMI, SERVICES, edit, entry, pack, verify


class Sim(unittest.TestCase):
    def setUp(self):
        self.jobs = {JOBS+'org.iosonpixel.wland.plist': {'Label': 'org.iosonpixel.wland'}}

    def test_jobs(self):
        before = {'LaunchDaemons': self.jobs, 'Other': b'unchanged'}
        result = plistlib.loads(edit(plistlib.dumps(before)))
        jobs = result['LaunchDaemons']
        daemon = jobs.pop(JOBS+'org.iosonpixel.cellulard.plist')
        probe = jobs.pop(JOBS+'org.iosonpixel.cellprobe.plist')
        self.assertEqual(set(daemon['MachServices']), set(SERVICES))
        self.assertTrue(daemon['KeepAlive'])
        self.assertEqual(probe['ProgramArguments'][1:], ['--wait', '120'])
        self.assertNotIn('StartInterval', probe)
        self.assertEqual(result, before)

    def test_collision(self):
        self.jobs['other'] = {'MachServices': {SERVICES[0]: True}}
        with self.assertRaises(ValueError):
            edit(plistlib.dumps({'LaunchDaemons': self.jobs}))

    def test_paths(self):
        for path in (FW+'../demo', '/private/var/mobile/test', FW+'a//b', FW+'a'*300):
            with self.assertRaises(ValueError):
                entry(path, b'x')
        with self.assertRaises(ValueError):
            entry(PLIST, b'')

    def test_sparse(self):
        files = {FW+'mcfg/configs/mcfg_hw/oem_hw.txt': b'', QMI: b'tool', PLIST: b'cfg'}
        data = pack(files)
        verify(data, files)
        for pos in [0, 32, 52, 60, 52+4096+5, len(data)-1]:
            bad = bytearray(data)
            bad[pos] ^= 1
            with self.assertRaises(ValueError):
                verify(bad, files)
        with self.assertRaises(ValueError):
            verify(data[:-4096], files)

    def test_status(self):
        from verify_live import status
        x = status(b'cellulard starting', b'bad{\n{"qrtr_connected":true,"sim_present":false,"sim_state":"absent","secret":"redacted"}')
        self.assertEqual(x['samples'], 1)
        self.assertFalse(x['last_probe']['sim_present'])
        self.assertNotIn('secret', str(x))
        self.assertNotIn('last_probe', status(b'', b'{"sim_present":false}'))
