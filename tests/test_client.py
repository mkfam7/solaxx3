import sys
from unittest.mock import MagicMock, patch

import pytest
from pymodbus.exceptions import ModbusIOException

from solaxx3.client import SolaxX3, _guess_slave_param_name
from solaxx3.exceptions import (
    RegisterReadError,
    RegistersNotLoadedError,
    SolaxConnectionError,
    UnknownRegisterError,
)
from solaxx3.models import RegisterInfo
from solaxx3.registers import RegisterRepository


def make_repo() -> RegisterRepository:
    return RegisterRepository(
        {
            "grid_voltage": RegisterInfo(
                name="grid_voltage",
                address=0,
                register_type="input",
                data_format="uint16",
                data_length=1,
                signed=False,
                si_adj=10,
                data_unit="V",
                description="Grid voltage",
            ),
            "some_holding_flag": RegisterInfo(
                name="some_holding_flag",
                address=0,
                register_type="holding",
                data_format="uint16",
                data_length=1,
                signed=False,
                si_adj=1,
                data_unit="N/A",
                description="A holding register",
            ),
        }
    )


def modbus_response(registers):
    response = MagicMock()
    response.isError.return_value = False
    response.registers = registers
    return response


@pytest.fixture
def client():
    with patch("solaxx3.client.ModbusSerialClient") as mock_serial_client_cls:
        instance = mock_serial_client_cls.return_value
        c = SolaxX3(register_repository=make_repo())
        c.client = instance
        yield c


class TestGuessSlaveParamName:
    def test_versions_before_3_10_use_slave(self):
        # pymodbus used "slave=" for the entire 3.0 - 3.9 series, not just 3.9.
        assert _guess_slave_param_name("3.0.0") == "slave"
        assert _guess_slave_param_name("3.6.9") == "slave"
        assert _guess_slave_param_name("3.8.3") == "slave"
        assert _guess_slave_param_name("3.9.0") == "slave"
        assert _guess_slave_param_name("3.9.2") == "slave"

    def test_versions_3_10_and_later_use_device_id(self):
        # pymodbus renamed slave= to device_id= in 3.10.0 (PR #2600).
        assert _guess_slave_param_name("3.10.0") == "device_id"
        assert _guess_slave_param_name("3.11.1") == "device_id"
        assert _guess_slave_param_name("3.12.1") == "device_id"
        assert _guess_slave_param_name("4.0.0") == "device_id"

    def test_unparseable_version_falls_back_to_device_id(self):
        assert _guess_slave_param_name("not-a-version") == "device_id"

    def test_pre_release_suffixes_are_ignored(self):
        assert _guess_slave_param_name("3.9.0rc1") == "slave"
        assert _guess_slave_param_name("3.9.2.dev4") == "slave"
        assert _guess_slave_param_name("3.10.0rc1") == "device_id"
        assert _guess_slave_param_name("3.10") == "device_id"


class TestConnect:
    def test_connect_success_sets_connected_true(self, client):
        client.client.connect.return_value = True
        assert client.connect() is True
        assert client.connected is True

    def test_connect_failure_sets_connected_false(self, client):
        client.client.connect.return_value = False
        assert client.connect() is False
        assert client.connected is False

    def test_connect_exception_is_caught_and_reported_as_failure(self, client):
        client.client.connect.side_effect = OSError("serial port busy")
        assert client.connect() is False
        assert client.connected is False

    def test_connect_does_not_swallow_programming_errors(self, client):
        client.client.connect.side_effect = TypeError("bug")
        with pytest.raises(TypeError):
            client.connect()

    def test_disconnect_closes_client_and_clears_connected_flag(self, client):
        client.client.connect.return_value = True
        client.connect()
        client.disconnect()
        client.client.close.assert_called_once()
        assert client.connected is False

    def test_context_manager_connects_and_disconnects(self, client):
        client.client.connect.return_value = True
        with client as c:
            assert c.connected is True
        client.client.close.assert_called_once()

    def test_context_manager_raises_when_connection_fails(self, client):
        client.client.connect.return_value = False
        with pytest.raises(SolaxConnectionError):
            with client:
                pytest.fail("the with-body must not run without a connection")


