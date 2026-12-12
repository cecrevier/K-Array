"""EQS file codec and calculated response of recognized DSP sections."""

from __future__ import annotations

import cmath
from dataclasses import dataclass, replace
import json
import math
from pathlib import Path
import re

WORD_COUNT = 195
SCALE = 1 << 20
SAMPLE_RATE = 48_000
PATHS = (tuple(range(0, 35, 5)) + (70, 75), tuple(range(35, 70, 5)) + (80, 85))
# KA10-10: two stereo paths and a shared EQ for the summed output pair.
SUMMED_PATH = (90, 95, 100, 105)
FOUR_OUTPUT_PATHS = (*PATHS, SUMMED_PATH, SUMMED_PATH)
INDEPENDENT_PATHS = (*PATHS, *(tuple(offset + WORD_COUNT for offset in path) for path in PATHS))
PROJECT_SUFFIX = ".kadsp"
PROJECT_FORMAT = "ka-dsp-four-channel-v1"
PROJECT_LIMIT = 16_384
KA10_10_FILENAME = re.compile(r"(?:ka10-10-.+|o[cde](?:flat|[kmp][\w+.-]+)[\w+.-]*)", re.IGNORECASE)
PEAK = "Parametric"
HIGH_PASS = "High-pass"
LOW_PASS = "Low-pass"
LOW_SHELF = "Low shelf"
HIGH_SHELF = "High shelf"
NOTCH = "Notch"
GAIN = "Gain"
NEUTRAL = "Flat"
KINDS = (PEAK, HIGH_PASS, LOW_PASS, LOW_SHELF, HIGH_SHELF, NOTCH, GAIN, NEUTRAL)
FREQUENCY_KINDS = KINDS[:6]
GAIN_KINDS = (PEAK, LOW_SHELF, HIGH_SHELF, GAIN)
WIDTH_KINDS = (PEAK, HIGH_PASS, LOW_PASS, NOTCH)
BUTTERWORTH = "Butterworth 12 dB/oct"
BESSEL = "Bessel 12 dB/oct"
LINKWITZ_RILEY = "Linkwitz-Riley 24 dB/oct"
HEX_BYTE = re.compile(rb"[ 0-9A-Fa-f][0-9A-Fa-f]")
Coefficients = tuple[float, float, float, float, float]


def is_ka10_10_file(path: Path) -> bool:
    # The EQS bytes do not encode the amplifier model.
    if path.stem.casefold().startswith(("ch1-2-", "ch3-4-")):
        return False
    return ("ka10-10" in (folder.casefold() for folder in path.parts[:-1])
            or KA10_10_FILENAME.fullmatch(path.stem) is not None)


def signed(word: int) -> int:
    return word - (1 << 24) if word & (1 << 23) else word


def coefficients_are_stable(coefficients: Coefficients) -> bool:
    _, _, _, a1, a2 = coefficients
    discriminant = cmath.sqrt(a1 * a1 + 4 * a2)
    return max(abs((a1 + discriminant) / 2), abs((a1 - discriminant) / 2)) < 1


def bandwidth_for_q(frequency: float, q: float) -> float:
    omega = 2 * math.pi * frequency / SAMPLE_RATE
    return 2 / math.log(2) * math.sin(omega) / omega * math.asinh(1 / (2 * q))


def q_for_bandwidth(frequency: float, bandwidth: float) -> float:
    if not 1 <= frequency < SAMPLE_RATE / 2:
        raise ValueError("DSP frequency must be at least 1 Hz and below 24,000 Hz.")
    if not math.isfinite(bandwidth) or not 0 < bandwidth <= 8:
        raise ValueError("Enter a bandwidth between 0 and 8 octaves, excluding 0.")
    omega = 2 * math.pi * frequency / SAMPLE_RATE
    argument = math.log(2) / 2 * bandwidth * omega / math.sin(omega)
    if not math.asinh(1 / 40) <= argument <= math.asinh(5):
        raise ValueError("This bandwidth gives a Q outside the range of 0.1 to 20.")
    return 1 / (2 * math.sinh(argument))


