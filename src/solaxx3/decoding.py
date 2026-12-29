"""Decode raw 16-bit register words into typed Python values.

This is deliberately free of any Modbus/serial I/O: it only knows how to
turn a list of raw register ints into the value a :class:`RegisterInfo`
describes. Keeping it pure makes it trivial to unit test without a real
(or mocked) inverter connection.
"""

from __future__ import annotations

from datetime import datetime

from .exceptions import RegisterDecodeError, RegisterValueOutOfRangeError
from .models import RegisterInfo, RegisterValue
from .utils import join_msb_lsb, twos_complement


def decode_register_value(
    register_info: RegisterInfo, raw_words: list[int], validate_range: bool = True
) -> RegisterValue:
    """Decode ``raw_words`` (one entry per 16-bit register) per ``register_info``.

    Args:
        register_info: description of the register being decoded.
        raw_words: the raw register words, starting at ``register_info.address``,
            with at least ``register_info.data_length`` entries.
        validate_range: if True (default) and ``register_info`` declares
            ``min_value``/``max_value``, raise :class:`RegisterValueOutOfRangeError`
            when the decoded value falls outside them. Only applies to
            numeric (integer) registers.

    Raises:
        RegisterDecodeError: if the words cannot be decoded (too few words,
            or an invalid datetime reported by the inverter).
        RegisterValueOutOfRangeError: see ``validate_range``.
    """

    if len(raw_words) < register_info.data_length:
        raise RegisterDecodeError(
            f"{register_info.name}: expected {register_info.data_length} "
            f"register word(s), got {len(raw_words)}"
        )

    if register_info.is_integer:
        value = _decode_integer(register_info, raw_words)
        if validate_range:
            _check_range(register_info, value)
        return value
    if register_info.is_string:
        return _decode_string(register_info, raw_words)
    if register_info.is_datetime:
        return _decode_datetime(register_info, raw_words)
    raise RegisterDecodeError(
        f"{register_info.name}: unsupported data_format {register_info.data_format!r}"
    )


def _check_range(register_info: RegisterInfo, value: float) -> None:
    below_minimum = (
        register_info.min_value is not None and value < register_info.min_value
    )
    above_maximum = (
        register_info.max_value is not None and value > register_info.max_value
    )
    if below_minimum or above_maximum:
        raise RegisterValueOutOfRangeError(
            register_info.name, value, register_info.min_value, register_info.max_value
        )


def _decode_integer(register_info: RegisterInfo, raw_words: list[int]) -> float:
    if register_info.data_length == 1:
        value = raw_words[0]
    elif register_info.data_length == 2:
        value = join_msb_lsb(raw_words[1], raw_words[0])
    else:
        raise RegisterDecodeError(
            f"{register_info.name}: unsupported integer data_length "
            f"{register_info.data_length}"
        )

    if register_info.signed:
        value = twos_complement(value, register_info.data_length * 16)

    return value / register_info.si_adj


def _decode_string(register_info: RegisterInfo, raw_words: list[int]) -> str:
    # Each word packs two characters, high byte first; NUL bytes are padding.
    data = bytes(
        byte
        for word in raw_words[: register_info.data_length]
        for byte in word.to_bytes(2, "big")
        if byte != 0
    )
    return data.decode("latin-1")


def _decode_datetime(register_info: RegisterInfo, raw_words: list[int]) -> datetime:
    # One register per field; the year is two-digit (Solax convention: 2000+).
    second, minute, hour, day, month, year = raw_words[: register_info.data_length]
    try:
        if not 0 <= year <= 99:
            raise ValueError("year must be a two-digit value (0-99)")
        return datetime(2000 + year, month, day, hour, minute, second)
    except ValueError as exc:
        raise RegisterDecodeError(
            f"{register_info.name}: inverter returned an invalid datetime "
            f"(year={year}, month={month}, day={day}, hour={hour}, "
            f"minute={minute}, second={second}): {exc}"
        ) from exc