class TestReadAllRegisters:
    def test_raises_if_not_connected(self, client):
        with pytest.raises(SolaxConnectionError):
            client.read_all_registers()

    def test_reads_input_and_holding_registers(self, client):
        client.client.connect.return_value = True
        client.connect()
        client.client.read_input_registers.return_value = modbus_response([1234])
        client.client.read_holding_registers.return_value = modbus_response([1])

        client.read_all_registers()

        client.client.read_input_registers.assert_called_once()
        client.client.read_holding_registers.assert_called_once()

    def test_raises_register_read_error_on_modbus_error_response(self, client):
        client.client.connect.return_value = True
        client.connect()
        error_response = MagicMock()
        error_response.isError.return_value = True
        client.client.read_input_registers.return_value = error_response

        with pytest.raises(RegisterReadError):
            client.read_all_registers()

    def test_raises_register_read_error_on_none_response(self, client):
        client.client.connect.return_value = True
        client.connect()
        client.client.read_input_registers.return_value = None

        with patch("solaxx3.client.time.sleep"), pytest.raises(RegisterReadError):
            client.read_all_registers()

    def test_raises_register_read_error_on_short_response(self, client):
        # fewer registers than requested would shift every later address
        client.client.connect.return_value = True
        client.connect()
        client.client.read_input_registers.return_value = modbus_response([])

        with patch("solaxx3.client.time.sleep"), pytest.raises(RegisterReadError):
            client.read_all_registers()

    def test_failed_read_keeps_previous_data_consistent(self, client):
        client.client.connect.return_value = True
        client.connect()
        client.client.read_input_registers.return_value = modbus_response([1234])
        client.client.read_holding_registers.return_value = modbus_response([1])
        client.read_all_registers()

        # second refresh: input succeeds with new data, holding fails
        client.client.read_input_registers.return_value = modbus_response([2000])
        client.client.read_holding_registers.return_value = None
        with patch("solaxx3.client.time.sleep"), pytest.raises(RegisterReadError):
            client.read_all_registers()

        assert client.read("grid_voltage").value == 123.4  # still the old snapshot


class TestSnapshot:
    @staticmethod
    def _inverter_responds(client):
        client.client.connect.return_value = True
        client.client.read_input_registers.return_value = modbus_response([1234])
        client.client.read_holding_registers.return_value = modbus_response([1])

    def test_loads_registers_and_closes_the_connection(self, client):
        self._inverter_responds(client)

        client.snapshot()

        assert not client.connected
        client.client.close.assert_called_once()
        assert client.read("grid_voltage").value == 123.4

    def test_returns_self_for_chaining(self, client):
        self._inverter_responds(client)

        assert client.snapshot() is client

    def test_raises_if_the_connection_cannot_be_established(self, client):
        client.client.connect.return_value = False

        with pytest.raises(SolaxConnectionError):
            client.snapshot()

        client.client.read_input_registers.assert_not_called()

    def test_closes_the_connection_even_if_reading_fails(self, client):
        client.client.connect.return_value = True
        client.client.read_input_registers.return_value = None

        with pytest.raises(RegisterReadError):
            client.snapshot()

        assert not client.connected
        client.client.close.assert_called_once()

    def test_leaves_a_connection_opened_by_the_caller_open(self, client):
        self._inverter_responds(client)
        client.connect()

        client.snapshot()

        assert client.connected
        client.client.close.assert_not_called()


class TestRead:
    def test_raises_if_registers_not_loaded(self, client):
        with pytest.raises(RegistersNotLoadedError):
            client.read("grid_voltage")

    def test_raises_for_unknown_register(self, client):
        client.client.connect.return_value = True
        client.connect()
        client.client.read_input_registers.return_value = modbus_response([1234])
        client.client.read_holding_registers.return_value = modbus_response([1])
        client.read_all_registers()

        with pytest.raises(UnknownRegisterError):
            client.read("does_not_exist")

    def test_reads_and_decodes_a_known_register(self, client):
        client.client.connect.return_value = True
        client.connect()
        client.client.read_input_registers.return_value = modbus_response([1234])
        client.client.read_holding_registers.return_value = modbus_response([1])
        client.read_all_registers()

        reading = client.read("grid_voltage")

        assert reading.value == 123.4
        assert reading.unit == "V"
        # NamedTuple unpacking still works for backward compatibility
        value, unit = reading
        assert (value, unit) == (123.4, "V")


def test_list_register_names_returns_catalog_names(client):
    assert set(client.list_register_names()) == {"grid_voltage", "some_holding_flag"}


