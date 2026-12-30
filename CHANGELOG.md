# Changelog

## 2.0.0

Full rewrite for production readiness.

### Breaking changes

- Removed support for Python 3.8 and 3.9.
- Package restructured.
    - The `SolaxX3` class is now imported from `solaxx3` instead of from `solaxx3.solaxx3`.
    - The `SolaxRegisterInfo` class is deprecated and has been moved to `solaxx3.legacy`. A new, better class called
      `solaxx3.registers.RegisterRepository` has been added and is currently used by the `solaxx3` package. The
      `SolaxRegisterInfo` class will be removed in the next release.

### Bug fixes

- Fixed a bug in which years 2069-2099 in datetime registers would be interpreted as 1969-1999.
- Serial connections are can now be closed, either using the `SolaxX3.disconnect()` method, reading the registers using
  `SolaxX3.snapshot()`, or using `SolaxX3` as a context manager.
- Reading now raises typed exceptions instead of letting raw exceptions propagate. The only exception is `OSError` when
  reading a catalog.
- `SolaxX3.read_all_registers()` now raises `SolaxConnectionError` if called before `connect()` succeeds, instead of
  silently reading nothing.

### Features

- Added support for Python versions 3.14 and 3.15.
- `SolaxX3.read()` now returns a `RegisterReading` `NamedTuple` (`.value` / `.unit`) instead of a plain tuple.
- Each register block read is now retried with exponential backoff before raising `RegisterReadError`.
  Configurable via `SolaxX3(max_retries=..., retry_backoff_seconds=...)`.
- `RegisterInfo` gained optional `min_value`/`max_value` fields. When set, `read()` raises
  `RegisterValueOutOfRangeError` if a decoded value falls outside
  them. Disable globally with `SolaxX3(validate_ranges=False)`.
- catalog files are now validated against a schema before being parsed.
- Decoding failures raise the new `RegisterDecodeError`.
- Added `SolaxX3.snapshot()` which connects, reads all registers and disconnects.
