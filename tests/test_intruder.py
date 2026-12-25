from otlab import intruder, plc


def test_every_scenario_runs_against_the_plc(plc_server):
    port = plc_server["port"]
    log = intruder.run_scenario("recon", "127.0.0.1", port)
    assert any("Device identification: OT Lab" in line for line in log)
    intruder.run_scenario("setpoint", "127.0.0.1", port)
    assert plc_server["controller"].bank.holding_registers[plc.HR_START_LEVEL] == 1200
    intruder.run_scenario("pump-stop", "127.0.0.1", port)
    assert plc_server["controller"].bank.coils[:2] == [False, False]
    log = intruder.run_scenario("listen-only", "127.0.0.1", port)
    assert "no longer answers" in log[-1]
    assert plc_server["device"].listen_only
