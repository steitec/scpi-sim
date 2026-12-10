"""Keysight (Agilent) InfiniiVision DSO-X 2024A oscilloscope.

Source: Programmer's Guide for InfiniiVision 2000 X-Series Oscilloscopes, October 2014
(chapters ":WAVeform Commands", ":MEASure Commands", ":TRIGger Commands"). ``*IDN?`` starts
with ``AGILENT TECHNOLOGIES`` as in that edition.

Simulated: see ``scpi_sim.instruments.scope.Oscilloscope``: ``:RUN``, ``:STOP``, ``:SINGle``,
``:DIGitize``, ``:AUToscale``, ``:TER?``, ``:OPERegister:CONDition?``, ``:CHANnel<n>`` scale,
range, offset, display, coupling, probe; ``:TIMebase`` scale, range, position;
``:TRIGger[:EDGE]`` level, source, slope; ``:TRIGger:SWEep``, ``:TRIGger:FORCe``;
``:ACQuire:SRATe?``, ``:ACQuire:POINts?``; ``:WAVeform`` source, format (BYTE, WORD, ASCii),
byte order, unsigned, points and points mode, preamble, data and the X/Y queries;
``:MEASure`` source and the common voltage and time items. As in the guide: 0x00 is reserved
for holes, 0x01 and 0xFF mean clipped, Y reference 128 (BYTE) and 32768 (WORD), up to 100000
raw points, only on a stopped scope; a measurement without a result answers 9.9E+37. An 8-bit
converter means WORD data carries 8 significant bits.

Assumptions: the *RST defaults of the waveform settings (BYTE, 1000 points, NORMal), the serial
number and firmware are plausible values; 2 GSa/s divided by the channels sharing a converter.

Not simulated: bandwidth limits, MATH/FFT, digital channels, serial decode, zoom window, mask
tests, segmented memory, peak detect and averaging, ``:SAVE``, the rest of the event registers.
"""

from __future__ import annotations

from ..instruments.scope import Oscilloscope, signals_option
from ..options import real, whole


class KeysightDsox2024a(Oscilloscope):
    profile = "keysight-dsox2024a"
    description = "Keysight InfiniiVision DSO-X 2024A, 4 x 200 MHz oscilloscope"
    options: dict = {"signals": signals_option, "noise": real(low=0), "seed": whole(0)}
    manufacturer = "AGILENT TECHNOLOGIES"
    model = "DSO-X 2024A"
    serial = "MY54100001"
    firmware = "02.43.00"
    ERROR_QUEUE_SIZE = 30
    MAX_DEPTH = 100_000
    VOLTS_MIN = 1e-3
    VOLTS_MAX = 5.0

    def __init__(self, **kwargs):
        super().__init__(channels=4, **kwargs)


class KeysightDsox1102g(Oscilloscope):
    """Keysight InfiniiVision DSOX1102G oscilloscope.

    Source: Keysight InfiniiVision 1000 X-Series Oscilloscopes Programmer's Guide, version
    01.20.0000 (2019): Table 1 (models: 2 channels, 2 GSa/s, 1 Mpts), ``*IDN?`` (manufacturer
    ``KEYSIGHT TECHNOLOGIES``, software revision X.XX.XX), ``:CHANnel<n>:RANGe`` (8 mV to 40 V
    full scale with a 1:1 probe), ``:WAVeform:POINts`` (up to 1000000 raw points), ``:WAVeform:
    POINts:MODE`` (62,500-point measurement record) and the 30-entry error queue.

    Simulated: the same command set as ``keysight-dsox2024a`` (every command and measurement
    of the generic oscilloscope appears in the 1000 X-Series guide), with two channels.

    Assumptions: 2 GSa/s and 1 Mpts are shared by the channels that are on (one channel: full
    rate and depth); the time base limits of the 2000 X-Series profile; serial number and
    software revision are plausible values.

    Not simulated: the built-in waveform generator (``:WGEN``), mask and limit tests,
    segmented memory, serial decode, FFT/MATH, zoom window, peak detect and averaging, ``:SAVE``.
    """

    profile = "keysight-dsox1102g"
    description = "Keysight InfiniiVision DSOX1102G, 2 x 70 MHz oscilloscope"
    options: dict = {"signals": signals_option, "noise": real(low=0), "seed": whole(0)}
    manufacturer = "KEYSIGHT TECHNOLOGIES"
    model = "DSOX1102G"
    serial = "CN57010001"
    firmware = "01.20.00"
    ERROR_QUEUE_SIZE = 30
    MAX_RATE = 2e9
    MAX_DEPTH = 1_000_000
    VOLTS_MIN = 1e-3
    VOLTS_MAX = 5.0

    def __init__(self, **kwargs):
        super().__init__(channels=2, **kwargs)