def design_filter(kind: str, frequency: float, gain: float, q: float) -> Coefficients:
    if kind == NEUTRAL:
        return (1., 0., 0., 0., 0.)
    if not math.isfinite(gain) or not -48 <= gain <= 12:
        raise ValueError("Gain must be between −48 and +12 dB.")
    if kind == GAIN:
        return (10 ** (gain / 20), 0., 0., 0., 0.)
    if not 1 <= frequency < SAMPLE_RATE / 2:
        raise ValueError("DSP frequency must be at least 1 Hz and below 24,000 Hz.")
    if not math.isfinite(q) or not 0.1 <= q <= 20:
        raise ValueError("Q must be between 0.1 and 20.")
    omega = 2 * math.pi * frequency / SAMPLE_RATE
    cosine = math.cos(omega)
    alpha = math.sin(omega) / (2 * q)
    if kind == PEAK:
        amplitude = 10 ** (gain / 40)
        a0 = 1 + alpha / amplitude
        return (
            (1 + alpha * amplitude) / a0, -2 * cosine / a0,
            (1 - alpha * amplitude) / a0, 2 * cosine / a0,
            -(1 - alpha / amplitude) / a0,
        )
    if kind in (LOW_SHELF, HIGH_SHELF):
        amplitude = 10 ** (gain / 40)
        total, difference = amplitude + 1, amplitude - 1
        edge = math.sqrt(2 * amplitude) * math.sin(omega)
        if kind == LOW_SHELF:
            b0 = amplitude * (total - difference * cosine + edge)
            b1 = 2 * amplitude * (difference - total * cosine)
            b2 = amplitude * (total - difference * cosine - edge)
            a0 = total + difference * cosine + edge
            a1 = 2 * (difference + total * cosine)
            a2 = -(total + difference * cosine - edge)
        else:
            b0 = amplitude * (total + difference * cosine + edge)
            b1 = -2 * amplitude * (difference + total * cosine)
            b2 = amplitude * (total + difference * cosine - edge)
            a0 = total - difference * cosine + edge
            a1 = -2 * (difference - total * cosine)
            a2 = -(total - difference * cosine - edge)
        return b0 / a0, b1 / a0, b2 / a0, a1 / a0, a2 / a0
    a0 = 1 + alpha
    if kind == HIGH_PASS:
        b0 = (1 + cosine) / (2 * a0)
        return b0, -2 * b0, b0, 2 * cosine / a0, -(1 - alpha) / a0
    if kind == LOW_PASS:
        b0 = (1 - cosine) / (2 * a0)
        return b0, 2 * b0, b0, 2 * cosine / a0, -(1 - alpha) / a0
    if kind == NOTCH:
        return 1 / a0, -2 * cosine / a0, 1 / a0, 2 * cosine / a0, -(1 - alpha) / a0
    raise ValueError("Unknown filter type.")


@dataclass(frozen=True)
class Filter:
    kind: str
    frequency: float = 1000.
    gain: float = 0.
    q: float = .70710678
    scale: float = 1.

    def coefficients(self) -> Coefficients:
        b0, b1, b2, a1, a2 = design_filter(self.kind, self.frequency, self.gain, self.q)
        return b0 * self.scale, b1 * self.scale, b2 * self.scale, a1, a2


def crossover(kind: str, family: str, frequency: float) -> tuple[Filter, ...]:
    if kind not in (HIGH_PASS, LOW_PASS) or family not in (BUTTERWORTH, BESSEL, LINKWITZ_RILEY):
        raise ValueError("Unknown crossover type.")
    if not math.isfinite(frequency) or not 10 <= frequency <= 20_000:
        raise ValueError("Crossover frequency must be between 10 and 20,000 Hz.")
    if family == BESSEL:
        # Set the −3 dB point after the bilinear transform.
        ratio = math.sqrt((math.sqrt(5) - 1) / 2)
        natural = math.tan(math.pi * frequency / SAMPLE_RATE)
        natural = natural * ratio if kind == HIGH_PASS else natural / ratio
        frequency = math.atan(natural) * SAMPLE_RATE / math.pi
        return (Filter(kind, frequency, q=1 / math.sqrt(3)),)
    stage = Filter(kind, frequency, q=1 / math.sqrt(2))
    return (stage, stage) if family == LINKWITZ_RILEY else (stage,)


