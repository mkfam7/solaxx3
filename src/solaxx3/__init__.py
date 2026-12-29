"""solaxx3 — read register values from a Solax X3 inverter over Modbus RTU."""

import logging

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

# Recommended for libraries: without this, Python's last-resort handler prints
# our warnings to stderr in applications that haven't configured logging.
logging.getLogger(__name__).addHandler(logging.NullHandler())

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
