# Changelog

## 2.0.0

Full rewrite for production readiness.

### Breaking changes

- Package restructured.
    - The `SolaxX3` class is now imported from `solaxx3` instead of from `solaxx3.solaxx3`.
    - The `SolaxRegisterInfo` class is deprecated and has been moved to `solaxx3.legacy`. A new, better class called
      `solaxx3.registers.RegisterRepository` has been added and is currently used by the `solaxx3` package. The
      `SolaxRegisterInfo` class will be removed in the next release.

### Bug fixes

- Fixed a bug in which years 2069-2099 in datetime registers would be returned as 1969-1999.
- Fixed the issue of leaving the serial connection hanging by adding `SolaxX3.disconnect()` and context-manager support
  (`with SolaxX3(...) as inverter:`).
- Reading now raises typed exceptions instead of letting raw exceptions propagate.
- `SolaxX3.read_all_registers()` now raises `SolaxConnectionError` if called before `connect()` succeeds, instead of
  silently reading nothing.

### Features

- Added support for Python 3.14 and 3.15 and removed support for Python 3.8.
- `SolaxX3.read()` now returns a `RegisterReading` `NamedTuple` (`.value` / `.unit`) instead of a plain tuple.
- Each register block read is now retried with exponential backoff before raising `RegisterReadError`.
  Configurable via `SolaxX3(max_retries=..., retry_backoff_seconds=...)`.
- `RegisterInfo` gained optional `min_value`/`max_value` fields. When set, `read()` raises
  `RegisterValueOutOfRangeError` if a decoded value falls outside
  them. Disable globally with `SolaxX3(validate_ranges=False)`.
- `registers.json` (or any custom catalog file) is now validated against a schema before being parsed into
  `RegisterInfo` objects.
- Decoding failures raise the new `RegisterDecodeError`.
