"""rigol-dp832, after the RIGOL DP800 Series Programming Guide PGH03102-1110 (March 2013)."""

from scpi_sim.bench import Bench
from scpi_sim.profiles import get_profile

DP832 = get_profile("rigol-dp832")


def errors(psu):
    found = []
    while not (error := psu.process(":SYST:ERR?")).startswith("0,"):
        found.append(error.split(",")[0])
    return found


def test_identity():
    assert DP832().process("*IDN?") == "RIGOL TECHNOLOGIES,DP832,DP8C000001,00.01.14"


def test_apply_and_its_query():  # guide: :APPL CH1,5,1 / :APPL? CH1 -> CH1,5.000,1.0000
    psu = DP832()
    psu.process(":APPL CH1,5,1")
    assert psu.process(":APPL? CH1") == "CH1,5.000,1.0000"
    assert psu.process(":APPL? CH1,VOLT;:APPL? CH1,CURR") == "5.000;1.0000"
    psu.process(":APPL CH2")  # no values: only selects the channel
    assert psu.process(":INST?") == "CH2:30V/3A"
    assert psu.process(":APPL? CH3") == "CH3,0.000,3.0000"  # factory setting 0 V / 3 A


def test_selection():
    psu = DP832()
    psu.process(":INST:NSEL 3")
    assert psu.process(":INST:NSEL?;:INST?") == "3;CH3:5V/3A"
    psu.process(":INST CH1")
    assert psu.process(":INST?") == "CH1:30V/3A"
    psu.process(":INST CH4")
    assert errors(psu) == ["-224"]


def test_source_settings_and_limits():
    psu = DP832()
    psu.process(":VOLT 8.5;:CURR 1.5")
    assert psu.process(":VOLT?;:CURR?") == "8.500;1.5000"
    psu.process(":SOUR3:VOLT 5.3")
    psu.process(":SOUR2:VOLT 32")
    assert errors(psu) == []
    psu.process(":SOUR3:VOLT 6")
    psu.process(":CURR 3.3")
    assert errors(psu) == ["-222", "-222"]
    assert psu.process(":SOUR3:VOLT? MAX;:SOUR1:CURR? MAX") == "5.300;3.2000"


def test_cv_output_example_method_1():  # chapter 3, "CV Output"
    psu = DP832(load_ohms=10)
    psu.process("*IDN?")
    for command in (":INST CH1", ":CURR 3", ":CURR:PROT 3.2", ":CURR:PROT:STAT ON", ":VOLT 5", ":OUTP CH1,ON"):
        psu.process(command)
    assert errors(psu) == []
    assert psu.process(":OUTP? CH1") == "ON"
    assert psu.process(":MEAS? CH1") == "5.0000"
    assert psu.process(":MEAS:CURR? CH1") == "0.5000"
    assert psu.process(":MEAS:POWE? CH1") == "2.500"
    assert psu.process(":MEAS:ALL? CH1") == "5.0000,0.5000,2.500"
    assert psu.process(":OUTP:MODE? CH1") == "CV"
    assert psu.process(":CURR:PROT?;:CURR:PROT:STAT?") == "3.2000;ON"


def test_constant_current_and_off_output():
    psu = DP832(load_ohms=1)
    psu.process(":APPL CH2,10,1")
    assert psu.process(":OUTP:MODE? CH2") == "CV"  # off
    psu.process(":OUTP CH2,ON")
    assert psu.process(":OUTP:MODE? CH2;:MEAS? CH2") == "CC;1.0000"


def test_overcurrent_protection_trips_and_clears():
    psu = DP832(load_ohms=1)
    psu.process(":APPL CH1,2,3")  # 2 A into 1 ohm
    psu.process(":OUTP:OCP:VAL CH1,1.5")
    psu.process(":OUTP:OCP CH1,ON")
    assert psu.process(":OUTP:OCP:VAL? CH1;:OUTP:OCP? CH1") == "1.5000;ON"
    psu.process(":OUTP CH1,ON")
    assert psu.process(":OUTP? CH1") == "OFF"
    assert psu.process(":OUTP:OCP:QUES? CH1") == "YES"
    psu.process(":OUTP:OCP:CLEAR CH1")
    assert psu.process(":OUTP:OCP:QUES? CH1") == "NO"


def test_overvoltage_protection():
    psu = DP832(load_ohms=100)
    assert psu.process(":OUTP:OVP:VAL? CH3;:OUTP:OVP? CH3") == "5.500;OFF"  # appendix B
    psu.process(":INST CH2")
    psu.process(":VOLT:PROT 8.8;:VOLT:PROT:STAT ON")
    psu.process(":VOLT 12")
    psu.process(":OUTP ON")
    assert psu.process(":OUTP? CH2;:OUTP:OVP:QUES? CH2") == "OFF;YES"


def test_rst_restores_factory_state_and_clears_errors():
    psu = DP832()
    psu.process(":APPL CH1,5,1;:OUTP CH1,ON")
    psu.process(":NOPE")
    psu.process("*RST")
    assert psu.process(":APPL? CH1;:OUTP? CH1") == "CH1,0.000,3.0000;OFF"
    assert errors(psu) == []


def test_unlisted_common_commands_are_undefined():
    psu = DP832()
    psu.process("*OPC?")
    psu.process("*CLS")
    assert errors(psu) == ["-113", "-113"]


def test_on_a_bench():
    b = Bench.from_dict({
        "instruments": {"psu": {"profile": "rigol-dp832", "port": 0},
                        "dmm": {"profile": "keysight-34461a", "port": 0, "noise": 0}},
        "loads": {"r": {"type": "resistor", "ohms": 50}},
        "wiring": ["psu.ch3 -> r", "dmm.input -> r"],
    })
    b.psu.process(":APPL CH3,3.3,1;:OUTP CH3,ON")
    assert b.dmm.process("MEAS:VOLT:DC?") == "+3.30000000E+00"
