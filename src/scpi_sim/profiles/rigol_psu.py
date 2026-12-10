"""Rigol DP832 triple-output power supply.

Source: RIGOL Programming Guide, DP800 Series Programmable Linear DC Power Supply,
publication number PGH03102-1110 (March 2013), chapter 2 "Command System" (``:APPLy``,
IEEE 488.2 common commands, ``:INSTrument``, ``:MEASure``, ``:OUTPut``, ``:SOURce``,
``:SYSTem:ERRor?``), chapter 3 example "CV Output" and appendix B "Factory Setting".

Simulated: ``:APPLy {CH1|CH2|CH3}[,<volt>[,<curr>]]`` and ``:APPLy? {CH1|CH2|CH3}[,CURRent|
VOLTage]`` (``CH1,5.000,1.0000``); ``:INSTrument[:SELEct]`` (query: ``CH1:30V/3A``) and
``:INSTrument:NSELect``; ``[:SOURce[n]]:VOLTage``/``CURRent`` with MIN/MAX and their
``:PROTection[:LEVel]`` and ``:PROTection:STATe``; ``:OUTPut[:STATe] [{CH1|CH2|CH3},]{ON|OFF}``
(query: ON/OFF), ``:OUTPut:MODE?`` (CV/CC/UR), ``:OUTPut:OVP``/``OCP`` state, value, ``QUES?``
and ``CLEAR``; ``:MEASure[:VOLTage][:DC]?``, ``:MEASure:CURRent[:DC]?``, ``:MEASure:POWEr[:DC]?``
and ``:MEASure:ALL[:DC]?`` (``5.0000,1.0000,5.000``); ``*RST`` (factory settings, clears the
error queue). Numbers have the decimals of the guide's return-format examples: set voltage
three (``8.500``), set current four (``1.5000``), measured voltage and current four, power three.
Programming ranges from the ``:APPLy`` table: CH1 and CH2 0-32 V / 0-3.2 A, CH3 0-5.3 V /
0-3.2 A; *RST 0 V / 3 A. OVP/OCP limits after *RST from appendix B: 33 V / 3.3 A (CH3: 5.5 V /
3.3 A), both off. An enabled protection switches the output off as soon as the output voltage
or current exceeds its limit; ``QUES?`` then answers YES until ``CLEAR``.

Assumptions: ``:OUTPut:MODE?`` of a switched-off output answers CV (the guide lists only CV, CC
and UR); the serial number and firmware are plausible values in the guide's *IDN? format.

Not simulated: tracking (``:OUTPut:TRACk``), timer, delayer, analyzer, monitor, recorder,
triggers, memory (``*SAV``/``*RCL``), display and system setup commands, ``*TST?``. The IEEE
488.2 common commands the guide does not list (``*CLS``, ``*OPC?``, ``*ESR?``, ``*STB?`` ...)
give -113.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..errors import ScpiError
from ..instrument import Call, scpi
from ..instruments.psu import PowerSupply
from ..loads import Load
from ..scpi.params import parse_bool, parse_number

_NAMES = {"CH1": 1, "CH2": 2, "CH3": 3}
_RATINGS = {1: "30V/3A", 2: "30V/3A", 3: "5V/3A"}


@dataclass
class _Protection:
    volts: float
    amps: float
    ovp: bool = False
    ocp: bool = False
    ovp_tripped: bool = False
    ocp_tripped: bool = False


class RigolDp832(PowerSupply):
    profile = "rigol-dp832"
    kind = "psu"
    description = "Rigol DP832, 2 x 30 V / 3 A + 5 V / 3 A"
    options: dict = {}
    manufacturer = "RIGOL TECHNOLOGIES"
    model = "DP832"
    serial = "DP8C000001"
    firmware = "00.01.14"
    RESET_VOLTS = 0.0
    RESET_AMPS = 3.0
    PROTECTION_LIMITS = ((33.0, 3.3), (33.0, 3.3), (5.5, 3.3))  # appendix B: OVP/OCP after *RST

    def __init__(self, *, load: Load | None = None, load_ohms: float | None = None, serial: str | None = None):
        super().__init__(load=load, load_ohms=load_ohms, limits=[(32.0, 3.2), (32.0, 3.2), (5.3, 3.2)],
                         serial=serial)

    def reset(self) -> None:
        super().reset()
        self._protection = [_Protection(volts, amps) for volts, amps in self.PROTECTION_LIMITS]

    def output(self, number: int) -> tuple[float, float, str]:
        volts, amps, mode = super().output(number)
        protection = self._protection[number - 1]
        if mode != "OFF":
            if protection.ovp and volts > protection.volts:
                protection.ovp_tripped = True
            elif protection.ocp and amps > protection.amps:
                protection.ocp_tripped = True
            else:
                return volts, amps, mode
            self._channels[number - 1].output = False
            return 0.0, 0.0, "OFF"
        return volts, amps, mode

    # --- helpers ------------------------------------------------------------------------

    def _named(self, text: str | None) -> int:
        """A channel given as CH1/CH2/CH3, or the selected one when ``text`` is None."""
        if text is None:
            return self._selected
        name = text.strip().upper()
        if name not in _NAMES:
            raise ScpiError(-224)
        return _NAMES[name]

    def _level(self, text: str, unit: str, maximum: float) -> float:
        return parse_number(text, unit, minimum=0.0, maximum=maximum, default=0.0) + 0.0

    @staticmethod
    def _three(value: float) -> str:
        return f"{value:.3f}"

    @staticmethod
    def _four(value: float) -> str:
        return f"{value:.4f}"

    # --- IEEE 488.2 ---------------------------------------------------------------------

    @scpi("*RST", max_args=0)
    def _rst(self, call: Call) -> None:
        self.reset()
        self._errors.clear()  # guide: *RST clears the error queue

    # the guide lists only *IDN?, *RCL, *RST, *SAV and *TST?
    _cls = _esr_query = _ese_set = _ese_query = _sre_set = _sre_query = None
    _stb = _opc = _opc_query = _wai = _tst = None

    # --- APPLy ----------------------------------------------------------------------------

    @scpi("APPLy", max_args=3)
    def apply(self, call: Call) -> None:
        n = self._named(call.arg(0))
        channel = self._channels[n - 1]
        max_volts, max_amps = self.limits[n - 1]
        volts, amps = channel.volts, channel.amps
        if (arg := call.optional_arg(1)) is not None:
            volts = self._level(arg, "V", max_volts)
        if (arg := call.optional_arg(2)) is not None:
            amps = self._level(arg, "A", max_amps)
        self._selected = n
        channel.volts, channel.amps = volts, amps

    @scpi("APPLy?", max_args=2)
    def apply_query(self, call: Call) -> str:
        n = self._named(call.arg(0))
        channel = self._channels[n - 1]
        what = call.optional_arg(1)
        if what is None:
            return f"CH{n},{self._three(channel.volts)},{self._four(channel.amps)}"
        what = what.strip().upper()
        if what in ("VOLT", "VOLTAGE"):
            return self._three(channel.volts)
        if what in ("CURR", "CURRENT"):
            return self._four(channel.amps)
        raise ScpiError(-224)

    # --- INSTrument -----------------------------------------------------------------------

    @scpi("INSTrument[:SELEct]")
    def inst_select(self, call: Call) -> None:
        self._selected = self._named(call.arg(0))

    @scpi("INSTrument[:SELEct]?")
    def inst_select_query(self, call: Call) -> str:
        return f"CH{self._selected}:{_RATINGS[self._selected]}"

    @scpi("INSTrument:NSELect")
    def inst_nsel(self, call: Call) -> None:
        text = call.arg(0).strip()
        if text not in ("1", "2", "3"):
            raise ScpiError(-224)
        self._selected = int(text)

    # --- SOURce -----------------------------------------------------------------------------

    @scpi("[SOURce#:]VOLTage[:LEVel][:IMMediate][:AMPLitude]?", max_args=1)
    def volt_query(self, call: Call) -> str:
        return self._three(super().volt_query(call))

    @scpi("[SOURce#:]CURRent[:LEVel][:IMMediate][:AMPLitude]?", max_args=1)
    def curr_query(self, call: Call) -> str:
        return self._four(super().curr_query(call))

    def _protection_of(self, suffix: int | None) -> tuple[int, _Protection]:
        number = self._number(suffix)
        return number, self._protection[number - 1]

    def _limit_arg(self, text: str, index: int, number: int) -> float:
        unit, maximum = ("A", self.PROTECTION_LIMITS[number - 1][1]) if index else \
            ("V", self.PROTECTION_LIMITS[number - 1][0])
        return parse_number(text, unit, minimum=0.0, maximum=maximum, default=maximum) + 0.0

    def _limit_answer(self, call: Call, index: int, number: int, setting: float, first: int = 0) -> str:
        maximum = self.PROTECTION_LIMITS[number - 1][index]
        arg = call.optional_arg(first)
        if arg is not None:
            keyword = arg.strip().upper()
            if keyword in ("MIN", "MINIMUM"):
                setting = 0.0
            elif keyword in ("MAX", "MAXIMUM"):
                setting = maximum
            else:
                raise ScpiError(-224)
        return self._four(setting) if index else self._three(setting)

    @scpi("[SOURce#:]VOLTage:PROTection[:LEVel]")
    def volt_prot(self, call: Call) -> None:
        number, protection = self._protection_of(call.suffixes[0])
        protection.volts = self._limit_arg(call.arg(0), 0, number)

    @scpi("[SOURce#:]VOLTage:PROTection[:LEVel]?", max_args=1)
    def volt_prot_query(self, call: Call) -> str:
        number, protection = self._protection_of(call.suffixes[0])
        return self._limit_answer(call, 0, number, protection.volts)

    @scpi("[SOURce#:]VOLTage:PROTection:STATe")
    def volt_prot_state(self, call: Call) -> None:
        self._protection_of(call.suffixes[0])[1].ovp = parse_bool(call.arg(0))

    @scpi("[SOURce#:]VOLTage:PROTection:STATe?")
    def volt_prot_state_query(self, call: Call) -> str:
        return "ON" if self._protection_of(call.suffixes[0])[1].ovp else "OFF"

    @scpi("[SOURce#:]CURRent:PROTection[:LEVel]")
    def curr_prot(self, call: Call) -> None:
        number, protection = self._protection_of(call.suffixes[0])
        protection.amps = self._limit_arg(call.arg(0), 1, number)

    @scpi("[SOURce#:]CURRent:PROTection[:LEVel]?", max_args=1)
    def curr_prot_query(self, call: Call) -> str:
        number, protection = self._protection_of(call.suffixes[0])
        return self._limit_answer(call, 1, number, protection.amps)

    @scpi("[SOURce#:]CURRent:PROTection:STATe")
    def curr_prot_state(self, call: Call) -> None:
        self._protection_of(call.suffixes[0])[1].ocp = parse_bool(call.arg(0))

    @scpi("[SOURce#:]CURRent:PROTection:STATe?")
    def curr_prot_state_query(self, call: Call) -> str:
        return "ON" if self._protection_of(call.suffixes[0])[1].ocp else "OFF"

    # --- OUTPut -------------------------------------------------------------------------------

    @scpi("OUTPut[:STATe]", max_args=2)
    def outp(self, call: Call) -> None:
        if len(call.args) == 2:
            number, state = self._named(call.arg(0)), call.arg(1)
        else:
            number, state = self._selected, call.arg(0)
        on = parse_bool(state)
        self._channels[number - 1].output = on
        if on:
            self.output(number)  # an enabled protection trips at once

    @scpi("OUTPut[:STATe]?", max_args=1)
    def outp_query(self, call: Call) -> str:
        number = self._named(call.optional_arg(0))
        self.output(number)
        return "ON" if self._channels[number - 1].output else "OFF"

    @scpi("OUTPut:MODE?", max_args=1)
    def outp_mode(self, call: Call) -> str:
        mode = self.output(self._named(call.arg(0)))[2]
        return "CV" if mode == "OFF" else mode

    def _prot_set(self, call: Call, attribute: str) -> None:
        protection = self._protection[self._named(call.arg(0)) - 1]
        setattr(protection, attribute, parse_bool(call.arg(1)))

    @scpi("OUTPut:OVP[:STATe]", max_args=2)
    def outp_ovp(self, call: Call) -> None:
        self._prot_set(call, "ovp")

    @scpi("OUTPut:OVP[:STATe]?", max_args=1)
    def outp_ovp_query(self, call: Call) -> str:
        return "ON" if self._protection[self._named(call.arg(0)) - 1].ovp else "OFF"

    @scpi("OUTPut:OCP[:STATe]", max_args=2)
    def outp_ocp(self, call: Call) -> None:
        self._prot_set(call, "ocp")

    @scpi("OUTPut:OCP[:STATe]?", max_args=1)
    def outp_ocp_query(self, call: Call) -> str:
        return "ON" if self._protection[self._named(call.arg(0)) - 1].ocp else "OFF"

    @scpi("OUTPut:OVP:VALue", max_args=2)
    def outp_ovp_value(self, call: Call) -> None:
        number = self._named(call.arg(0))
        self._protection[number - 1].volts = self._limit_arg(call.arg(1), 0, number)

    @scpi("OUTPut:OVP:VALue?", max_args=2)
    def outp_ovp_value_query(self, call: Call) -> str:
        number = self._named(call.arg(0))
        return self._limit_answer(call, 0, number, self._protection[number - 1].volts, first=1)

    @scpi("OUTPut:OCP:VALue", max_args=2)
    def outp_ocp_value(self, call: Call) -> None:
        number = self._named(call.arg(0))
        self._protection[number - 1].amps = self._limit_arg(call.arg(1), 1, number)

    @scpi("OUTPut:OCP:VALue?", max_args=2)
    def outp_ocp_value_query(self, call: Call) -> str:
        number = self._named(call.arg(0))
        return self._limit_answer(call, 1, number, self._protection[number - 1].amps, first=1)

    @scpi("OUTPut:OVP:QUES?", max_args=1)
    def outp_ovp_ques(self, call: Call) -> str:
        number = self._named(call.arg(0))
        self.output(number)
        return "YES" if self._protection[number - 1].ovp_tripped else "NO"

    @scpi("OUTPut:OCP:QUES?", max_args=1)
    def outp_ocp_ques(self, call: Call) -> str:
        number = self._named(call.arg(0))
        self.output(number)
        return "YES" if self._protection[number - 1].ocp_tripped else "NO"

    @scpi("OUTPut:OVP:CLEAR", max_args=1)
    def outp_ovp_clear(self, call: Call) -> None:
        self._protection[self._named(call.arg(0)) - 1].ovp_tripped = False

    @scpi("OUTPut:OCP:CLEAR", max_args=1)
    def outp_ocp_clear(self, call: Call) -> None:
        self._protection[self._named(call.arg(0)) - 1].ocp_tripped = False

    # --- MEASure -----------------------------------------------------------------------------

    @scpi("MEASure[:VOLTage][:DC]?", max_args=1)
    def meas_volt(self, call: Call) -> str:
        return self._four(self.output(self._named(call.optional_arg(0)))[0])

    @scpi("MEASure:CURRent[:DC]?", max_args=1)
    def meas_curr(self, call: Call) -> str:
        return self._four(self.output(self._named(call.optional_arg(0)))[1])

    @scpi("MEASure:POWEr[:DC]?", max_args=1)
    def meas_power(self, call: Call) -> str:
        volts, amps, _ = self.output(self._named(call.optional_arg(0)))
        return self._three(volts * amps)

    @scpi("MEASure:ALL[:DC]?", max_args=1)
    def meas_all(self, call: Call) -> str:
        volts, amps, _ = self.output(self._named(call.optional_arg(0)))
        return f"{self._four(volts)},{self._four(amps)},{self._three(volts * amps)}"
