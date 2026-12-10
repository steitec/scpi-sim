"""Agilent (HP) E3631A triple-output power supply.

Source: Agilent E3631A Triple Output DC Power Supply User's Guide, part number E3631-90002,
Eighth Edition (April 2014), chapter 4 "Remote Interface Reference" (Table 4-1 "Programming
Ranges and Output Identifiers", "Using the APPLy Command", "Output Setting and Operation
Commands", "System-Related Commands").

Simulated: ``APPLy {P6V|P25V|N25V}[,<voltage>[,<current>]]`` with DEF/MIN/MAX and
``APPLy? [{P6V|P25V|N25V}]`` (quoted ``"5.000000,1.000000"``); ``INSTrument[:SELect]
{P6V|P25V|N25V}`` and ``INSTrument:NSELect {1|2|3}`` with their queries; ``[SOURce:]VOLTage``/
``CURRent`` of the selected output with MIN/MAX/DEF; ``OUTPut[:STATe]`` for all three outputs
(query 0/1); ``MEASure[:VOLTage][:DC]?`` and ``MEASure:CURRent[:DC]?`` with an optional output
name; ``SYSTem:ERRor?`` (``+0,"No error"`` when empty), ``SYSTem:VERSion?`` (1995.0);
``*IDN?`` as in the guide (``HEWLETT-PACKARD,E3631A,0,X.X-X.X-X.X``). Ranges from Table 4-1:
+6V 0-6.18 V / 0-5.15 A, +25V 0-25.75 V / 0-1.03 A, -25V 0 to -25.75 V / 0-1.03 A; *RST 0 V
and 5 A / 1 A / 1 A, outputs off. The -25V output takes and answers negative voltages
(``VOLT -5``, ``VOLT? MAX`` gives -25.75). ``*RST`` does not clear the error queue, as in
the guide.

Assumptions: numbers are answered in the SCPI NR3 form of the other Keysight profiles
(``+5.00000000E+00``): the guide shows only the ``APPLy?`` string. ``MEASure:CURRent?`` of
the -25V output answers a positive current, like its current setting. On a bench the -25V
output feeds its load like the other outputs: polarity is not modelled, a multimeter on it
reads a positive voltage. The revision code is a plausible value.

Not simulated: tracking (``OUTPut:TRACk``), coupling (``INSTrument:COUPle``), triggered levels
and the trigger system, calibration, display and RS-232 setup commands, ``*SAV``/``*RCL``.
"""

from __future__ import annotations

from ..errors import ScpiError
from ..instrument import Call, scpi
from ..instruments.psu import PowerSupply
from ..loads import Load
from ..scpi.params import parse_bool, parse_number

_NAMES = {"P6V": 1, "P25V": 2, "N25V": 3}
_NAME_OF = {number: name for name, number in _NAMES.items()}
NEGATIVE = 3  # the -25V output


