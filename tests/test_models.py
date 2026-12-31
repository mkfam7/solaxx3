import pytest

from solaxx3.models import RegisterInfo


def make_kwargs(**overrides):
    defaults = {
        "name": "test_register",
        "address": 0,
        "register_type": "input",
        "data_format": "uint16",
        "data_length": 1,
        "signed": False,
        "si_adj": 1,
        "data_unit": "V",
        "description": "Test register",
    }
    defaults.update(overrides)
    return defaults


def test_valid_register_info_constructs_fine():
    info = RegisterInfo(**make_kwargs(min_value=0, max_value=100))
    assert info.min_value == 0
    assert info.max_value == 100


def test_bounds_default_to_none():
    info = RegisterInfo(**make_kwargs())
    assert info.min_value is None
    assert info.max_value is None


def test_negative_address_rejected():
    with pytest.raises(ValueError):
        RegisterInfo(**make_kwargs(address=-1))


def test_zero_data_length_rejected():
    with pytest.raises(ValueError):
        RegisterInfo(**make_kwargs(data_length=0))


def test_zero_si_adj_rejected():
    with pytest.raises(ValueError):
        RegisterInfo(**make_kwargs(si_adj=0))


def test_min_value_greater_than_max_value_rejected():
    with pytest.raises(ValueError):
        RegisterInfo(**make_kwargs(min_value=100, max_value=50))


def test_from_dict_reads_optional_bounds_when_present():
    data = make_kwargs(min_value=10, max_value=20)
    del data["name"]
    info = RegisterInfo.from_dict("test_register", data)
    assert (info.min_value, info.max_value) == (10, 20)


def test_from_dict_bounds_default_to_none_when_absent():
    data = make_kwargs()
    del data["name"]
    info = RegisterInfo.from_dict("test_register", data)
    assert (info.min_value, info.max_value) == (None, None)


def test_fixed_size_format_with_wrong_data_length_rejected():
    with pytest.raises(ValueError, match="needs data_length 2"):
        RegisterInfo(**make_kwargs(data_format="uint32", data_length=1))


@pytest.mark.parametrize(
    ("data_format", "is_integer"),
    [
        ("uint16", True),
        ("int16", True),
        ("uint32", True),
        ("int32", True),
        ("varchar", False),
        ("datetime", False),
    ],
)
def test_is_integer_is_true_only_for_numeric_formats(data_format, is_integer):
    length = {"uint32": 2, "int32": 2, "datetime": 6}.get(data_format, 1)
    info = RegisterInfo(**make_kwargs(data_format=data_format, data_length=length))
    assert info.is_integer is is_integer


def test_from_dict_parses_hex_string_address():
    data = make_kwargs()
    del data["name"]
    data["address"] = "0x0100"
    assert RegisterInfo.from_dict("test_register", data).address == 256


def test_from_dict_rejects_an_address_string_without_0x():
    data = make_kwargs()
    del data["name"]
    data["address"] = "12"
    with pytest.raises(ValueError, match="must start with '0x'"):
        RegisterInfo.from_dict("test_register", data)
