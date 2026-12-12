import unittest
from unittest.mock import Mock, patch

from ka_studio.eqs import WORD_COUNT, Preset
from ka_studio.rs485 import Client, CommunicationError, Device, FrameReader, UploadError, frame


BANK = tuple(f"P{i:02}" for i in range(1, 17))
PRESET = Preset((0,) * WORD_COUNT)


class UploadClient(Client):
    def __init__(self, *, version="2.6.0", packet_error=False, commit_lost=False):
        self.calls = []
        self.device = Device("EKA10", version, "0", "1000", "0")
        self.packet_error = packet_error
        self.commit_lost = commit_lost
        self.retried = False

    def read_device(self):
        return self.device

    def read_bank(self):
        return BANK

    def request(self, command, payload=b"", timeout=1.5):
        self.calls.append((command, payload))
        if command == b"\xf9":
            return payload[1:] + b"000"
        if command == b"*":
            if self.packet_error:
                return b"ZZZZ"
            if payload.startswith(b"0001") and not self.retried:
                self.retried = True
                return b"M001"
            return payload[:4]
        if command == b"=" and self.commit_lost:
            raise CommunicationError("Response timed out.")
        return b"0000"


class SerialTests(unittest.TestCase):
    def test_four_output_preset_cannot_be_uploaded_to_a_ka10(self):
        client = UploadClient()
        preset = Preset(PRESET.words, four_outputs=True)
        with self.assertRaisesRegex(CommunicationError, "RS-485 upload is unverified"):
            client.upload(1, preset, BANK, lambda _count: None)
        self.assertEqual(client.calls, [])

    def test_project_must_be_exported_before_upload(self):
        client = UploadClient()
        with self.assertRaisesRegex(CommunicationError, "Export a stereo pair"):
            client.upload(1, Preset.from_pair(PRESET, PRESET), BANK, lambda _count: None)
        self.assertEqual(client.calls, [])

    def test_fragmented_frame_skips_noise_and_bad_checksum(self):
        reader = FrameReader()
        valid = frame(b"01", b"[", b"2.6.0")
        corrupt = valid[:-2] + bytes((valid[-2] ^ 1,)) + valid[-1:]
        self.assertEqual(list(reader.feed(b"noise" + corrupt + valid[:4])), [])
        self.assertEqual(list(reader.feed(valid[4:])), [valid])

    def test_ka10_short_identification_allows_read_without_enabling_write(self):
        client = Client(Mock(), b"01")
        replies = (b"2.6.0", b"MXV", b"0", b"1000", b"0")
        with patch.object(client, "request", side_effect=replies):
            device = client.read_device()
        self.assertEqual(device.active_slot, 1)
        self.assertFalse(device.can_write)
        with self.assertRaisesRegex(CommunicationError, "Write support has not been verified"):
            client.ensure_writable(device)
        with patch.object(client, "request", side_effect=(b"2.6.0", b"MX0FEKA10", *replies[2:])):
            self.assertTrue(client.read_device().can_write)

    @patch("ka_studio.rs485.time.sleep")
    def test_upload_commits_once_and_keeps_previous_active_slot(self, _sleep):
        client = UploadClient()
        progress = []
        result = client.upload(16, PRESET, BANK, progress.append)
        self.assertEqual(client.calls[0], (b"\xf9", b"00"))
        self.assertEqual(client.calls[-2][1][:4], b"U040")
        self.assertEqual([call for call in client.calls if call[0] == b"="], [(b"=", b"")])
        self.assertEqual(len([call for call in client.calls if call[0] == b"*"]), 66)
        self.assertEqual(result.active_slot, 1)
        self.assertEqual(progress, list(range(1, 66)))

    @patch("ka_studio.rs485.time.sleep")
    def test_active_slot_is_recalled_after_success(self, _sleep):
        client = UploadClient()
        result = client.upload(1, PRESET, BANK, lambda _count: None)
        self.assertEqual(client.calls[-2:], [(b"=", b""), (b"\xf2", b"1")])
        self.assertEqual(result.active_slot, 1)

    @patch("ka_studio.rs485.time.sleep")
    def test_does_not_commit_after_a_failed_packet(self, _sleep):
        client = UploadClient(packet_error=True)
        with self.assertRaisesRegex(UploadError, "before writing"):
            client.upload(1, PRESET, BANK, lambda _count: None)
        self.assertNotIn((b"=", b""), client.calls)

    @patch("ka_studio.rs485.time.sleep")
    def test_never_retries_a_commit_with_unknown_result(self, _sleep):
        client = UploadClient(commit_lost=True)
        with self.assertRaisesRegex(UploadError, "Verify its result"):
            client.upload(1, PRESET, BANK, lambda _count: None)
        self.assertEqual(client.calls.count((b"=", b"")), 1)

    def test_incompatible_amplifier_or_changed_bank_gets_no_write(self):
        client = UploadClient(version="3.0.0")
        with self.assertRaisesRegex(CommunicationError, "Write support has not been verified"):
            client.upload(1, PRESET, BANK, lambda _count: None)
        self.assertEqual(client.calls, [])
        client = UploadClient()
        with self.assertRaisesRegex(CommunicationError, "The preset bank has changed"):
            client.upload(1, PRESET, ("",) * 16, lambda _count: None)
        self.assertEqual(client.calls, [])

    def test_rename_checks_the_read_snapshot_before_writing(self):
        client = UploadClient()
        with patch.object(client, "_rename", return_value=BANK) as rename:
            with self.assertRaisesRegex(CommunicationError, "The preset bank has changed"):
                client.rename(2, "NEW", ("",) * 16)
            rename.assert_not_called()
            client.rename(2, "NEW", BANK)
            rename.assert_called_once_with(2, "NEW")
