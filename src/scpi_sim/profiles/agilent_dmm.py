"""HP / Agilent 34401A digital multimeter.

Source: HP 34401A Multimeter User's Guide, part number 34401-90004 (February 1996), chapter 1
"Quick Start" (ranges), chapter 3 "Integration Time" (resolution table) and chapter 4 "Remote
Interface Reference".

Simulated: see ``dmm_common`` (``MEASure``/``CONFigure`` with range and resolution, ``READ?``,
``INITiate``/``FETCh?``, ``FUNCtion``/``FUNCtion?`` with a quoted answer,
``<function>:RANGe[:AUTO]``) with the 34401A's ranges: DC volts 100 mV-1000 V, DC amps
10 mA-3 A, resistance 100 ohm-100 Mohm. Resolution relative to the range from the
integration-time table: default 1 ppm (10 PLC, the guide's default integration time),
``MIN`` 0.3 ppm (100 PLC), ``MAX`` 100 ppm (0.02 PLC). ``SYSTem:ERRor?`` answers
``+0,"No error"`` for an empty queue. ``*IDN?`` as in the guide (``HEWLETT-PACKARD,34401A,0,
XX-XX-XX``; the third field is always 0).

Assumptions: the revision code is a plausible value. ``RANGe? DEF`` is not in the guide; it
answers the highest range as with the other profiles' autorange default.

Not simulated: ``CONFigure?`` (the guide gives no example of its answer, so it gives -113),
AC functions, 4-wire resistance, ratio, frequency, period, continuity, diode, ``SAMPle:COUNt``/
``TRIGger:COUNt`` above 1, trigger source and delay, ``CALCulate`` math, NPLC, ``ZERO:AUTO``,
input impedance, display and RS-232 commands, ``DATA:POINts?``.
"""

from __future__ import annotations

from ..instrument import Call, scpi
from .dmm_common import Scpi34401Style


class Agilent34401A(Scpi34401Style):
    profile = "agilent-34401a"
    description = "HP / Agilent 34401A, 6.5-digit multimeter"
    manufacturer = "HEWLETT-PACKARD"
    model = "34401A"
    serial = "0"
    firmware = "11-5-2"
    RANGES = {
        "VOLT": ("V", (0.1, 1.0, 10.0, 100.0, 1000.0)),
        "CURR": ("A", (0.01, 0.1, 1.0, 3.0)),
        "RES": ("OHM", (100.0, 1e3, 1e4, 1e5, 1e6, 1e7, 1e8)),
    }
    DEFAULT_RANGES = {"VOLT": 1000.0, "CURR": 3.0, "RES": 1e8}
    RESOLUTION = 1e-6  # 10 PLC, the default integration time
    RESOLUTION_MIN = 3e-7  # 100 PLC
    RESOLUTION_MAX = 1e-4  # 0.02 PLC

    conf_query = None  # CONFigure? answer not documented in the guide

    @scpi("SYSTem:ERRor?")
    def _syst_err(self, call: Call) -> str:
        return str(self._errors.pop(0)) if self._errors else '+0,"No error"'