class TestSelfCorrectingSlaveParam:
    @pytest.fixture
    def client_guessing(self):
        """Factory building a client whose initial keyword guess is wrong."""

        with patch("solaxx3.client.ModbusSerialClient") as serial_client_cls:
            instance = serial_client_cls.return_value
            instance.connect.return_value = True

            def build(wrong_guess: str) -> SolaxX3:
                with patch(
                    "solaxx3.client._guess_slave_param_name", return_value=wrong_guess
                ):
                    c = SolaxX3(register_repository=make_repo(), device_id=7)
                c.client = instance
                c.connect()
                return c

            yield build

    @staticmethod
    def _strict_read_fn(accepted_kwarg: str, response):
        def read_fn(**kwargs):
            if accepted_kwarg not in kwargs:
                wrong_kwarg = "slave" if accepted_kwarg == "device_id" else "device_id"
                raise TypeError(
                    f"read_input_registers() got an unexpected keyword "
                    f"argument '{wrong_kwarg}'"
                )
            assert kwargs[accepted_kwarg] == 7
            return response

        return read_fn

    def test_flips_from_device_id_to_slave_on_type_error(self, client_guessing):
        client = client_guessing("device_id")
        strict_fn = self._strict_read_fn("slave", modbus_response([0]))
        client.client.read_input_registers.side_effect = strict_fn
        client.client.read_holding_registers.side_effect = strict_fn

        client.read_all_registers()

        assert client._slave_param_name == "slave"

    def test_flips_from_slave_to_device_id_on_type_error(self, client_guessing):
        client = client_guessing("slave")
        strict_fn = self._strict_read_fn("device_id", modbus_response([0]))
        client.client.read_input_registers.side_effect = strict_fn
        client.client.read_holding_registers.side_effect = strict_fn

        client.read_all_registers()

        assert client._slave_param_name == "device_id"

    def test_correction_persists_across_later_calls(self, client_guessing):
        client = client_guessing("device_id")
        strict_fn = self._strict_read_fn("slave", modbus_response([0]))
        client.client.read_input_registers.side_effect = strict_fn
        client.client.read_holding_registers.side_effect = strict_fn

        client.read_all_registers()
        assert client._slave_param_name == "slave"

        # a second read should go straight to "slave" with no more TypeErrors
        client.read_all_registers()
        assert client._slave_param_name == "slave"

    def test_unrelated_type_error_is_not_swallowed(self, client_guessing):
        client = client_guessing("device_id")

        def broken_read_fn(**kwargs):
            raise TypeError("some unrelated bug, nothing to do with kwargs")

        client.client.read_input_registers.side_effect = broken_read_fn
        client.client.read_holding_registers.return_value = modbus_response([0])

        with patch("solaxx3.client.time.sleep"), pytest.raises(TypeError):
            client.read_all_registers()

        # the guess was never "corrected" because this wasn't a keyword mismatch
        assert client._slave_param_name == "device_id"


