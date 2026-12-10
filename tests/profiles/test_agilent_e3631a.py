"""agilent-e3631a, after the Agilent E3631A User's Guide E3631-90002, Eighth Edition."""

from scpi_sim.bench import Bench
from scpi_sim.profiles import get_profile

E3631A = get_profile("agilent-e3631a")


def errors(psu):
    found = []
    while (error := psu.process("SYST:ERR?")) != '+0,"No error"':
        found.append(error.split(",")[0])
    return found


def num(value):
    return f"{value:+.8E}"


def test_identity():
    assert E3631A().process("*IDN?") == "HEWLETT-PACKARD,E3631A,0,2.1-5.0-1.0"
    assert E3631A().process("SYST:VERS?") == "1995.0"


def test_apply_and_query():
    psu = E3631A()
    psu.process("APPL P6V, 5.0, 1.0")
    assert psu.process("APPL? P6V") == '"5.000000,1.000000"'
    psu.process("APPL P25V")  # no values: only selects
    assert psu.process("INST?;:INST:NSEL?") == "P25V;2"
    assert psu.process("APPL?") == '"0.000000,1.000000"'  # *RST: 0 V, 1 A
    psu.process("APPL N25V,-12,0.5")
    assert psu.process("APPL? N25V") == '"-12.000000,0.500000"'
    psu.process("APPL P6V,MAX,DEF")
    assert psu.process("APPL? P6V") == '"6.180000,5.000000"'


def test_programming_ranges_of_table_4_1():
    psu = E3631A()
    psu.process("INST P6V;:VOLT 6.18;:CURR 5.15")
    psu.process("INST P25V;:VOLT 25.75;:CURR 1.03")
    psu.process("INST N25V;:VOLT -25.75;:CURR 1.03")
    assert errors(psu) == []
    psu.process("INST P6V;:VOLT 6.2")
    psu.process("INST P25V;:CURR 1.1")
    psu.process("INST N25V;:VOLT 5")  # the -25V output takes 0 to -25.75 V
    assert errors(psu) == ["-222", "-222", "-222"]
    assert psu.process("VOLT? MAX;VOLT? MIN;CURR? MAX") == ";".join(map(num, (-25.75, 0, 1.03)))
    psu.process("INST:NSEL 1")
    assert psu.process("VOLT? MAX;CURR? DEF") == ";".join(map(num, (6.18, 5)))


def test_output_switches_all_three_and_measures():
    psu = E3631A(load_ohms=10)
    psu.process("APPL P6V,5,1;APPL P25V,10,1;APPL N25V,-5,1")
    psu.process("OUTP ON")
    assert psu.process("OUTP?") == "1"
    assert psu.process("MEAS:VOLT? P6V") == num(5)
    assert psu.process("MEAS:CURR? P25V") == num(1)
    assert psu.process("MEAS? N25V") == num(-5)
    psu.process("INST P6V")
    assert psu.process("MEAS:CURR?") == num(0.5)
    psu.process("OUTP OFF")
    assert psu.process("OUTP?;:MEAS? P25V") == "0;" + num(0)


def test_rst_keeps_the_error_queue():
    psu = E3631A()
    psu.process("APPL P6V,5,1;:OUTP ON")
    psu.process("NOPE")
    psu.process("*RST")
    assert psu.process("APPL? P6V;:OUTP?") == '"0.000000,5.000000";0'
    assert errors(psu) == ["-113"]


def test_on_a_bench():
    b = Bench.from_dict({
        "instruments": {"psu": {"profile": "agilent-e3631a", "port": 0},
                        "dmm": {"profile": "agilent-34401a", "port": 0, "noise": 0}},
        "loads": {"r": {"type": "resistor", "ohms": 50}},
        "wiring": ["psu.ch1 -> r", "dmm.input -> r"],
    })
    b.psu.process("APPL P6V,5,1;:OUTP ON")
    assert b.dmm.process("MEAS:VOLT:DC?") == num(5)
