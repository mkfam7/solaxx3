import pickle

from solaxx3.exceptions import (
    CatalogValidationError,
    RegisterValueOutOfRangeError,
    UnknownRegisterError,
)


def test_unknown_register_error_message_is_not_double_quoted():
    # a bare KeyError would show repr(message), i.e. extra quotes
    assert str(UnknownRegisterError("abc")) == "Unknown register: 'abc'"


def test_unknown_register_error_survives_pickling():
    restored = pickle.loads(pickle.dumps(UnknownRegisterError("abc")))
    assert isinstance(restored, UnknownRegisterError)
    assert restored.name == "abc"
    assert str(restored) == "Unknown register: 'abc'"


def test_out_of_range_error_survives_pickling():
    original = RegisterValueOutOfRangeError("grid_voltage", 500.0, 80, 300)
    restored = pickle.loads(pickle.dumps(original))
    assert isinstance(restored, RegisterValueOutOfRangeError)
    assert (restored.name, restored.value) == ("grid_voltage", 500.0)
    assert (restored.minimum, restored.maximum) == (80, 300)
    assert str(restored) == str(original)


def test_catalog_validation_error_survives_pickling():
    original = CatalogValidationError(["first", "second"])
    restored = pickle.loads(pickle.dumps(original))
    assert restored.errors == ["first", "second"]
    assert str(restored) == str(original)
