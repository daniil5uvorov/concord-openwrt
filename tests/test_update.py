import unittest
from builder.update import version, pin, next_tag


class Updates(unittest.TestCase):
    def test_build_numbers(self):
        self.assertLess(version('v0.1.1'), version('v0.1.1+3'))
        self.assertLess(version('v0.1.1+3'), version('v0.1.1+10'))
        self.assertLess(version('v0.1.1+10'), version('v0.1.2'))
        self.assertEqual(next_tag('v0.2.9'), 'v0.2.10')
        for bad in ['v1.2.3-rc', 'main', 'v1.2.3+1;echo', 'v1.2.3\n']:
            with self.assertRaises(ValueError):
                version(bad)

    def test_pin(self):
        old = 'REV = "' + 'a'*40 + '"\nUPSTREAM = "v0.1.1+3"\n'
        self.assertIsNone(pin(old,'v0.1.1+3','a'*40))
        self.assertIsNone(pin(old,'v0.1.1','b'*40))
        self.assertIn('b'*40,pin(old,'v0.1.2','b'*40))
        with self.assertRaises(ValueError):
            pin(old,'v0.1.1+3','b'*40)
        with self.assertRaises(ValueError):
            pin(old,'v0.1.2','invalid')
