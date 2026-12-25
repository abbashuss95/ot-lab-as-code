import time

import pytest

from otlab.modbus import DIAG_FORCE_LISTEN_ONLY, DIAG_RESTART_COMMUNICATIONS, ModbusClient, ModbusError


def test_reads_and_writes(plc_server):
    with ModbusClient("127.0.0.1", plc_server["port"]) as mb:
        assert mb.read_coils(0, 3) == [True, False, True]
        assert mb.read_holding_registers(0, 2) == [800, 300]
        assert mb.read_input_registers(0, 1) == [500]
        mb.write_register(0, 1234)
        mb.write_registers(0, [700, 200])
        mb.write_coil(1, True)
        assert mb.read_holding_registers(0, 2) == [700, 200]
        assert mb.read_coils(1, 1) == [True]
    assert [w[0] for w in plc_server["writes"]] == ["holding register", "holding register", "coil"]


def test_device_identification(plc_server):
    with ModbusClient("127.0.0.1", plc_server["port"]) as mb:
        ident = mb.read_device_identification()
    assert ident[0] == "OT Lab" and ident[1] == "TANK-CTRL"


def test_bad_address_is_a_modbus_exception(plc_server):
    with ModbusClient("127.0.0.1", plc_server["port"]) as mb, pytest.raises(ModbusError):
        mb.read_holding_registers(100, 1)


def test_listen_only_and_restart(plc_server):
    port = plc_server["port"]
    with ModbusClient("127.0.0.1", port) as mb:
        mb.diagnostics(DIAG_FORCE_LISTEN_ONLY, expect_reply=False)
        time.sleep(0.2)
    assert plc_server["device"].listen_only
    with ModbusClient("127.0.0.1", port, timeout=0.5) as mb, pytest.raises((TimeoutError, OSError)):
        mb.read_coils(0, 1)
    with ModbusClient("127.0.0.1", port) as mb:
        mb.diagnostics(DIAG_RESTART_COMMUNICATIONS, expect_reply=False)
        time.sleep(0.2)
    with ModbusClient("127.0.0.1", port) as mb:
        assert mb.read_coils(0, 1) == [True]