class TestRetry:
    def test_max_retries_must_be_at_least_one(self):
        with pytest.raises(ValueError):
            SolaxX3(register_repository=make_repo(), max_retries=0)

    def test_succeeds_without_retrying_on_first_try(self, client):
        client.client.connect.return_value = True
        client.connect()
        client.client.read_input_registers.return_value = modbus_response([1234])
        client.client.read_holding_registers.return_value = modbus_response([1])

        with patch("solaxx3.client.time.sleep") as mock_sleep:
            client.read_all_registers()

        mock_sleep.assert_not_called()
        client.client.read_input_registers.assert_called_once()

    def test_recovers_after_a_transient_error_response(self, client):
        client.client.connect.return_value = True
        client.connect()

        error_response = MagicMock()
        error_response.isError.return_value = True
        client.client.read_input_registers.side_effect = [
            error_response,
            modbus_response([1234]),
        ]
        client.client.read_holding_registers.return_value = modbus_response([1])

        with patch("solaxx3.client.time.sleep") as mock_sleep:
            client.read_all_registers()

        assert client.client.read_input_registers.call_count == 2
        mock_sleep.assert_called_once()

    def test_recovers_after_a_transient_exception(self, client):
        client.client.connect.return_value = True
        client.connect()

        client.client.read_input_registers.side_effect = [
            OSError("serial glitch"),
            modbus_response([1234]),
        ]
        client.client.read_holding_registers.return_value = modbus_response([1])

        with patch("solaxx3.client.time.sleep"):
            client.read_all_registers()

        assert client.client.read_input_registers.call_count == 2

    def test_recovers_after_a_pymodbus_exception(self, client):
        client.client.connect.return_value = True
        client.connect()

        client.client.read_input_registers.side_effect = [
            ModbusIOException("no response received"),
            modbus_response([1234]),
        ]
        client.client.read_holding_registers.return_value = modbus_response([1])

        with patch("solaxx3.client.time.sleep"):
            client.read_all_registers()

        assert client.client.read_input_registers.call_count == 2

    def test_raises_register_read_error_after_exhausting_all_retries(self, client):
        client.client.connect.return_value = True
        client.connect()

        error_response = MagicMock()
        error_response.isError.return_value = True
        client.client.read_input_registers.return_value = error_response

        with patch("solaxx3.client.time.sleep"), pytest.raises(RegisterReadError):
            client.read_all_registers()

        # default max_retries is 3
        assert client.client.read_input_registers.call_count == 3

    def test_backoff_delay_doubles_between_attempts(self, client):
        client.client.connect.return_value = True
        client.connect()

        error_response = MagicMock()
        error_response.isError.return_value = True
        client.client.read_input_registers.return_value = error_response
        client.client.read_holding_registers.return_value = modbus_response([1])

        with (
            patch("solaxx3.client.time.sleep") as mock_sleep,
            pytest.raises(RegisterReadError),
        ):
            client.read_all_registers()

        # default retry_backoff_seconds=0.2, doubling: 0.2, 0.4
        # (2 sleeps for 3 attempts)
        assert [call.args[0] for call in mock_sleep.call_args_list] == [0.2, 0.4]

    def test_custom_retry_settings_are_respected(self):
        with patch("solaxx3.client.ModbusSerialClient") as mock_serial_client_cls:
            instance = mock_serial_client_cls.return_value
            c = SolaxX3(
                register_repository=make_repo(),
                max_retries=5,
                retry_backoff_seconds=0.01,
            )
            c.client = instance
            instance.connect.return_value = True
            c.connect()

            error_response = MagicMock()
            error_response.isError.return_value = True
            instance.read_input_registers.return_value = error_response
            instance.read_holding_registers.return_value = modbus_response([1])

            with (
                patch("solaxx3.client.time.sleep") as mock_sleep,
                pytest.raises(RegisterReadError),
            ):
                c.read_all_registers()

            assert instance.read_input_registers.call_count == 5
            assert mock_sleep.call_count == 4


def test_reads_every_block_of_a_large_catalog():
    # 250 registers need three requests (100 + 100 + 50)
    last = RegisterInfo(
        name="last",
        address=249,
        register_type="input",
        data_format="uint16",
        data_length=1,
        signed=False,
        si_adj=1,
        data_unit="N/A",
        description="Last register",
    )

    def read_fn(address, count, **_):
        return modbus_response(list(range(address, address + count)))

    with patch("solaxx3.client.ModbusSerialClient") as serial_client_cls:
        serial_client = serial_client_cls.return_value
        serial_client.read_input_registers.side_effect = read_fn
        serial_client.read_holding_registers.side_effect = read_fn
        inverter = SolaxX3(register_repository=RegisterRepository({"last": last}))
        inverter.snapshot()

    assert serial_client.read_input_registers.call_count == 3
    assert inverter.read("last").value == 249


def test_an_empty_custom_repository_is_not_replaced_by_the_default():
    with patch("solaxx3.client.ModbusSerialClient"):
        inverter = SolaxX3(register_repository=RegisterRepository({}))
    assert inverter.list_register_names() == []


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"stopbits": 0}, "stopbits"),
        ({"stopbits": 3}, "stopbits"),
        ({"retry_backoff_seconds": -1}, "retry_backoff_seconds"),
    ],
)
def test_invalid_constructor_arguments_are_rejected(kwargs, message):
    with pytest.raises(ValueError, match=message):
        SolaxX3(**kwargs)


@pytest.mark.skipif(sys.platform == "win32", reason="termios is POSIX only")
def test_an_unplugged_serial_adapter_is_reported_as_a_read_error(client):
    import termios

    client.client.connect.return_value = True
    client.connect()
    client.client.read_input_registers.side_effect = termios.error(5, "I/O error")

    with patch("solaxx3.client.time.sleep"), pytest.raises(RegisterReadError):
        client.read_all_registers()
