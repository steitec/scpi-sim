# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow
[Semantic Versioning](https://semver.org/).

## 0.8.0 - 2026-12-10

### Added

- Four profiles, each after the manufacturer's public programming guide:
  `rigol-dp832` (Rigol DP832 power supply, with OVP/OCP that switch the output off),
  `agilent-e3631a` (Agilent/HP E3631A, including the -25 V output with negative
  voltages), `agilent-34401a` (HP/Agilent 34401A multimeter) and `keysight-dsox1102g`
  (Keysight InfiniiVision DSOX1102G, two channels, 1 Mpts). Nineteen profiles in all.

### Changed

- Browser demo: the page names the nineteen profiles.

## 0.7.5 - 2026-11-15

### Changed

- Browser demo: a contact section ("Need this for your own bench?") with links to
  steitec.net and hello@steitec.net, an imprint link in the footer, and the privacy
  notice names hello@steitec.net and the steitec.net imprint as the contact.

## 0.7.4 - 2026-11-10

### Fixed

- `examples/power_on`: the ripple test waited with `time.sleep(0.01)`, but the simulator
  measures time with `time.monotonic()`, which moves in steps of up to 16 ms on Windows.
  The sleep could end before the simulator saw any time pass, so the scope captured the
  rail before it had settled and read 0 V of ripple. The test now waits by that clock.

### Changed

- Browser demo: the terminal echoes the line as the instrument got it (cut to 256
  characters, no control characters). A tour button moves the prompt to each step's
  instrument when that step runs, not on the click. ↑/↓ through the history keeps what
  was being typed. A `?` inside an argument (`FOO "what?"`) no longer counts as a query
  that times out. The DAQ display shows the unit of the last reading (VDC or Ω). The
  fallback after a failed start shows only the last line of a Python traceback.
- Browser demo image: the runtime and the page are gzip-compressed at build time
  (`gzip_static`), the build stage is pinned by digest and the build tools by version
  (`web/build-requirements.txt`), and the `Permissions-Policy: interest-cohort=()`
  header is gone.

## 0.7.3 - 2026-11-09

### Fixed

- `PortMapper(port=0)`: when TCP and UDP cannot share the free port, further tries pick a
  random port. Windows can block 200 consecutive ports for one protocol, which tries in a
  row never left.

## 0.7.2 - 2026-11-07

### Fixed

- VXI-11: when a client closed its connection without destroying its links, only the
  first link was cleaned up. Further links stayed open and kept their locks, so other
  clients waited for a lock that was never released. The server also logged
  `RuntimeError: Set changed size during iteration`.
- Port mapper on a free port (`--portmapper-port 0`, `PortMapper(port=0)`): UDP has to
  use the TCP port the OS picked, and Windows sometimes refuses that port for UDP
  (WinError 10013). The port mapper now tries up to five fresh ports. The hint about
  privileged ports no longer appears for port 0.

## 0.7.1 - 2026-11-05

### Fixed

- `examples/power_on`: a test read the current from a single sample and failed now
  and then because of the scope's noise. It averages now. The package itself is the
  same as 0.7.0, which never reached PyPI because this test stopped its release run.

## 0.7.0 - 2026-11-05

### Added

- **Waveforms from devices.** `Device.waveform(terminal)` says what an oscilloscope
  sees on an output: a `Signal` (ripple on a rail, a clock) or a `Transient`, a one-shot
  shape of straight lines with optional ripple once it has settled. Without
  `waveform()`, a wired channel shows the DC value of `voltage()`, as before.
- The trigger finds the edges of a `Transient` exactly. Single catches only what
  happens after arming, Normal fires again on each new event, Auto shows the latest
  samples. A capture keeps its event when the input changes later.
- `examples/power_on`: a board with inrush current, a CPU load step, a rail ramp and
  ripple, and a pytest suite that checks them through the scope.
- Browser demo: that board on channel 3 of the supply, and a tour step that catches
  its power-on.

### Limits

- A capture is computed when the trigger fires, so the part of it after the trigger
  is what the device said would happen. Switching off right after the trigger does
  not cut it short.
- A channel wired to a supply output directly still shows only its DC voltage.
- A device has one latest `Transient` per output; an event replaced before the scope
  looked at it again is gone.

## 0.6.0 - 2026-11-01

### Added

- **Oscilloscope** (`scpi-sim serve scope`, bench type `scope`, `Oscilloscope`,
  `Signal`): signals at the inputs (DC, sine, square, triangle, sawtooth), an
  8-bit converter with clipping and aliasing, a real edge trigger with Auto,
  Normal and Single, captures that stay on a stopped scope, sample rate and
  memory depth by timebase and channels on, measurements computed from the
  samples. `*OPC?` gets no answer while a Single waits for its trigger.
- **Five oscilloscope profiles** after their programming manuals:
  `keysight-dsox2024a`, `rigol-ds1054z`, `tektronix-tbs2104b`, `rs-rtb2004`,
  `siglent-sds1104x-e`. `rigol-ds1054z` was checked with the unmodified
  `ds1054z` client library over VXI-11; none was checked on real hardware.
- Binary answers: `@scpi` handlers can return `bytes`, all transports pass them
  on unchanged, `scpi_sim.instrument.block()` makes an IEEE 488.2 block.
- `scpi-sim query` reads a binary block by its length and prints its size.
- Faults `no_trigger` and `signal`; `offset` and `noise` work on oscilloscopes.
- Bench terminals `<scope>.ch<n>`: a wired channel shows the DC voltage of its net.
- SCPI headers may contain `_` (`WFMOutpre:BYT_Nr`), `@scpi(..., also=(...))`
  gives a command further spellings, and numbers accept the prefix `n` (`5NS`).
- Browser demo: a DS1054Z joins the bench, with a screen that draws the
  simulator's own samples live, a tour (measuring, binary blocks, clipping, a
  trigger that hangs `*OPC?`) and three more fault buttons. `examples/profiles/bench.yaml`
  gains the scope.

