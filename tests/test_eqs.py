from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from ka_studio.eqs import (
    BESSEL, BUTTERWORTH, GAIN, HIGH_PASS, HIGH_SHELF, LINKWITZ_RILEY, LOW_PASS,
    LOW_SHELF, NOTCH, PATHS, PEAK, SCALE, WORD_COUNT, Filter, Preset,
    bandwidth_for_q, crossover, design_filter, identify_filter, q_for_bandwidth,
)


def neutral_preset():
    return Preset((SCALE, 0, 0, 0, 0) * (WORD_COUNT // 5))


class EqsTests(unittest.TestCase):
    def test_channel_copy_copies_raw_sections_and_keeps_all_other_words(self):
        source = Preset(tuple(range(WORD_COUNT)))
        for start, target in ((0, 1), (1, 0)):
            result = source.copy_path(start, target)
            for source_offset, dest_offset in zip(PATHS[start], PATHS[target]):
                self.assertEqual(result.words[dest_offset:dest_offset + 5],
                                 source.words[source_offset:source_offset + 5])
            replaced = {i for offset in PATHS[target] for i in range(offset, offset + 5)}
            for index, (original, copied) in enumerate(zip(source.words, result.words)):
                if index not in replaced:
                    self.assertEqual(copied, original)

    def test_codec_preserves_all_words_and_legacy_whitespace(self):
        words = (0x000109, 0xFFFFFF, 0xA51900) + tuple(range(WORD_COUNT - 3))
        preset = Preset(words)
        encoded = preset.to_bytes()
        self.assertTrue(encoded.startswith(b" 0\t 1\t 9\t\r\nFF\tFF\tFF\t"))
        self.assertEqual(Preset.from_bytes(encoded), preset)
        with self.assertRaises(ValueError):
            Preset.from_bytes(encoded[:-20])

    def test_edit_changes_only_the_selected_sections(self):
        words = [0] * WORD_COUNT
        for path in PATHS:
            for offset in path:
                words[offset] = SCALE
        preset = Preset(tuple(words))
        filters = design_filter(PEAK, 1_000, 6, 1)
        edited = preset.edit(1, 3, filters)
        both = preset.edit(1, 3, filters, both_paths=True)
        self.assertAlmostEqual(edited.curve(1, [1_000])[0], 6, places=2)
        self.assertEqual(edited.curve(0, [1_000]), [0])
        for channel in (0, 1):
            self.assertAlmostEqual(both.curve(channel, [1_000])[0], 6, places=2)
        allowed = set(range(PATHS[0][3], PATHS[0][3] + 5))
        allowed.update(range(PATHS[1][3], PATHS[1][3] + 5))
        changed = {i for i, (old, new) in enumerate(zip(preset.words, both.words)) if old != new}
        self.assertEqual(changed, allowed)

    def test_ka10_10_load_edits_the_shared_output_pair_and_preserves_other_words(self):
        path = Path(__file__).resolve().parents[1] / "presets/KA10-10/Constructeur-revOD/odKZ+KU.eqs"
        original = Preset.load(path)
        self.assertTrue(original.four_outputs)
        self.assertEqual(tuple(map(len, original.paths)), (9, 9, 4, 4))
        self.assertEqual(original.paths[0], PATHS[0])
        self.assertEqual(original.paths[1], PATHS[1])
        self.assertEqual(original.paths[2], (90, 95, 100, 105))
        self.assertEqual(original.paths[2], original.paths[3])
        self.assertFalse(Preset.load(path, four_outputs=False).four_outputs)

        frequencies = [60., 200., 1_000.]
        self.assertEqual(original.curve(2, frequencies), original.curve(3, frequencies))
        self.assertNotEqual(original.curve(0, frequencies), original.curve(2, frequencies))
        gain = Filter(GAIN, gain=-2).coefficients()
        edited = original.edit(3, 3, gain)
        self.assertEqual(edited, original.edit(2, 3, gain))
        self.assertEqual(edited.words[:105], original.words[:105])
        self.assertEqual(edited.words[110:], original.words[110:])
        self.assertEqual(edited, Preset.from_bytes(edited.to_bytes(), four_outputs=True))

    def test_ka10_10_link_and_copy_apply_to_independent_main_outputs(self):
        original = Preset(tuple(range(WORD_COUNT)), four_outputs=True)
        linked = original.edit(1, 3, Filter(GAIN, gain=2).coefficients(), both_paths=True)
        self.assertEqual(linked.section(PATHS[0][3]), linked.section(PATHS[1][3]))
        self.assertEqual(linked.words[90:], original.words[90:])
        copied = original.copy_path(1, 0)
        self.assertTrue(copied.four_outputs)
        self.assertEqual(copied.words[90:], original.words[90:])
        self.assertEqual(copied.curve(0, [1000.]), original.curve(1, [1000.]))
        with self.assertRaisesRegex(ValueError, "numbers of EQ sections"):
            original.copy_path(0, 2)

    def test_independent_project_edits_pairs_separately_and_round_trips(self):
        first = neutral_preset()
        second = first.edit(0, 0, Filter(GAIN, gain=-4).coefficients())
        initial = Preset.from_pair(first, second)
        self.assertTrue(initial.is_project)
        self.assertFalse(initial.has_shared_outputs)
        self.assertEqual(tuple(map(len, initial.paths)), (9, 9, 9, 9))
        self.assertEqual(initial.export_pair(0), first)
        self.assertEqual(initial.export_pair(1), second)

        gain = Filter(GAIN, gain=-2).coefficients()
        solo = initial.edit(3, 2, gain)
        linked = solo.edit(2, 2, gain, both_paths=True)
        self.assertEqual(solo.export_pair(0), first)
        self.assertEqual(linked.export_pair(0), first)
        self.assertNotEqual(solo.curve(2, [1000.]), linked.curve(2, [1000.]))
        self.assertEqual(solo.curve(3, [1000.]), linked.curve(3, [1000.]))
        copied = linked.copy_path(2, 0)
        self.assertEqual(copied.curve(0, [1000.]), linked.curve(2, [1000.]))
        self.assertEqual(copied.export_pair(1), linked.export_pair(1))
        self.assertEqual(copied.export_pair(0).words[90:], first.words[90:])
        self.assertEqual(linked.export_pair(1).words[90:], second.words[90:])
        with TemporaryDirectory() as folder:
            path = Path(folder) / "system.kadsp"
            path.write_bytes(linked.project_bytes())
            self.assertEqual(Preset.load_project(path), linked)
            path = Path(folder) / "KA10-10" / "CH3-4-KA10-10-system.EQS"
            path.parent.mkdir()
            path.write_bytes(linked.export_pair(1).to_bytes())
            self.assertEqual(Preset.load(path), linked.export_pair(1))
        with self.assertRaisesRegex(ValueError, "Export a stereo pair"):
            linked.to_bytes()
        with self.assertRaisesRegex(ValueError, "Export a stereo pair"):
            linked.packets()

    def test_serial_payload_preserves_all_words(self):
        preset = Preset(tuple(range(WORD_COUNT)))
        packets = preset.packets()
        self.assertEqual(len(packets), 65)
        self.assertTrue(packets[0].startswith(b"0000000000000001000002"))
        self.assertTrue(packets[-1].startswith(b"U040"))
        payload = b"".join(packet[4:] for packet in packets)
        self.assertEqual(len(payload), WORD_COUNT * 6)
        self.assertTrue(payload.endswith(b"0000C2"))

    def test_save_and_reopen_identifies_each_editable_filter(self):
        for kind in (PEAK, HIGH_PASS, LOW_PASS, LOW_SHELF, HIGH_SHELF, NOTCH, GAIN):
            with self.subTest(kind=kind):
                original = Filter(kind, frequency=1200, gain=6, q=1.2)
                preset = neutral_preset().edit(0, 0, original.coefficients())
                saved = Preset.from_bytes(preset.to_bytes())
                decoded = identify_filter(saved.section(0))
                self.assertIsNotNone(decoded)
                self.assertEqual(decoded.kind, kind)
                if kind != GAIN:
                    self.assertAlmostEqual(decoded.frequency, original.frequency, delta=.1)
                if kind in (PEAK, LOW_SHELF, HIGH_SHELF, GAIN):
                    self.assertAlmostEqual(decoded.gain, original.gain, places=3)

    def test_bandwidth_and_q_at_low_mid_and_high_frequencies(self):
        for frequency in (100, 1_000, 16_000):
            octaves = bandwidth_for_q(frequency, 2)
            self.assertAlmostEqual(q_for_bandwidth(frequency, octaves), 2)
            preset = neutral_preset().edit(0, 0, Filter(PEAK, frequency, 6, 2).coefficients())
            self.assertAlmostEqual(preset.curve(0, [frequency])[0], 6, delta=.15)

    def test_crossover_families_at_the_requested_frequency(self):
        for kind in (HIGH_PASS, LOW_PASS):
            for family, target in ((BUTTERWORTH, -3.01), (BESSEL, -3.01), (LINKWITZ_RILEY, -6.02)):
                with self.subTest(kind=kind, family=family):
                    preset = neutral_preset()
                    stages = crossover(kind, family, 1200)
                    for band, stage in enumerate(stages):
                        preset = preset.edit(0, band, stage.coefficients())
                    self.assertAlmostEqual(preset.curve(0, [1200])[0], target, delta=.02)
                    self.assertEqual(len(stages), 2 if family == LINKWITZ_RILEY else 1)

    def test_tilt_has_opposite_end_gains_and_mixed_bands_keep_the_tail(self):
        preset = neutral_preset()
        for band, shape in enumerate((Filter(LOW_SHELF, 1000, -6), Filter(HIGH_SHELF, 1000, 6))):
            preset = preset.edit(1, band, shape.coefficients())
        bottom, top = preset.curve(1, [20, 20_000])
        self.assertAlmostEqual(bottom, -6, delta=.01)
        self.assertAlmostEqual(top, 6, delta=.01)
        self.assertEqual(preset.curve(0, [20, 20_000]), [0, 0])
        self.assertEqual(preset.words[90:], neutral_preset().words[90:])
