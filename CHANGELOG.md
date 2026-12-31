# Changelog

## 2.0.0

Full rewrite for production readiness.

### Breaking changes

- Dropped support for Python 3.8 and 3.9.
- The `SolaxX3` class is now imported from `solaxx3` instead of from `solaxx3.solaxx3`.

### Bug fixes

- Fixed a bug in which years 2069-2099 in datetime registers were interpreted as 1969-1999.
- Serial connections may be closed in different ways:
  - manually: by using the `SolaxX3.disconnect()` method explicitly
  - dynamically:  when using `SolaxX3` as a context manager
  - automatically: when using `SolaxX3.snapshot()`
- Raw exceptions have been replaced by typed exceptions.
- `SolaxX3.read_all_registers()` now raises `SolaxConnectionError` if called before `connect()` succeeds, instead of
  silently reading nothing.

### Features

- Added support for Python versions 3.14 and 3.15.
- `SolaxX3.read()` now returns a `RegisterReading` `NamedTuple` (`.value` / `.unit`) instead of a plain tuple.
- Each register block read is now retried with exponential backoff before raising `RegisterReadError` and is configurable via `SolaxX3(max_retries=..., retry_backoff_seconds=...)`.
- The `solaxx3` package can be used with custom catalog files.
- Failures during register decoding raise the new `RegisterDecodeError`.
- Added `SolaxX3.snapshot()` method which connects, reads all registers, and disconnects from the inverter.
