import unittest

from ka_studio.eqs import Preset
from ka_studio.library import preset_path


class LibraryTests(unittest.TestCase):
    def test_bank_names_resolve_to_distinct_loadable_files(self):
        expected = {
            " ku210 ": "KU210-4ohm-KA10-plus10dB-ESSAI-BANC.EQS",
            "KK102": "pdKK102.eqs",
            "KL18": "pbKL18.EQS",
        }
        presets = []
        for name, filename in expected.items():
            with self.subTest(name=name):
                path = preset_path(name)
                self.assertIsNotNone(path)
                self.assertEqual(path.name, filename)
                presets.append(Preset.load(path))
        self.assertEqual(len(set(presets)), len(expected))
        self.assertIsNone(preset_path("VIDE"))
        self.assertIsNone(preset_path("KMT18P"))
