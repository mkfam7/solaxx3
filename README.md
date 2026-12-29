# solaxx3

[![PyPI version](https://img.shields.io/pypi/v/solaxx3.svg)](https://pypi.org/project/solaxx3/)
[![Python versions](https://img.shields.io/pypi/pyversions/solaxx3.svg)](https://pypi.org/project/solaxx3/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
![Build badge](https://github.com/mkfam7/solaxx3/actions/workflows/python-package.yml/badge.svg)

Read register values from a Solax X3 series inverter over Modbus RTU (serial/RS485).

`solaxx3` comes with a catalog of ~350 known Solax X3 registers, so you can read a value by name instead of tracking raw
register addresses and decoding logic yourself.

## Features

- **Read by name** - a bundled JSON catalog maps ~350 register names to address, data type, scaling, and unit; decoding
  is handled for you.
- **Customizable catalog** - bring your own register definitions (a different firmware revision, a subset, extra
  registers) as a JSON file.

## Installation

```bash
pip install solaxx3
```

Requires Python 3.9+ (tested on 3.9 - 3.15).

## Quick start

```python
from solaxx3 import SolaxX3

inverter = SolaxX3(port="/dev/ttyUSB0", baudrate=115200).snapshot()

voltage, unit = inverter.read("grid_voltage")
print(f"Grid voltage: {voltage} {unit}")

for name in inverter.list_register_names():
    reading = inverter.read(name)
    print(f"{name}: {reading.value} {reading.unit}")
```

`snapshot()` connects, reads every register and disconnects again. `read()`
only decodes values from that in-memory snapshot, so it needs no connection:
the serial port is held just for the time the inverter is actually being read,
and is free for other programs afterwards. Call `snapshot()` again to refresh
the values.

To manage the connection yourself, use the context manager:

```python
with SolaxX3(port="/dev/ttyUSB0") as inverter:
    inverter.read_all_registers()
# the port is closed here; inverter.read(...) still works on the loaded data
```

Or connect and disconnect explicitly:

```python
inverter = SolaxX3(port="/dev/ttyUSB0")
if not inverter.connect():
    raise RuntimeError("Could not connect to inverter")

try:
    inverter.read_all_registers()
    reading = inverter.read("grid_voltage")
finally:
    inverter.disconnect()
```

## Logging

`solaxx3` logs through the standard `logging` module under the `solaxx3`
logger and never configures handlers itself. Retries and keyword fallbacks are
reported at `WARNING`; to see them:

```python
import logging

logging.basicConfig(level=logging.WARNING)
```

## Configuration

```python
SolaxX3(
    port="/dev/ttyUSB0",  # serial device
    baudrate=115200,  # baudrate value configured on inverter
    timeout=3,  # seconds, per request
    device_id=1,  # Modbus unit/slave id of the inverter
    max_retries=3,  # attempts per block read
    retry_backoff_seconds=0.2,  # base delay; doubles each retry
    validate_ranges=True,  # enforce sanity bounds on decoded values
)
```

## Error handling

Errors raised while loading a catalog, connecting and reading subclass
`solaxx3.SolaxX3Error`, so you can catch broadly or handle specific cases.
Invalid constructor arguments raise `ValueError`, and an unreadable catalog
file raises `OSError`.

```python
from solaxx3 import SolaxX3, SolaxConnectionError, RegisterReadError

try:
    inverter = SolaxX3().snapshot()
except SolaxConnectionError:
    ...  # the serial port could not be opened
except RegisterReadError:
    ...  # the inverter didn't respond after retries
```

- `SolaxConnectionError` - The program cannot connect to the inverter.
- `CatalogValidationError` - The catalog is invalid in some way.
- `UnknownRegisterError` - A register name is not present in the register catalog. Inherits from `KeyError`.
- `RegistersNotLoadedError` - No registers have been read from the inverter yet. This is raised if `read()` is called
  before `read_all_registers()`.
- `RegisterReadError` - Failed to properly read values from the inverter.
- `RegisterDecodeError` - Failed to decode a raw value from the inverter.
- `RegisterValueOutOfRangeError` - The value read from the inverter is out of the defined range for that register.

## Custom register catalogs

To read from a different or partial register set, supply your own catalog file:

```python
from solaxx3 import SolaxX3, RegisterRepository

repo = RegisterRepository.from_json_file("my_registers.json")
inverter = SolaxX3(register_repository=repo)
```

## Links

- [Source code](https://github.com/mkfam7/solaxx3)
- [Issue tracker](https://github.com/mkfam7/solaxx3/issues)

## Development

Contributions welcome. Clone the repository, `pip install -e ".[dev]"`, and
run `pytest`. See [DEVELOPMENT.md](https://github.com/mkfam7/solaxx3/blob/main/DEVELOPMENT.md)
for the register catalog field reference, Modbus domain notes, and other
details that aren't obvious from the code alone,
and [CHANGELOG.md](https://github.com/mkfam7/solaxx3/blob/main/CHANGELOG.md) for release history.

## License

MIT
