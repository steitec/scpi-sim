"""agilent-34401a, after the HP 34401A User's Guide 34401-90004 (February 1996)."""

import pytest

from scpi_sim.bench import Bench
from scpi_sim.profiles import get_profile

DMM = get_profile("agilent-34401a")


def errors(dmm):
    found = []
    while (error := dmm.process("SYST:ERR?")) != '+0,"No error"':
        found.append(error.split(",")[0])
    return found


def test_identity():
    assert DMM().process("*IDN?") == "HEWLETT-PACKARD,34401A,0,11-5-2"


@pytest.mark.parametrize("function, ranges", [
    ("VOLT", "+1.00000000E-01;+1.00000000E+03"),
    ("CURR", "+1.00000000E-02;+3.00000000E+00"),
    ("RES", "+1.00000000E+02;+1.00000000E+08"),
])
def test_model_ranges(function, ranges):
    assert DMM().process(f"{function}:RANG? MIN;:{function}:RANG? MAX") == ranges


def test_measure_configure_read():
    dmm = DMM(volts=5.0, amps=0.02, noise=0)
    assert dmm.process("MEAS:VOLT:DC? 10,0.001") == "+5.00000000E+00"
    assert dmm.process("MEAS:VOLT:DC? 1") == "+9.90000000E+37"
    assert dmm.process("MEAS:CURR:DC? 0.1") == "+2.00000000E-02"
    dmm.process("CONF:VOLT:DC 10,0.003")
    assert dmm.process("READ?") == "+5.00000000E+00"
    dmm.process("INIT")
    assert dmm.process("FETC?") == "+5.00000000E+00"
    assert errors(dmm) == []


def test_current_above_3_a_is_out_of_range():
    dmm = DMM()
    dmm.process("CONF:CURR:DC 10")
    assert errors(dmm) == ["-222"]


def test_function_and_autorange():
    dmm = DMM(ohms=4700, noise=0)
    dmm.process('FUNC "RES"')
    assert dmm.process("FUNC?") == '"RES"'
    dmm.process("RES:RANG 10E3")
    assert dmm.process("RES:RANG?;:RES:RANG:AUTO?") == "+1.00000000E+04;0"
    dmm.process("RES:RANG:AUTO ON")
    assert dmm.process("RES:RANG:AUTO?;:READ?") == "1;+4.70000000E+03"


def test_conf_query_is_not_simulated():
    dmm = DMM()
    assert dmm.process("CONF?") is None
    assert errors(dmm) == ["-113"]


def test_on_a_bench():
    b = Bench.from_dict({
        "instruments": {"psu": {"profile": "rigol-dp832", "port": 0},
                        "dmm": {"profile": "agilent-34401a", "port": 0, "noise": 0}},
        "loads": {"r": {"type": "resistor", "ohms": 100}},
        "wiring": ["psu.ch1 -> r", "dmm.input -> r"],
    })
    b.psu.process(":APPL CH1,12,1;:OUTP CH1,ON")
    assert b.dmm.process("MEAS:VOLT:DC?") == "+1.20000000E+01"
