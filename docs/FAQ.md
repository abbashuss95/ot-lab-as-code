# Questions and problems

### The operator screen does not open on http://localhost:8080

Run `docker compose ps`. Every service should say `Up`, and `plc`, `hmi` and `intruder` should say `healthy`. If one keeps restarting, `docker compose logs <service>` shows why.

If another program already uses port 8080 or 8081, change the left number in `docker-compose.yml` (for example `"127.0.0.1:9080:8080"`) and open that port instead.

### `Pool overlaps with other one on this host` or the network will not start

Something on your computer or VPN already uses 10.77.0.0/24. Pick another private range and change it in four places:

1. `docker-compose.yml`: the subnet, the gateway, the three `ipv4_address` lines and the two `--target` addresses.
2. `sensors/suricata/suricata.yaml`: `PLC`, `MODBUS_MASTERS` and `HOME_NET`.
3. `sensors/zeek/ot-lab.zeek`: `modbus_masters`.
4. `lab/otlab/catalog.py` and `lab/otlab/selftest.py`: the lab addresses.

Then `docker compose down -v` and `docker compose up -d`.

### The Suricata or Zeek light is red

The light turns green once the sensor has written something in the last 40 seconds. Give them a minute after starting. If it stays red, `docker compose logs suricata zeek` shows the error. A changed rule with a typo stops Suricata from starting.

### I pressed a scenario and nothing happened

The intruder page shows what it did under **What the laptop did**. If it says it could not connect, the PLC may still be in listen-only mode from scenario 4: press **Restore normal** on the operator screen, or wait 60 seconds.

### Some alerts do not appear the second time I run a scenario

Zeek waits 30 seconds before repeating the same notice for the same device, and the "not an approved master" alerts appear once per device (Zeek: 10 minutes, Suricata: 1 hour). This keeps the list readable. Wait, or run `docker compose restart suricata zeek`.

### Does it work on Windows and Mac?

It should: Docker Desktop runs the same Linux containers, and all images have amd64 and arm64 (Apple silicon) builds. It was tested end to end on Linux only. On Windows, run the commands in PowerShell from the project folder.

### Why not OpenPLC?

OpenPLC needs a build and a program upload through its web page before it runs. A small Python PLC keeps the lab to one command. It speaks standard Modbus TCP, so the detections are the same. If you want OpenPLC, run it on the same network at 10.77.0.10 with a program that uses the register map in `lab/otlab/plc.py`. Scenarios 2 and 3 (register and coil writes) then work the same. OpenPLC may not support Modbus diagnostics or device identification, so scenarios 1 and 4 can behave differently. This was not tested.

### Can I add ICSNPP to Zeek?

Yes. CISA's ICSNPP Modbus plugin adds detailed logs with register values. Build a small image `FROM zeek/zeek:7.0.11` that runs `zkg install --force icsnpp-modbus`, and use it in `docker-compose.yml` instead of `zeek/zeek`. It needs internet access to GitHub while building.

### Is it safe?

The lab only talks to its own simulated PLC on a private Docker network. The web pages listen on 127.0.0.1, so other computers cannot reach them. Do not run the scenarios against real equipment.

### How much disk does it use?

About 1.5 GB for the images. Logs grow by a few MB per hour while it runs. `docker compose down -v` removes the logs, and `docker image rm ot-lab/lab:local jasonish/suricata:7.0.17 zeek/zeek:7.0.11` removes the images.
