"""K-Manager commands verified on the KA10 2.6.0."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from functools import reduce
from operator import xor
import os
import re
import time
from typing import Callable, Iterator

from ka_studio.eqs import Preset

START = b"\x02"
END = b"\x03"
GROUPS = (b"10", b"20", b"30", b"40")
TESTED_MODELS = frozenset(("EKA10", "KA10"))
TESTED_FIRMWARE = "2.6.0"
NAME = re.compile(r"[A-Za-z0-9+_. -]{1,5}")


class CommunicationError(RuntimeError):
    """The hardware reply is missing or unexpected."""


class UploadError(CommunicationError):
    """An upload error that identifies which stage may have changed memory."""


def checksum(body: bytes) -> int:
    value = reduce(xor, body, 0)
    return value + 10 if value in (0, 2, 3) else value


def address_for(unit: int) -> bytes:
    if not 0 <= unit <= 98:
        raise ValueError("Choose an ID from 00 to 98. ID 99 is reserved for cloning.")
    return f"{unit:02d}".encode("ascii")


def frame(address: bytes, command: bytes, payload: bytes = b"") -> bytes:
    body = START + address + command + payload
    return body + bytes([checksum(body)]) + END


class FrameReader:
    """Reassemble serial frames and discard invalid checksums."""

    def __init__(self) -> None:
        self.buffer = bytearray()

    def feed(self, data: bytes) -> Iterator[bytes]:
        for byte in data:
            if byte == START[0]:
                self.buffer[:] = START
            elif self.buffer:
                self.buffer.append(byte)
                if byte == END[0]:
                    packet = bytes(self.buffer)
                    self.buffer.clear()
                    if len(packet) >= 6 and checksum(packet[:-2]) == packet[-2]:
                        yield packet
                elif len(self.buffer) > 512:
                    self.buffer.clear()


def list_ports() -> list[str]:
    from serial.tools.list_ports import comports

    return [port.device for port in sorted(comports())]


@contextmanager
def open_client(port: str, unit: int) -> Iterator[Client]:
    import serial

    address = address_for(unit)
    serial_port = serial.Serial(
        port=port, baudrate=19_200, bytesize=serial.EIGHTBITS,
        parity=serial.PARITY_NONE, stopbits=serial.STOPBITS_ONE,
        timeout=.06, write_timeout=2, xonxoff=False, rtscts=False,
        dsrdtr=False, exclusive=True if os.name == "posix" else None,
    )
    try:
        yield Client(serial_port, address)
    finally:
        serial_port.close()


@dataclass(frozen=True)
class Device:
    model: str
    version: str
    mode: str
    selected: str
    protection: str

    @property
    def can_write(self) -> bool:
        return self.model in TESTED_MODELS and self.version == TESTED_FIRMWARE and self.mode == "0"

    @property
    def active_slot(self) -> int | None:
        if self.mode != "0" or not re.fullmatch(r"[0-9A-F]000", self.selected):
            return None
        return int(self.selected[0], 16) or 16


def grouped_names(selector: bytes, names: tuple[str, ...]) -> bytes:
    if selector not in GROUPS or len(names) != 4 or any("%" in name for name in names):
        raise ValueError("Invalid preset name group.")
    payload = "%".join(names).encode("ascii")
    return selector + f"{len(payload) + 10:02X}".encode("ascii") + payload


def parse_group(selector: bytes, reply: bytes) -> tuple[str, ...]:
    payload = reply[4:]
    try:
        length = int(reply[2:4], 16) - 10
        names = tuple(payload.decode("ascii").split("%"))
    except (ValueError, UnicodeError) as error:
        raise CommunicationError("The amplifier returned unreadable preset names.") from error
    if reply[:2] != selector or len(payload) != length or len(names) != 4:
        raise CommunicationError("Unexpected preset name group format.")
    return names


def slot_code(slot: int) -> bytes:
    if not 1 <= slot <= 16:
        raise ValueError("Choose a slot from 1 to 16.")
    return f"{slot % 16:02X}".encode("ascii")


def validate_slot_name(name: str) -> None:
    if not NAME.fullmatch(name) or not name.strip():
        raise ValueError("Use 1 to 5 ASCII characters for the slot name.")


class Client:
    def __init__(self, stream, address: bytes) -> None:
        self.stream = stream
        self.address = address
        self.reader = FrameReader()
        self.stream.reset_input_buffer()

    def request(self, command: bytes, payload: bytes = b"", timeout: float = 1.5) -> bytes:
        message = frame(self.address, command, payload)
        try:
            if self.stream.write(message) != len(message):
                raise CommunicationError("Incomplete serial write.")
            self.stream.flush()
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                block = self.stream.read(min(self.stream.in_waiting or 1, 512))
                for answer in self.reader.feed(block):
                    if answer != message and answer[1:4] == self.address + command:
                        return answer[4:-2]
        except OSError as error:
            raise CommunicationError(str(error)) from error
        raise CommunicationError(
            f"No valid serial reply from ID {self.address.decode()} (command {command.hex().upper()})."
        )

    def read_device(self) -> Device:
        version = self.request(b"[")
        descriptor = self.request(b"\x0f", b"MX")
        try:
            if descriptor == b"MXV":
                # The KA10 can return this short reply without a model name.
                model = "Unknown model (MXV)"
            elif (descriptor.startswith(b"MX") and len(descriptor) > 4
                  and descriptor[2:4] == f"{len(descriptor[4:]) + 10:02X}".encode("ascii")):
                model = descriptor[4:].decode("ascii")
            else:
                raise CommunicationError(f"Unexpected amplifier identification reply: {descriptor[:32]!r}.")
            return Device(model, version.decode("ascii"),
                          self.request(b"!").decode("ascii"),
                          self.request(b"\xe0").decode("ascii"),
                          self.request(b"W").decode("ascii"))
        except UnicodeError as error:
            raise CommunicationError("The amplifier returned unreadable status data.") from error

    def read_bank(self) -> tuple[str, ...]:
        return tuple(name for group in GROUPS
                     for name in parse_group(group, self.request(b"\x0f", group)))

    def ensure_writable(self, device: Device) -> None:
        if not device.can_write:
            raise CommunicationError(
                f"Write support has not been verified for {device.model}, firmware {device.version}, mode {device.mode}."
            )

    def _check_bank(self, expected: tuple[str, ...]) -> None:
        if self.read_bank() != expected:
            raise CommunicationError("The preset bank has changed. Read it again before writing.")

    def rename(self, slot: int, name: str, bank_before: tuple[str, ...] | None = None) -> tuple[str, ...]:
        self.ensure_writable(self.read_device())
        if bank_before is not None:
            self._check_bank(bank_before)
        return self._rename(slot, name)

    def _rename(self, slot: int, name: str) -> tuple[str, ...]:
        code = slot_code(slot)
        validate_slot_name(name)
        selector = GROUPS[(slot - 1) // 4]
        names = list(parse_group(selector, self.request(b"\x0f", selector)))
        names[(slot - 1) % 4] = name
        expected = grouped_names(selector, tuple(names))
        display = self.request(b"^", code + name.encode("ascii"), timeout=3)
        if display != b"0000":
            raise CommunicationError(f"The display returned an unexpected reply {display!r}.")
        self.request(b"#", expected, timeout=3)
        if self.request(b"\x0f", selector) != expected:
            raise CommunicationError("The preset bank did not return the new name.")
        return self.read_bank()

    def recall(self, slot: int) -> Device:
        self.ensure_writable(self.read_device())
        return self._recall(slot)

    def _recall(self, slot: int) -> Device:
        code = slot_code(slot)
        if self.request(b"\xf2", code[1:], timeout=3.5) != b"0000":
            raise CommunicationError("The amplifier did not acknowledge the recall.")
        time.sleep(.4)
        result = self.read_device()
        if result.active_slot != slot:
            raise CommunicationError("The amplifier selected a different slot than requested.")
        return result

    def upload(self, slot: int, preset: Preset, bank_before: tuple[str, ...],
               progress: Callable[[int], None], name: str = "") -> Device:
        if preset.is_project:
            raise CommunicationError("Export a stereo pair before uploading a four-channel project.")
        if preset.four_outputs:
            raise CommunicationError("KA10-10 presets can be saved locally. RS-485 upload is unverified for this model.")
        code = slot_code(slot)
        if name:
            validate_slot_name(name)
        device = self.read_device()
        self.ensure_writable(device)
        self._check_bank(bank_before)
        commit_started = False
        committed = False
        try:
            if self.request(b"\xf9", code, timeout=4) != code[1:] + b"000":
                raise CommunicationError("The amplifier did not confirm the target slot.")
            time.sleep(.4)
            for index, packet_data in enumerate(preset.packets()):
                expected = f"{index:04X}".encode()
                for _ in range(4):
                    reply = self.request(b"*", packet_data)
                    if reply == expected or (index == 64 and reply == packet_data[:4]):
                        break
                    if reply != b"M" + expected[1:]:
                        raise CommunicationError(f"Packet {index + 1} returned an unexpected reply {reply!r}.")
                    time.sleep(.22)
                else:
                    raise CommunicationError(f"Packet {index + 1} could not be confirmed.")
                progress(index + 1)
                time.sleep(.055)
            commit_started = True
            if self.request(b"=", timeout=6) != b"0000":
                raise CommunicationError("The amplifier did not acknowledge the write to memory.")
            committed = True
            time.sleep(.25)
            if name:
                self._rename(slot, name)
            if device.active_slot == slot:
                return self._recall(slot)
            result = self.read_device()
            if result.active_slot != device.active_slot:
                raise CommunicationError("The active slot changed during the upload.")
            return result
        except CommunicationError as error:
            if committed:
                phase = "The file was written. A post-upload check failed."
            elif commit_started:
                phase = "The write was requested. Verify its result on the amplifier."
            else:
                phase = "The upload stopped before writing to the slot."
            raise UploadError(f"{phase}\n{error}") from error
