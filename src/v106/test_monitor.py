import unittest
from monitor import kernel, phone, metal


class EventTests(unittest.TestCase):
    def test_abort(self):
        self.assertEqual(kernel(b'[ 12.003] CRASH backboardd reason ns 13 code 0x4: Metal failed to build render pipeline 12345'),
                         [12003,'reason','backboardd',13,4,['Metal failed to build render pipeline']])
        self.assertIsNone(kernel(b'bad log 12345'))

    def test_phone(self):
        self.assertEqual(phone(b'12:12:11.123 number=123456 calls=1,originating)'),
                         [['12:12:11.123','originating']])
        self.assertFalse(phone(b'12:12:11.123 calls=1,12345)'))

    def test_metal(self):
        self.assertEqual(metal(b'MTL2[34 backboardd]: tile_simd_blur_7 refused: 1234'),
                         {'refused':1,'tile_simd_blur':1})

    def test_trial(self):
        import clients
        from unittest.mock import patch
        import tempfile
        from pathlib import Path
        from hashlib import sha256
        old = b'*\n-chronod\n'
        data = [old]
        def mock_io(host, buf=None):
            if buf is None:
                return data[0]
            data[0] = buf
        diag = b'{"system":{"boot_args":"raptouch=1 sweet-blob=0x800000"},"display":{"panel_w":1080,"panel_h":2340}}'
        with tempfile.TemporaryDirectory() as tmp, patch.object(clients,'transfer',mock_io), \
             patch.object(clients,'request',return_value=(0,diag)), \
             patch.object(clients,'get',return_value=b'00866993d28c11bc:v2\n'), \
             patch.object(clients,'DIGEST',sha256(old).hexdigest()):
            backup = Path(tmp)/'orig'
            clients.change('test',backup,False)
            self.assertEqual(data[0],old+b'-iconservicesagent\n')
            self.assertEqual(backup.read_bytes(),old)
            clients.change('test',backup,True)
            self.assertEqual(data[0],old)
            data[0] = b'changed'
            with self.assertRaises(ValueError):
                clients.change('test',backup,False)

    def test_end_reason(self):
        self.assertEqual(phone(b'19:14:47.805 [cellular] voice call_id=4 -> END (end_reason=21)'),
                         [['19:14:47.805','end_reason',21]])
        self.assertFalse(phone(b'19:14:47.805 -> END (end_reason=123456789)'))

    def test_fault_without_address(self):
        row = kernel(b'[ 199.667] SWEET GPU: v2 fence wait: GPU hang or fault (fence 1901, done 1892, smmu fsr 2 far abcdef00 fsynr0 10003): reset')
        self.assertEqual(row, [199667, 'gpu_fault',1901,1892,2,0x10003])
        self.assertNotIn('abcdef00', str(row))
        self.assertEqual(kernel(b'[ 199.668] SWEET GPU: recover: soft reset + CP init -> 0'),
                         [199668,'gpu_recovered',0])
        self.assertIsNone(kernel(b'[ 1.23] smmu fsr 2 far abcdef00'))
