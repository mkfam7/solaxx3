import pytest

from solaxx3.legacy import SolaxRegistersInfo


def test_constructing_the_shim_warns_about_deprecation():
    with pytest.warns(DeprecationWarning, match="deprecated"):
        SolaxRegistersInfo()


@pytest.fixture
def legacy():
    with pytest.warns(DeprecationWarning):
        return SolaxRegistersInfo()


def test_get_register_info_returns_the_old_dict_shape(legacy):
    info = legacy.get_register_info("grid_voltage")
    assert info["address"] == 0
    assert info["register_type"] == "input"
    assert info["data_unit"] == "V"


def test_list_helpers_partition_the_catalog(legacy):
    names = set(legacy.list_register_names())
    inputs = set(legacy.list_input_registers())
    holdings = set(legacy.list_holding_registers())
    assert inputs | holdings == names
    assert inputs.isdisjoint(holdings)
