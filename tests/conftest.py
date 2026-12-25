import threading

import pytest

from otlab.modbus import Device, ModbusServer
from otlab.plc import IDENTITY, TankController


@pytest.fixture
def plc_server():
    """A real Modbus server on a free localhost port, backed by the tank controller (no scan loop)."""
    controller = TankController()
    writes = []
    device = Device(controller.bank, IDENTITY, on_write=lambda *a: writes.append(a))
    server = ModbusServer(("127.0.0.1", 0), device)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield {"port": server.server_address[1], "controller": controller, "device": device, "writes": writes}
    server.shutdown()
    server.server_close()
