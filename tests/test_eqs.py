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