### Fixed

- Browser demo: the "What else it does" section was narrowed and indented.

## 0.5.0 - 2026-10-29

### Added

- **VXI-11 and HiSLIP**: instruments answer on `TCPIP::host::INSTR` and
  `TCPIP::host::hislip0::INSTR` as well, so PyVISA scripts written for those
  resource strings run unchanged. `scpi-sim serve --hislip --vxi11` (with an
  instrument, `--profile` or `--bench`); options `--hislip-port` (default
  4880), `--vxi11-port`, `--portmapper-port` (default 111), `--no-portmapper`.
  On a bench the device name picks the instrument (`inst<N>`/`hislip<N>` or
  `psu`/`hislip_psu`).
- VXI-11: core and abort channel, port mapper (TCP and UDP), read with request
  size and termination character, status byte, device clear, exclusive locks.
- HiSLIP 1.0 (synchronous mode): device clear handshake, status query,
  exclusive locks, maximum message size.
- On both: answers wait until they are read; a new message before that gives
  `-410,"Query INTERRUPTED"`; MAV in the status byte; faults `no_response`,
  `delay`, `disconnect` work as on the raw socket.
- `Bench.start(hislip_port=, vxi11_port=, portmapper_port=)`,
  `Bench.resource(name, "hislip" | "vxi11")`, `HislipServer`, `Vxi11Server`,
  `PortMapper`, `Instrument.status_byte()`.
- pytest plugin: benches serve HiSLIP and VXI-11 too (free ports).
- Docker image: HiSLIP on 4880, VXI-11 on 5098 with the port mapper on 111.

## 0.4.2 - 2026-10-28

### Added