class AgilentE3631A(PowerSupply):
    profile = "agilent-e3631a"
    kind = "psu"
    description = "Agilent (HP) E3631A, 6 V / 5 A + 25 V / 1 A + -25 V / 1 A"
    options: dict = {}
    manufacturer = "HEWLETT-PACKARD"
    model = "E3631A"
    serial = "0"  # guide: the third field is not used (always "0")
    firmware = "2.1-5.0-1.0"
    RESET_VOLTS = 0.0
    RESET_CURRENTS = (5.0, 1.0, 1.0)

    def __init__(self, *, load: Load | None = None, load_ohms: float | None = None, serial: str | None = None):
        super().__init__(load=load, load_ohms=load_ohms, limits=[(6.18, 5.15), (25.75, 1.03), (25.75, 1.03)],
                         serial=serial)

    def reset(self) -> None:
        super().reset()
        for channel, amps in zip(self._channels, self.RESET_CURRENTS):
            channel.amps = amps

    # --- helpers ------------------------------------------------------------------------

    def _named(self, text: str | None) -> int:
        if text is None:
            return self._selected
        name = text.strip().upper()
        if name not in _NAMES:
            raise ScpiError(-224)
        return _NAMES[name]

    def _volts_arg(self, text: str, number: int) -> float:
        """A voltage for output ``number``, stored as its magnitude."""
        maximum = self.limits[number - 1][0]
        if number == NEGATIVE:
            keyword = text.strip().upper()
            if keyword in ("MIN", "MINIMUM", "MAX", "MAXIMUM", "DEF", "DEFAULT"):
                return parse_number(keyword, "V", minimum=0.0, maximum=maximum, default=self.RESET_VOLTS) + 0.0
            return -parse_number(text, "V", minimum=-maximum, maximum=0.0, default=self.RESET_VOLTS) + 0.0
        return parse_number(text, "V", minimum=0.0, maximum=maximum, default=self.RESET_VOLTS) + 0.0

    def _amps_arg(self, text: str, number: int) -> float:
        return parse_number(text, "A", minimum=0.0, maximum=self.limits[number - 1][1],
                            default=self.RESET_CURRENTS[number - 1]) + 0.0

    @staticmethod
    def _signed(volts: float, number: int) -> float:
        return -volts + 0.0 if number == NEGATIVE else volts

    # --- APPLy ----------------------------------------------------------------------------

    @scpi("APPLy", max_args=3)
    def apply(self, call: Call) -> None:
        n = self._named(call.arg(0))
        channel = self._channels[n - 1]
        volts, amps = channel.volts, channel.amps
        if (arg := call.optional_arg(1)) is not None:
            volts = self._volts_arg(arg, n)
        if (arg := call.optional_arg(2)) is not None:
            amps = self._amps_arg(arg, n)
        self._selected = n
        channel.volts, channel.amps = volts, amps

    @scpi("APPLy?", max_args=1)
    def apply_query(self, call: Call) -> str:
        n = self._named(call.optional_arg(0))
        channel = self._channels[n - 1]
        return f'"{self._signed(channel.volts, n):.6f},{channel.amps:.6f}"'

    # --- selection ------------------------------------------------------------------------

    @scpi("INSTrument[:SELect]")
    def inst_select(self, call: Call) -> None:
        self._selected = self._named(call.arg(0))

    @scpi("INSTrument[:SELect]?")
    def inst_select_query(self, call: Call) -> str:
        return _NAME_OF[self._selected]

    @scpi("INSTrument:NSELect")
    def inst_nsel(self, call: Call) -> None:
        text = call.arg(0).strip()
        if text not in ("1", "2", "3"):
            raise ScpiError(-224)
        self._selected = int(text)

    # --- settings of the selected output ------------------------------------------------------

    @scpi("[SOURce:]VOLTage[:LEVel][:IMMediate][:AMPLitude]")
    def volt(self, call: Call) -> None:
        self._channels[self._selected - 1].volts = self._volts_arg(call.arg(0), self._selected)

    @scpi("[SOURce:]VOLTage[:LEVel][:IMMediate][:AMPLitude]?", max_args=1)
    def volt_query(self, call: Call) -> float:
        n = self._selected
        value = self._limit_query(call, self._channels[n - 1].volts, self.limits[n - 1][0], self.RESET_VOLTS)
        return self._signed(value, n)

    @scpi("[SOURce:]CURRent[:LEVel][:IMMediate][:AMPLitude]")
    def curr(self, call: Call) -> None:
        self._channels[self._selected - 1].amps = self._amps_arg(call.arg(0), self._selected)

    @scpi("[SOURce:]CURRent[:LEVel][:IMMediate][:AMPLitude]?", max_args=1)
    def curr_query(self, call: Call) -> float:
        n = self._selected
        return self._limit_query(call, self._channels[n - 1].amps, self.limits[n - 1][1], self.RESET_CURRENTS[n - 1])

    # --- outputs and measurements -------------------------------------------------------------

    @scpi("OUTPut[:STATe]")
    def outp(self, call: Call) -> None:
        on = parse_bool(call.arg(0))
        for channel in self._channels:
            channel.output = on

    @scpi("OUTPut[:STATe]?")
    def outp_query(self, call: Call) -> bool:
        return self._channels[0].output

    @scpi("MEASure[:VOLTage][:DC]?", max_args=1)
    def meas_volt(self, call: Call) -> float:
        n = self._named(call.optional_arg(0))
        return self._signed(self.output(n)[0], n)

    @scpi("MEASure:CURRent[:DC]?", max_args=1)
    def meas_curr(self, call: Call) -> float:
        return self.output(self._named(call.optional_arg(0)))[1]

    # --- system -------------------------------------------------------------------------------

    @scpi("SYSTem:ERRor?")
    def _syst_err(self, call: Call) -> str:
        return str(self._errors.pop(0)) if self._errors else '+0,"No error"'

    @scpi("SYSTem:VERSion?")
    def _syst_version(self, call: Call) -> str:
        return "1995.0"

    # generic commands the guide does not have: -113
    outp_mode = None
    _syst_err_count = None
