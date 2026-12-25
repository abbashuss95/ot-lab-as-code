# Use the lab traffic in other tools

Suricata records every packet the PLC sends and receives (its `pcap-log` output). Get it with the **Download the traffic (pcap)** button on the operator screen, or use the recorded run in [samples/ot-lab.pcap](../samples/ot-lab.pcap).

> **بالعربي:** الـ Suricata يسجّل كل باكيت يدخل أو يطلع من الـ PLC. نزّله من زر "نزّل الترافيك" في شاشة المشغّل، أو استخدم الملف المسجّل في samples.

## Wireshark

1. Open the file in [Wireshark](https://www.wireshark.org/).
2. Type `modbus` in the filter bar.
3. Compare:
   - `ip.src == 10.77.0.20`: the HMI. Reads only (function codes 1 to 4), every second, plus the writes from Restore normal.
   - `ip.src == 10.77.0.66`: the intruder. A port scan, function 43 (device identification), and writes (5, 6) and diagnostics (8).
4. Try `modbus.func_code == 6` to find the setpoint change from scenario 2.

## Zeek logs

The [samples/logs/zeek](../samples/logs/zeek) folder has three logs from the recorded run:

| Log | What it shows |
|---|---|
| `modbus.log` | One line per Modbus request: who, to whom, which function. Trimmed to the first HMI polls plus everything the intruder did. |
| `known_modbus.log` | Every device Zeek saw acting as a master or a slave. The intruder shows up as a second master. |
| `notice.log` | The five OT lab notices. |

In the running lab: `docker compose exec zeek ls /logs`, then for example `docker compose exec zeek cat /logs/known_modbus.log`.

## pcap2inventory

pcap2inventory turns a capture into an asset inventory and a draft of IEC 62443 zones and conduits. Run it on the lab capture:

```bash
pcap2inventory samples/ot-lab.pcap
```

What it found in the recorded run:

| IP | Suggested role | Suggested zone |
|---|---|---|
| 10.77.0.10 | Controller (PLC / RTU / IED) | Basic control (level 1) |
| 10.77.0.20 | Engineering workstation | Supervisory control (level 2) |
| 10.77.0.66 | Engineering workstation | Supervisory control (level 2) |

Two lessons for an asset inventory:

- **A passive tool sees the intruder as a workstation**, because it sends commands to the PLC just like the HMI does. Behaviour alone does not tell you which devices are approved: you still need an approved list.
- **The port scan leaves noise.** pcap2inventory currently lists the scan's connection attempts (Telnet, FTP and others) as services the PLC offers, although the PLC refused them. Check findings against what really answered.
