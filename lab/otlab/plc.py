"""The lab's PLC: a water tank controller that speaks Modbus TCP.

Process: water flows into a 1000-litre tank through an inlet valve. A pump drains
it. In automatic mode the PLC starts the pump when the level reaches the start
level and stops it at the stop level, so the level goes up and down between them.

Register map (unit id 1). Level values are in tenths of a percent (0-1000 = 0-100 %).

  Coils (read/write)            0 pump in automatic mode (1 = auto)
                                1 pump manual command    (used only when auto = 0)
                                2 inlet valve open
  Discrete inputs (read only)   0 pump running
                                1 high level alarm       (level >= 90 %)
                                2 low level alarm        (level <= 10 %)
                                3 overflow               (tank full, water spilling)
  Holding registers (r/w)       0 pump start level       (default 800 = 80 %)
                                1 pump stop level        (default 300 = 30 %)
  Input registers (read only)   0 tank level
                                1 inflow, litres per second
                                2 outflow, litres per second
"""

from __future__ import annotations

import argparse
import threading
import time
from dataclasses import dataclass

from .modbus import DataBank, Device, ModbusServer

COIL_AUTO, COIL_MANUAL_PUMP, COIL_INLET_OPEN = 0, 1, 2
DI_PUMP_RUNNING, DI_HIGH_ALARM, DI_LOW_ALARM, DI_OVERFLOW = 0, 1, 2, 3
HR_START_LEVEL, HR_STOP_LEVEL = 0, 1
IR_LEVEL, IR_INFLOW, IR_OUTFLOW = 0, 1, 2

DEFAULT_START_LEVEL = 800
DEFAULT_STOP_LEVEL = 300
CAPACITY_LITRES = 1000.0
INFLOW_LPS = 25.0  # with the inlet valve open
PUMP_LPS = 50.0  # when the pump runs
HIGH_ALARM, LOW_ALARM = 900, 100

IDENTITY = {
    0: "OT Lab",  # VendorName
    1: "TANK-CTRL",  # ProductCode
    2: "1.0",  # MajorMinorRevision
    3: "ot-lab-as-code",  # VendorUrl
    4: "Water tank controller (simulated)",  # ProductName
    5: "Lab PLC",  # ModelName
}


@dataclass
class TankState:
    litres: float = 500.0
    pump_running: bool = False


class TankController:
    """Holds the process model and the control logic. step() is one PLC scan."""

    def __init__(self, bank: DataBank | None = None, litres: float = 500.0):
        self.bank = bank or DataBank()
        self.state = TankState(litres=litres)
        b = self.bank
        b.coils[COIL_AUTO] = True
        b.coils[COIL_MANUAL_PUMP] = False
        b.coils[COIL_INLET_OPEN] = True
        b.holding_registers[HR_START_LEVEL] = DEFAULT_START_LEVEL
        b.holding_registers[HR_STOP_LEVEL] = DEFAULT_STOP_LEVEL
        self._publish(0.0, 0.0)

    @property
    def level(self) -> int:
        return round(self.state.litres / CAPACITY_LITRES * 1000)

    def step(self, dt: float) -> None:
        b, s = self.bank, self.state
        with b.lock:
            auto = b.coils[COIL_AUTO]
            manual = b.coils[COIL_MANUAL_PUMP]
            inlet = b.coils[COIL_INLET_OPEN]
            start, stop = b.holding_registers[HR_START_LEVEL], b.holding_registers[HR_STOP_LEVEL]
        level = self.level
        if auto:
            if level >= start:
                s.pump_running = True
            elif level <= stop:
                s.pump_running = False
        else:
            s.pump_running = manual
        inflow = INFLOW_LPS if inlet else 0.0
        outflow = PUMP_LPS if s.pump_running and s.litres > 0 else 0.0
        s.litres = min(CAPACITY_LITRES, max(0.0, s.litres + (inflow - outflow) * dt))
        self._publish(inflow, outflow)

    def _publish(self, inflow: float, outflow: float) -> None:
        b, level = self.bank, self.level
        with b.lock:
            b.input_registers[IR_LEVEL] = level
            b.input_registers[IR_INFLOW] = round(inflow)
            b.input_registers[IR_OUTFLOW] = round(outflow)
            b.discrete_inputs[DI_PUMP_RUNNING] = self.state.pump_running
            b.discrete_inputs[DI_HIGH_ALARM] = level >= HIGH_ALARM
            b.discrete_inputs[DI_LOW_ALARM] = level <= LOW_ALARM
            b.discrete_inputs[DI_OVERFLOW] = self.state.litres >= CAPACITY_LITRES and inflow > outflow


def run(host: str = "0.0.0.0", port: int = 502, scan: float = 0.1, listen_only_timeout: float = 60.0) -> None:
    controller = TankController()

    def log(message: str) -> None:
        print(f"{time.strftime('%H:%M:%S')} PLC {message}", flush=True)

    def on_write(kind: str, address: int, values: list, peer: str) -> None:
        log(f"write from {peer}: {kind} {address} = {values}")

    silent_since: list[float] = []

    def on_diag(what: str, peer: str) -> None:
        log(f"diagnostics from {peer}: {what}")
        silent_since[:] = [time.monotonic()] if what == "force listen only" else []

    device = Device(controller.bank, IDENTITY, on_write=on_write, on_diag=on_diag)
    server = ModbusServer((host, port), device)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    log(f"water tank controller listening on {host}:{port}")

    last = time.monotonic()
    while True:
        time.sleep(scan)
        now = time.monotonic()
        controller.step(now - last)
        last = now
        # Lab convenience: a real PLC stays silent until someone sends "restart communications".
        if device.listen_only and silent_since and now - silent_since[0] > listen_only_timeout:
            device.listen_only = False
            silent_since.clear()
            log(f"listen-only mode ended after {listen_only_timeout:.0f} s (lab timeout)")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Simulated water tank PLC (Modbus TCP)")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=502)
    parser.add_argument("--listen-only-timeout", type=float, default=60.0)
    args = parser.parse_args(argv)
    run(args.host, args.port, listen_only_timeout=args.listen_only_timeout)


if __name__ == "__main__":
    main()
