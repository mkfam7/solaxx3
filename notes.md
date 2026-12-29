1. In an older version of `src/solaxx3/client.py`, a `typing.TypeVar` was used to be able to annotate some method
   returns. For instance:

```python
_SolaxX3T = TypeVar("_SolaxX3T", bound="SolaxX3")


class SolaxX3:
    def __enter__(self, ...) -> _SolaxX3T:
```

Compared to the current solution, which is more in line with clean code principles?

2. The changelog for pymodbus 15.0 says that it corrected "stopbit parameter doc (only 1 or 2 are supported)". Am I
   right in changing the code (in `src/solaxx3/client.py`) to show that stopbits can be only 1 or 2 (not 0)?
3. Why is the max value for `energy_from_grid_meter` and `energy_to_grid_meter` equal to `10000000`? (since uint32
   supports values up to 4294967296)? How about `ongrid_run_time` (0x0088) and `offgrid_run_time` (0x0089) (and some
   other regs in `src/solaxx3/data/registers.json`)?
4. Can `lock_state`'s threshold be set to 0-1? This register seems to have no threshold. (address: 0x0054 in input
   registers, file `src/solaxx3/data/registers.json`)
