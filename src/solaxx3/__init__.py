"""solaxx3 — read register values from a Solax X3 inverter over Modbus RTU."""

from .client import SolaxX3
from .exceptions import (
    CatalogValidationError,
    RegisterDecodeError,
    RegisterReadError,
    RegistersNotLoadedError,
    RegisterValueOutOfRangeError,
    SolaxConnectionError,
    SolaxX3Error,
    UnknownRegisterError,
)
from .models import RegisterInfo, RegisterReading
from .registers import RegisterRepository, default_repository

__version__ = "2.0.0"

__all__ = [
    "CatalogValidationError",
    "RegisterDecodeError",
    "RegisterInfo",
    "RegisterReadError",
    "RegisterReading",
    "RegisterRepository",
    "RegisterValueOutOfRangeError",
    "RegistersNotLoadedError",
    "SolaxConnectionError",
    "SolaxX3",
    "SolaxX3Error",
    "UnknownRegisterError",
    "default_repository",
]
