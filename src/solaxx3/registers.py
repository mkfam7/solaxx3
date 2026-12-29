"""Catalog of the inverter's Modbus registers.

The register catalog used to be a ~3500-line hardcoded dict baked into a
class body. That made it hard to review, diff, or reuse the data from
non-Python tooling. It now lives in ``data/registers.json`` and is loaded
once, validated, and exposed through :class:`RegisterRepository`.
"""

from __future__ import annotations

import json
import os
from collections import Counter
from functools import lru_cache
from importlib import resources
from pathlib import Path
from typing import Any

from .exceptions import CatalogValidationError, UnknownRegisterError
from .models import RegisterInfo, RegisterType
from .schema import validate_catalog

_DEFAULT_DATA_FILE = "registers.json"


def _parse_catalog_json(text: str, source: str) -> Any:
    """Parse catalog JSON, turning every kind of syntax problem into a
    :class:`CatalogValidationError`.

    ``json`` silently keeps the *last* of two identical keys, which in a
    hand-edited catalog of hundreds of entries would quietly drop a register
    definition. Duplicates are therefore reported as errors instead.
    """

    duplicates: list[str] = []

    def collect_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        counts = Counter(key for key, _ in pairs)
        duplicates.extend(
            f"{source}: duplicate key {key!r} (defined {count} times)"
            for key, count in counts.items()
            if count > 1
        )
        return dict(pairs)

    try:
        raw = json.loads(text, object_pairs_hook=collect_duplicates)
    except ValueError as exc:  # includes json.JSONDecodeError
        raise CatalogValidationError([f"{source}: invalid JSON: {exc}"]) from exc

    if duplicates:
        raise CatalogValidationError(duplicates)
    return raw


class RegisterRepository:
    """Read-only, in-memory catalog of :class:`RegisterInfo` definitions."""

    def __init__(self, registers: dict[str, RegisterInfo]) -> None:
        self._registers = registers

    @classmethod
    def from_json_file(cls, path: str | os.PathLike[str]) -> RegisterRepository:
        """Build a repository from a JSON file on disk.

        Raises:
            OSError: if the file cannot be read.
            CatalogValidationError: if the file is not UTF-8 JSON or does not
                match the catalog schema.
        """

        source = os.fspath(path)
        try:
            text = Path(path).read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise CatalogValidationError([f"{source}: not UTF-8: {exc}"]) from exc
        return cls._from_raw(_parse_catalog_json(text, source), source)

    @classmethod
    def from_package_data(cls) -> RegisterRepository:
        """Build a repository from the JSON data bundled with this package."""

        raw_text = (
            resources.files("solaxx3")
            .joinpath("data")
            .joinpath(_DEFAULT_DATA_FILE)
            .read_text(encoding="utf-8")
        )
        return cls._from_raw(
            _parse_catalog_json(raw_text, _DEFAULT_DATA_FILE), _DEFAULT_DATA_FILE
        )

    @classmethod
    def _from_raw(cls, raw: Any, source: str) -> RegisterRepository:
        errors = validate_catalog(raw)
        if errors:
            raise CatalogValidationError([f"{source}: {error}" for error in errors])

        registers = {
            name: RegisterInfo.from_dict(name, data) for name, data in raw.items()
        }
        return cls(registers)

    def get(self, name: str) -> RegisterInfo:
        """Return the :class:`RegisterInfo` for ``name``.

        Raises:
            UnknownRegisterError: if no register with that name exists.
        """

        try:
            return self._registers[name]
        except KeyError as exc:
            raise UnknownRegisterError(name) from exc

    def list_names(self) -> list[str]:
        """Return the names of every register in the catalog."""

        return list(self._registers.keys())

    def list_names_by_type(self, register_type: RegisterType) -> list[str]:
        """Return the names of every register of the given type."""

        return [
            name
            for name, info in self._registers.items()
            if info.register_type == register_type
        ]

    def max_register_count(self, register_type: RegisterType) -> int:
        """Return how many consecutive registers of ``register_type`` must be
        read (from address 0) to cover every known register of that type.

        Used instead of a hardcoded block count so a full read always
        covers every register the catalog knows about, and no more.
        """

        end_addresses = [
            info.end_address
            for info in self._registers.values()
            if info.register_type == register_type
        ]
        return max(end_addresses, default=0)

    def __len__(self) -> int:
        return len(self._registers)


@lru_cache(maxsize=1)
def default_repository() -> RegisterRepository:
    """Return the repository built from the package's bundled data file.

    Cached because the catalog is immutable and reasonably large.
    """

    return RegisterRepository.from_package_data()