def identify_filter(coefficients: Coefficients) -> Filter | None:
    """Recognize a standard filter when it reproduces all five coefficients."""
    b0, b1, b2, a1, a2 = coefficients
    tolerance = 5 / SCALE

    def matches(candidate: Filter) -> bool:
        try:
            return all(abs(old - new) <= tolerance
                       for old, new in zip(coefficients, candidate.coefficients()))
        except ValueError:
            return False

    if coefficients == (1., 0., 0., 0., 0.):
        return Filter(NEUTRAL)
    if b0 > 0 and (b1, b2, a1, a2) == (0., 0., 0., 0.):
        candidate = Filter(GAIN, gain=20 * math.log10(b0))
        return candidate if matches(candidate) else None
    if not -1 < a2 < 1:
        return None

    feedback = a1 / (1 - a2)
    if not -1 < feedback < 1:
        return None
    angle = math.acos(feedback)
    frequency = angle * SAMPLE_RATE / (2 * math.pi)
    q = math.sin(angle) * (1 - a2) / (2 * (1 + a2))
    if b0 > 0 and abs(b0 - b2) <= tolerance and abs(abs(b1) - 2 * b0) <= 2 * tolerance:
        kind = HIGH_PASS if b1 < 0 else LOW_PASS
        base = (1 + feedback if kind == HIGH_PASS else 1 - feedback) * (1 - a2)
        candidate = Filter(kind, frequency, q=q, scale=(b0 + b2 + abs(b1)) / base)
        if matches(candidate):
            return candidate

    ratio = (b0 - b2) / (1 + a2)
    if abs(b1 + a1) <= tolerance and ratio > 0:
        candidate = Filter(PEAK, frequency, 20 * math.log10(ratio), q / math.sqrt(ratio))
        if matches(candidate):
            return candidate
    candidate = Filter(NOTCH, frequency, q=q)
    if matches(candidate):
        return candidate

    for kind, side in ((LOW_SHELF, -1), (HIGH_SHELF, 1)):
        endpoint_denominator = 1 + side * a1 - a2
        endpoint_numerator = b0 - side * b1 + b2
        amplitudes = [ratio]
        if endpoint_denominator > 1e-5 and endpoint_numerator > 0:
            amplitudes.insert(0, math.sqrt(endpoint_numerator / endpoint_denominator))
        for amplitude in amplitudes:
            if amplitude <= 0:
                continue
            total, difference = amplitude + 1, side * (amplitude - 1)
            cosine = (feedback * total + difference) / (total + feedback * difference)
            if -1 < cosine < 1:
                candidate = Filter(kind, math.acos(cosine) * SAMPLE_RATE / (2 * math.pi),
                                   40 * math.log10(amplitude))
                if matches(candidate):
                    return candidate
    return None


