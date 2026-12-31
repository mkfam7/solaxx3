# solaxx3

[![PyPI version](https://img.shields.io/pypi/v/solaxx3.svg)](https://pypi.org/project/solaxx3/)
[![Python versions](https://img.shields.io/pypi/pyversions/solaxx3.svg)](https://pypi.org/project/solaxx3/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
![Build badge](https://github.com/mkfam7/solaxx3/actions/workflows/python-package.yml/badge.svg)

Reads register values from a Solax X3 series inverter over Modbus RTU (serial/RS485).

`solaxx3` comes with a catalog of 350+ known Solax X3 registers and helps you easily read them with no need for tracking raw register addresses and decoding logic yourself.

## Features

- **Read by register variable name** - a bundled JSON catalog provides friendly names to 350+ register addresses.
- **Customizable catalog** - bring your own catalog (e.g. different firmware revisions, registers, etc.).

## Installation

```bash
pip install solaxx3
```

Requires Python 3.10+ (tested on 3.10 - 3.15).

## Quick start

```python
from solaxx3 import SolaxX3

# change port and baudrate as necessary
s = SolaxX3(port="/dev/ttyUSB0", baudrate=115200).snapshot()  # retrieve all inverter parameter values

voltage, unit = s.read("grid_voltage")
print(f"Grid voltage: {voltage} {unit}")

for name in s.list_register_names():
    reading = s.read(name)
    print(f"{name}: {reading.value} {reading.unit}")
```

## Logging

`solaxx3` produces logs managed via the standard `logging` module.  
e.g.:
```python
import logging
logging.basicConfig(level="WARNING")
```

## Configuration

```python
SolaxX3(
    port="/dev/ttyUSB0",  # serial device
    baudrate=115200,  # baud rate value configured on inverter
    timeout=3,  # seconds, per request
    device_id=1,  # Modbus unit/slave id of the inverter
    max_retries=3,  # attempts per block read
    retry_backoff_seconds=0.2,  # base delay; doubles each retry
    validate_ranges=True,  # enforce sanity bounds on decoded values
)
```

## Error handling

All errors raised by this package subclass `solaxx3.SolaxX3Error`, so you can
catch broadly or handle specific cases.

- `OSError` (built-in exception) - The supplied catalog is unreadable.
- `SolaxConnectionError` - The program cannot connect to the inverter.
- `CatalogValidationError` - The catalog is invalid in some way.
- `UnknownRegisterError` - A register name is not present in the register catalog. Inherits from `KeyError`.
- `RegistersNotLoadedError` - No registers have been read from the inverter yet. This is raised if `read()` is called
  before `read_all_registers()`.
- `RegisterReadError` - Failed to properly read values from the inverter.
- `RegisterDecodeError` - Failed to decode a raw value from the inverter.
- `RegisterValueOutOfRangeError` - The value read from the inverter is out of the defined range for that register.

## Custom register catalogs

### Creating a catalog file

A catalog file is a JSON file representing a list of register variables. A register variable is a dictionary with the following possible fields:

| field | required | description |
| --- | --- | --- |
| address | yes | The register address, either as a positive integer or as a hexadecimal string like "0x0000". |
| register_type | yes | Whether the register is an "input" register or a "holding" register. |
| data_format | yes | The type of the register: "uint16", "int16", "uint32", "int32", "varchar", "datetime". |
| si_adj | yes | The adjustment factor to convert the value to the International System of Units. ("grid_voltage" = 2326, "si_adj" = 10, display value = 2326 / 10 = 232.6 V) |
| signed | yes | "True" if the register type is "int16" or "int32"; else "False". |
| data_unit | yes | This is used only to identify the unit of measurement. |
| data_length | yes |For numerical values, this field represents the size of the variable, in words (1 word = 16 bits). For strings, this field represents the maximum number of characters allocated for this field. For datetime values, the field value must be "6".|
| description | yes | A description of the register variable. |
| min_value | no | The lowest logically valid value for this register. An error will be raised if the final value is lower than this threshold. If no value is set, the low boundary check will be skipped. |
| max_value | no | The highest logically valid value for this register. An error will be raised if the final value is higher than this threshold. If no value is set, the high boundary check will be skipped. |

Example:
```json
"grid_voltage": {
    "address": "0x0000",
    "register_type": "input",
    "data_format": "uint16",
    "si_adj": 10,
    "signed": false,
    "data_unit": "V",
    "data_length": 1,
    "description": "Grid voltage",
    "min_value": 0,
    "max_value": 300
}
```

### Using a custom catalog file

To use a user-supplied catalog file, use the following:

```python
from solaxx3 import SolaxX3, RegisterRepository

repo = RegisterRepository.from_json_file("my_registers.json")
inverter = SolaxX3(register_repository=repo)
```

To disable bounds checking for all registers, use:

```python
inverter = SolaxX3(register_repository=repo, validate_ranges=False) 
```

## Links

- [Source code](https://github.com/mkfam7/solaxx3)
- [Issue tracker](https://github.com/mkfam7/solaxx3/issues)

## Release history

See [CHANGELOG.md](https://github.com/mkfam7/solaxx3/blob/main/CHANGELOG.md) for release history.

## License

MIT