- Browser demo in `web/` (live at <https://scpi-sim.steitec.net>): the
  `examples/profiles/bench.yaml` bench (HMP4040 and DAQ970A) runs in Pyodide
  in the page, with a SCPI terminal, a guided tour and fault buttons. The
  package itself is unchanged; `web/` is not part of the distribution.

## 0.4.1 - 2026-10-27

### Fixed

- `keysight-daq970a`: `ROUT:OPEN` on a card that has channels in the scan list
  is refused with -221, like `ROUT:CLOS` (the manual refuses manual switching
  there).
- `keysight-daq970a`: `MEAS:VOLT:DC? (@)` and `MEAS:RES? (@)` with an empty
  channel list give -221 instead of an empty answer; the scan list stays as it
  was.
- `keysight-daq970a`, `keithley-daq6510`: injecting or clearing a fault waits
  for a running command, so a fault never changes in the middle of a scan.
- `siglent-spd3303x`: the IEEE 488.2 common commands its manual does not list
  (`*RST`, `*CLS`, `*ESR?`, `*ESE`, `*SRE`, `*STB?`, `*OPC`, `*OPC?`, `*WAI`,
  `*TST?`) give -113, like other commands the instrument does not have.
- `keysight-34461a`: resolution `MIN`/`MAX` in `CONF`/`MEAS` select the best
  (0.3 ppm of range) and worst (100 ppm) resolution from the manual's
  Resolution Table instead of the default.
- `keysight-34461a`: the default resolution is 1 ppm of the range, the
  34461A default in the manual's Resolution Table, instead of the 0.3 ppm from
  the generic `CONF?` example; `CONF?` after `CONF:VOLT:DC 10` now answers
  `"VOLT +1.00000000E+01,+1.00000000E-05"`.
- Bench files: a `profile:` that is not text (a list, a number) gives
  "'profile' must be text" instead of a Python error message.

## 0.4.0 - 2026-10-27

### Added

- **Profiles**: ten instruments that answer like real models — `rs-hmp4040`,
  `rs-nge103b`, `keysight-e36312a`, `siglent-spd3303x` (power supplies),
  `rs-hmc8012`, `keysight-34461a`, `keithley-dmm6500`, `siglent-sdm3065x`
  (multimeters), `keysight-daq970a`, `keithley-daq6510` (multiplexers with a
  built-in multimeter). Each follows the manufacturer's programming manual for
  the commonly used commands; not verified on real hardware.
- Bench files: `profile:` on an instrument, `serial:` on any instrument.
- `scpi-sim serve --profile NAME [--port] [--load]` and `scpi-sim profiles`.
- `scpi_sim.PROFILES` and `scpi_sim.get_profile()`.
- Example `examples/profiles/` (an HMP4040 and a DAQ970A driven by PyVISA).

### Changed

- Groundwork for profiles, backward compatible (instruments without a profile
  answer exactly as before): `Instrument` has `manufacturer`/`firmware` identity
  fields, a `serial` argument and a `format_number()` hook; `PowerSupply` takes
  per-channel `limits`; `Multimeter` ranges are per class (`RANGES`);
  `Multiplexer` takes any set of `valid_channels`.
- The error queue knows `-230` ("Data corrupt or stale").

## 0.3.1 - 2026-10-27

### Fixed

- A device whose `current()` calls `input_voltage()` now gets a clear
  `RuntimeError` (`-300` on the instrument) instead of a `RecursionError`.
- Console: output for a client that doesn't read is dropped once 256 KiB are
  queued for it, instead of piling up in memory without limit.

### Changed

- CI and release workflows use the current major versions of the GitHub
  Actions (Node.js 24).

## 0.3.0 - 2026-10-26

### Added

- **Devices**: your own device under test as a Python class
  (`scpi_sim.Device`) with input terminals that draw current and output
  terminals that drive their net; `update()` after every instrument message
  lets it react to power-on (inrush, boot timelines). Configured under
  `devices:` in the bench file.
- **Device console**: a raw TCP port per device (`console:` in the bench
  file), broadcast to every client, typed lines go to `console_line()`;
  pyserial reaches it as `socket://host:port` (`Bench.console_url()`).
- Example device in `examples/devices` (sensor board with boot log and
  console) and the README section "Writing your own device".
- **Docker image**: `Dockerfile` (non-root, example bench by default); CI
  builds and smoke-tests it, releases publish `ghcr.io/steitec/scpi-sim`.

### Changed

- `InstrumentServer` is now built on a small `TcpServer` base class shared
  with the console server.
- `Instrument.listeners`: callables run after every message, outside the
  instrument lock (the bench uses it to update devices). A `no_response`
  fault now also runs them.
- `Bench.stop()` stops every server even if one of them fails.

## 0.2.0 - 2026-10-26

### Added

- **Bench**: `scpi-sim serve --bench FILE` starts several instruments from a
  YAML file and wires them together — the multimeter measures, through closed
  multiplexer relays, what the power supply delivers into its loads.
- Loads: resistors (`ohms: 0` is a short), parallel loads and custom Python
  classes with a `current(volts)` curve; the supply finds the CV/CC
  operating point for any of them.
- A relay that would connect two supply outputs is refused with
  `-221,"Settings conflict"`.
- Bench files are checked strictly: duplicate keys, wrong option types and
  unknown terminals are reported with the offending key or line.
- Python loads are imported from the bench file's folder as well.
- The control port is refused if it clashes with an instrument port, closes
  its connections when the bench stops and works on IPv6 (`--host ::1`).
- The source distribution contains the tests, examples and changelog and can
  run its own test suite.
- **Fault injection**: `no_response`, `delay`, `disconnect`, `error`, `idn`,
  `offset`, `noise` — from Python (`instrument.inject(...)`), from pytest, or
  into a running bench with `scpi-sim fault` through a JSON control port.
- **pytest plugin**: `scpi_bench` and `scpi_bench_factory` fixtures,
  configured with `--scpi-bench FILE` or the `scpi_bench` ini key.
- Examples in `examples/` (bench file and a pytest suite using PyVISA).
- Release workflow for PyPI (Trusted Publishing).

### Changed

- PyYAML is now a runtime dependency.
- `PowerSupply` takes any `load=` object; `load_ohms=` still works.

## 0.1.0 - 2026-10-26

### Added

- Generic multimeter, power supply and multiplexer on raw TCP sockets
  (`scpi-sim serve dmm|psu|mux`).
- SCPI parser with short/long forms, optional nodes, numeric suffixes and the
  SCPI path rule; IEEE 488.2 common commands, error queue and status registers.
- `scpi-sim query`, a small cross-platform client.
- Python API (`InstrumentServer`, `Instrument` with the `@scpi` decorator).