@dataclass(frozen=True)
class Preset:
    words: tuple[int, ...]
    four_outputs: bool = False

    def __post_init__(self) -> None:
        if len(self.words) != WORD_COUNT and not (self.four_outputs and self.is_project):
            raise ValueError("An EQS requires 195 words and a four-channel project requires two EQS files.")
        if any(type(word) is not int or not 0 <= word < (1 << 24) for word in self.words):
            raise ValueError("DSP words must be 24-bit integers.")

    @classmethod
    def from_bytes(cls, content: bytes, *, four_outputs: bool = False) -> Preset:
        if len(content) > 4096:
            raise ValueError("This file is too large for this EQS format.")
        rows = content.splitlines()
        if len(rows) != WORD_COUNT:
            raise ValueError(f"Expected 195 DSP words and found {len(rows)}.")
        words = []
        for index, row in enumerate(rows, 1):
            fields = row.rstrip(b'\t').split(b'\t')
            if len(fields) != 3 or any(not HEX_BYTE.fullmatch(field) for field in fields):
                raise ValueError(f"Invalid DSP word at line {index}.")
            words.append(int.from_bytes(bytes(int(field, 16) for field in fields), "big"))
        return cls(tuple(words), four_outputs=four_outputs)

    @classmethod
    def load(cls, path: Path, *, four_outputs: bool | None = None) -> Preset:
        if four_outputs is None:
            four_outputs = is_ka10_10_file(path)
        with path.open("rb") as source:
            return cls.from_bytes(source.read(4097), four_outputs=four_outputs)

    @classmethod
    def from_pair(cls, first: Preset, second: Preset) -> Preset:
        if first.four_outputs or second.four_outputs:
            raise ValueError("Select two two-channel EQS files for an independent four-channel project.")
        return cls(first.words + second.words, four_outputs=True)

    @classmethod
    def load_project(cls, path: Path) -> Preset:
        with path.open("rb") as source:
            content = source.read(PROJECT_LIMIT + 1)
        if len(content) > PROJECT_LIMIT:
            raise ValueError("This file is too large for a four-channel project.")
        document = json.loads(content)
        if not isinstance(document, dict) or document.get("format") != PROJECT_FORMAT:
            raise ValueError("This file is not a KA-DSP four-channel project.")
        first = document.get("channels_1_2")
        second = document.get("channels_3_4")
        if not all(isinstance(group, list) for group in (first, second)):
            raise ValueError("The project requires two groups of DSP words.")
        return cls.from_pair(cls(tuple(first)), cls(tuple(second)))

    @property
    def is_project(self) -> bool:
        return len(self.words) == WORD_COUNT * 2

    @property
    def has_shared_outputs(self) -> bool:
        return self.four_outputs and not self.is_project

    def export_pair(self, pair: int) -> Preset:
        if not (self.is_project and pair in (0, 1)):
            raise ValueError("Select channels 1 & 2 or 3 & 4 from a four-channel project.")
        start = pair * WORD_COUNT
        return Preset(self.words[start:start + WORD_COUNT])

    def project_bytes(self) -> bytes:
        document = {
            "format": PROJECT_FORMAT,
            "channels_1_2": self.export_pair(0).words,
            "channels_3_4": self.export_pair(1).words,
        }
        return (json.dumps(document, separators=(",", ":")) + "\n").encode("ascii")

    @property
    def paths(self) -> tuple[tuple[int, ...], ...]:
        if self.is_project:
            return INDEPENDENT_PATHS
        return FOUR_OUTPUT_PATHS if self.four_outputs else PATHS

    def edit_paths(self, path: int, linked: bool) -> tuple[int, ...]:
        companion = path ^ 1
        if linked or self.paths[path] == self.paths[companion]:
            return path, companion
        return (path,)

    def to_bytes(self) -> bytes:
        if self.is_project:
            raise ValueError("Export a stereo pair to save a four-channel project's EQS data.")
        rows = []
        for word in self.words:
            rows.append("".join(f"{byte:2X}\t" for byte in word.to_bytes(3, "big")))
        return "\r\n".join(rows).encode("ascii")

    def section(self, offset: int) -> Coefficients:
        values = [signed(word) / SCALE for word in self.words[offset:offset + 5]]
        return values[0], values[1], values[2], values[3], values[4]

    def copy_path(self, source: int, destination: int) -> Preset:
        paths = self.paths
        if not (0 <= source < len(paths) and 0 <= destination < len(paths)):
            raise ValueError("Unknown DSP channel.")
        if len(paths[source]) != len(paths[destination]):
            raise ValueError("These outputs have different numbers of EQ sections.")
        if paths[source] == paths[destination]:
            return self
        words = list(self.words)
        for start, target in zip(paths[source], paths[destination]):
            words[target:target + 5] = self.words[start:start + 5]
        return replace(self, words=tuple(words))

    def edit(self, path: int, band: int, coefficients: Coefficients,
             both_paths: bool = False) -> Preset:
        paths = self.paths
        if not (0 <= path < len(paths) and 0 <= band < len(paths[path])):
            raise ValueError("Unknown DSP section.")
        quantized = [round(value * SCALE) for value in coefficients]
        if any(not -(1 << 23) <= w < (1 << 23) for w in quantized):
            raise ValueError("The filter exceeds the DSP's 24-bit range.")
        words = list(self.words)
        offsets = {paths[channel][band] for channel in self.edit_paths(path, both_paths)}
        for offset in offsets:
            words[offset:offset + 5] = [word & 0xFFFFFF for word in quantized]
        preset = replace(self, words=tuple(words))
        if not coefficients_are_stable(preset.section(paths[path][band])):
            raise ValueError("The filter is unstable after quantization.")
        return preset

    def curve(self, path: int, frequencies: list[float]) -> list[float]:
        sections = [self.section(offset) for offset in self.paths[path]]
        result = []
        for frequency in frequencies:
            z = cmath.exp(-2j * math.pi * frequency / SAMPLE_RATE)
            z2 = z * z
            magnitude = 1.0
            for b0, b1, b2, a1, a2 in sections:
                denominator = abs(1 - a1 * z - a2 * z2)
                magnitude *= abs(b0 + b1 * z + b2 * z2) / max(denominator, 1e-12)
            result.append(20 * math.log10(max(magnitude, 1e-8)))
        return result

    def packets(self) -> list[bytes]:
        if self.is_project:
            raise ValueError("Export a stereo pair before transferring EQS data.")
        words = [f"{word:06X}" for word in self.words]
        return [
            (("U040" if index == 64 else f"{index:04X}")
             + "".join(words[index * 3:index * 3 + 3])).encode("ascii")
            for index in range(65)
        ]
