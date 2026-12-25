from otlab import plc
from otlab.plc import TankController


def run(c: TankController, seconds: float, dt: float = 0.1) -> list[int]:
    levels = []
    for _ in range(int(seconds / dt)):
        c.step(dt)
        levels.append(c.level)
    return levels


def test_normal_cycle_stays_between_stop_and_start():
    c = TankController()
    levels = run(c, 200)[100:]
    assert min(levels) >= 290 and max(levels) <= 810
    assert not any(c.bank.discrete_inputs[plc.DI_OVERFLOW] for _ in [0])


def test_start_level_above_the_tank_overflows():
    c = TankController(litres=300)
    run(c, 1)
    c.bank.holding_registers[plc.HR_START_LEVEL] = 1200
    run(c, 40)
    assert c.level == 1000 and c.bank.discrete_inputs[plc.DI_OVERFLOW] and c.bank.discrete_inputs[plc.DI_HIGH_ALARM]


def test_manual_pump_off_overflows():
    c = TankController(litres=700)
    c.bank.coils[plc.COIL_AUTO] = False
    c.bank.coils[plc.COIL_MANUAL_PUMP] = False
    run(c, 20)
    assert c.bank.discrete_inputs[plc.DI_OVERFLOW]
    assert not c.bank.discrete_inputs[plc.DI_PUMP_RUNNING]
